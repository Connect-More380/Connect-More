"""Phone-controller network layer for Connect More.

The phone is a CONTROLLER. The kiosk game stays authoritative:

    phone --POST /api/cmd--> NetServer --queue--> kiosk state / game loop
    kiosk --publish(snapshot)--> NetServer --SSE--> every connected phone

Standard library only (Batocera's Python may not allow pip installs).
This module never touches pygame, the Board or any game state. The game
talks to it through three thread-safe calls: poll(), publish(), and the
connection queries (is_connected / connected_seats).

Seats
-----
There is ONE shared QR code / URL. Each phone creates a random client id
(kept in its browser storage) and the server hands out seats in arrival
order: first phone = Player 1, second = Player 2, anyone else watches.
A phone that disappears keeps its seat for SEAT_GRACE seconds so it can
reconnect after the screen locks; after that the seat is free again.

Endpoints
---------
GET  /                      the phone web page
GET  /fonts/PixeloidSans-Bold.ttf   the kiosk's font, so the phone matches it
GET  /cards/<slug>.png      power-up card art (assets/cards/<slug>.png, else a built-in placeholder)
GET  /api/events?c=<id>     Server-Sent Events stream of state snapshots
GET  /api/state?c=<id>      one snapshot as JSON (debugging)
POST /api/cmd?c=<id>        JSON command, see validate_command()
"""

import json
import os
import queue
import re
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

DEFAULT_PORT = 8080
SEATS = (1, 2)
SEAT_GRACE = 30.0          # seconds a vanished phone keeps its seat
KEEPALIVE_SECONDS = 3      # a vanished phone is noticed within ~2 keepalives
MAX_BODY_BYTES = 1024
MIN_CMD_INTERVAL = 0.05    # per-seat rate limit (20 commands per second)

MENU_ROWS = ("players", "ruleset", "slider", "difficulty")
MAX_MENU_INDEX = 2
MAX_INVENTORY = 5

WEB_DIR = os.path.join(os.path.dirname(__file__), "web")
CARD_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "cards"
)

FONT_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fonts"
)
FONT_FILE = "PixeloidSans-Bold.ttf"  # same font the kiosk draws with

_CLIENT_ID = re.compile(r"^[A-Za-z0-9_-]{8,40}$")
_SLUG = re.compile(r"^[a-z0-9_]{1,32}$")


def get_lan_ip():
    """Best-guess LAN address of this machine.

    A UDP "connect" sends no packets; it only asks the OS which interface
    would be used, so this works without internet access.
    """
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("10.255.255.255", 1))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def validate_command(payload):
    """Return a sanitized copy of a phone command, or None if it is invalid.

    wake                                   open the menu from title/attract
    menu  {action: set, row, index}        choose a menu option
    menu  {action: start}                  START GAME
    move  {dir: -1|1}                      LEFT/RIGHT buttons: cursor / target one step
    drop                                   drop the piece / confirm the target
    power {slot: 0-4}                      use the power-up card in that slot
    cancel                                 cancel power-up targeting
    rematch / quit                         after game over: play again / back to menu
    """
    if not isinstance(payload, dict):
        return None
    kind = payload.get("type")

    if kind == "name":
        raw_name = payload.get("name")
        if not isinstance(raw_name, str):
            return None
        name = " ".join(raw_name.strip().split())[:24]
        if not name or any(char in name for char in ",\r\n"):
            return None
        if not all(char.isalnum() or char in " -_.'’" for char in name):
            return None
        return {"type": "name", "name": name}

    if kind in ("wake", "drop", "cancel", "rematch", "quit"):
        return {"type": kind}

    if kind == "move":
        if _is_int(payload.get("dir")) and payload["dir"] in (-1, 1):
            return {"type": "move", "dir": payload["dir"]}
        return None

    if kind == "power":
        slot = payload.get("slot")
        if _is_int(slot) and 0 <= slot < MAX_INVENTORY:
            return {"type": "power", "slot": slot}
        return None

    if kind == "menu":
        action = payload.get("action")
        if action == "start":
            return {"type": "menu", "action": "start"}
        if action == "set":
            row, index = payload.get("row"), payload.get("index")
            if row in MENU_ROWS and _is_int(index) and 0 <= index <= MAX_MENU_INDEX:
                return {"type": "menu", "action": "set", "row": row, "index": index}
        return None

    return None


class NetServer:
    def __init__(self, host="0.0.0.0", port=None, public_host=None):
        self.host = host
        self.port = int(
            port if port is not None else os.environ.get("CONNECT_PORT", DEFAULT_PORT)
        )
        # What goes into the QR code. Override with CONNECT_HOST when the
        # auto-detected address is wrong (several NICs, hotspot, hostname).
        self.public_host = (
            public_host or os.environ.get("CONNECT_HOST") or get_lan_ip()
        )

        self._events = queue.SimpleQueue()   # server threads -> game loop
        self._cond = threading.Condition()   # guards everything below + wakes SSE threads
        self._version = 0
        self._snapshot = {"phase": "idle"}
        self._owner = {1: None, 2: None}     # seat -> client id
        self._names = {1: "", 2: ""}          # seat -> entered player name
        self._streams = {}                   # client id -> open SSE streams
        self._gone_at = {1: 0.0, 2: 0.0}     # seat -> when its phone last vanished
        self._last_cmd = {1: 0.0, 2: 0.0}
        self._stopped = False
        self._httpd = None
        self._thread = None
        self._page = None

    @property
    def url(self):
        return f"http://{self.public_host}:{self.port}/"

    # ------------------------------------------------------------------
    # lifecycle
    # ------------------------------------------------------------------
    def start(self):
        with open(os.path.join(WEB_DIR, "index.html"), "rb") as f:
            self._page = f.read()

        server = self

        class Handler(_Handler):
            net = server

        self._httpd = ThreadingHTTPServer((self.host, self.port), Handler)
        self._httpd.daemon_threads = True
        self.port = self._httpd.server_address[1]  # resolves port 0 in tests
        self._thread = threading.Thread(
            target=lambda: self._httpd.serve_forever(poll_interval=0.05),
            name="connect-more-net",
            daemon=True,
        )
        self._thread.start()

    def stop(self):
        self._stopped = True
        with self._cond:
            self._cond.notify_all()
        if self._httpd is not None:
            self._httpd.shutdown()
            self._httpd.server_close()

    # ------------------------------------------------------------------
    # called from the GAME LOOP thread
    # ------------------------------------------------------------------
    def poll(self):
        """Drain pending events. Never blocks.

        ("connect", seat)       a seat's phone came online
        ("disconnect", seat)    a seat's phone went away
        ("cmd", seat, command)  a validated command from that seat
        """
        events = []
        while True:
            try:
                events.append(self._events.get_nowait())
            except queue.Empty:
                return events

    def publish(self, snapshot):
        """Publish the current kiosk state to every phone (no-op if unchanged)."""
        with self._cond:
            if snapshot == self._snapshot:
                return
            self._snapshot = snapshot
            self._bump()

    def is_connected(self, seat):
        with self._cond:
            return self._seat_online(seat)

    def connected_seats(self):
        with self._cond:
            return [s for s in SEATS if self._seat_online(s)]

    def get_player_name(self, seat):
        """Return the name currently assigned to a player seat."""
        with self._cond:
            return self._names.get(seat, "")

    # ------------------------------------------------------------------
    # internals (callers hold self._cond unless noted)
    # ------------------------------------------------------------------
    def _bump(self):
        self._version += 1
        self._cond.notify_all()

    def _seat_online(self, seat):
        owner = self._owner.get(seat)
        return owner is not None and self._streams.get(owner, 0) > 0

    def _seat_of(self, cid):
        for seat in SEATS:
            if self._owner[seat] == cid:
                return seat
        return 0

    def _claim(self, cid):
        seat = self._seat_of(cid)
        if seat:
            return seat
        now = time.monotonic()
        for seat in SEATS:
            owner = self._owner[seat]
            free = owner is None or (
                self._streams.get(owner, 0) == 0
                and now - self._gone_at[seat] > SEAT_GRACE
            )
            if free:
                self._owner[seat] = cid
                self._names[seat] = ""
                return seat
        return 0  # spectator

    # ------------------------------------------------------------------
    # called from SERVER threads
    # ------------------------------------------------------------------
    def snapshot_for(self, cid):
        with self._cond:
            data = dict(self._snapshot)
            data["you"] = self._seat_of(cid)
            data["connected"] = {str(s): self._seat_online(s) for s in SEATS}
            data["player_names"] = {str(s): self._names[s] for s in SEATS}
            data["name_required"] = bool(data["you"] and not self._names[data["you"]])
            return self._version, data

    def wait_for_change(self, last_version, timeout):
        with self._cond:
            if self._version == last_version and not self._stopped:
                self._cond.wait(timeout)
            return self._version

    def client_opened(self, cid):
        with self._cond:
            seat = self._claim(cid)
            self._streams[cid] = self._streams.get(cid, 0) + 1
            if self._streams[cid] == 1 and seat:
                self._events.put(("connect", seat))
            self._bump()
            return seat

    def client_closed(self, cid):
        with self._cond:
            self._streams[cid] = max(0, self._streams.get(cid, 0) - 1)
            if self._streams[cid] == 0:
                seat = self._seat_of(cid)
                if seat:
                    self._gone_at[seat] = time.monotonic()
                    self._events.put(("disconnect", seat))
                del self._streams[cid]
            self._bump()

    def submit(self, cid, payload):
        """Rate-limit and validate a phone command, then queue it."""
        command = validate_command(payload)
        if command is None:
            return False

        now = time.monotonic()
        with self._cond:
            seat = self._seat_of(cid)
            if not seat:
                return False
            if now - self._last_cmd[seat] < MIN_CMD_INTERVAL:
                return False
            self._last_cmd[seat] = now

        if command["type"] == "name":
            with self._cond:
                self._names[seat] = command["name"]
                self._bump()
            return True

        self._events.put(("cmd", seat, command))
        return True


def _placeholder_card_svg(slug):
    """Stand-in card art. Drop assets/cards/<slug>.png to replace it."""
    label = slug.replace("_", " ").title()
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 280">'
        '<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#4a5bd6"/><stop offset="1" stop-color="#8e3fd0"/>'
        "</linearGradient></defs>"
        '<rect x="4" y="4" width="192" height="272" rx="18" fill="url(#g)" stroke="#fff" stroke-width="4"/>'
        '<circle cx="100" cy="105" r="52" fill="rgba(255,255,255,.18)"/>'
        '<text x="100" y="125" text-anchor="middle" font-size="64" fill="#fff" font-family="sans-serif">&#9733;</text>'
        f'<text x="100" y="220" text-anchor="middle" font-size="24" font-weight="700" fill="#fff" font-family="sans-serif">{label}</text>'
        "</svg>"
    )


class _Handler(BaseHTTPRequestHandler):
    net = None  # set by NetServer.start()
    server_version = "ConnectMore"

    def log_message(self, fmt, *args):
        pass  # keep the kiosk console quiet

    # -- helpers --------------------------------------------------------
    def _cid(self):
        value = parse_qs(urlparse(self.path).query).get("c", [""])[0]
        return value if _CLIENT_ID.match(value) else None

    def _send(self, code, body, ctype="text/plain; charset=utf-8", cache="no-store"):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(body)

    # -- routes ---------------------------------------------------------
    def do_GET(self):
        path = urlparse(self.path).path

        if path == "/":
            self._send(200, self.net._page, "text/html; charset=utf-8")
            return

        if path == "/fonts/" + FONT_FILE:
            file_path = os.path.join(FONT_DIR, FONT_FILE)
            if os.path.isfile(file_path):
                with open(file_path, "rb") as f:
                    self._send(200, f.read(), "font/ttf", "max-age=3600")
            else:
                self._send(404, "font not found")  # page falls back to a system font
            return

        if path.startswith("/cards/") and path.endswith(".png"):
            slug = path[len("/cards/"):-len(".png")]
            if not _SLUG.match(slug):
                self._send(404, "not found")
                return
            file_path = os.path.join(CARD_DIR, slug + ".png")
            if os.path.isfile(file_path):
                with open(file_path, "rb") as f:
                    self._send(200, f.read(), "image/png", "max-age=300")
            else:
                self._send(200, _placeholder_card_svg(slug), "image/svg+xml", "max-age=300")
            return

        if path == "/api/state":
            cid = self._cid()
            if cid is None:
                self._send(400, "bad client id")
                return
            _, data = self.net.snapshot_for(cid)
            self._send(200, json.dumps(data), "application/json")
            return

        if path == "/api/events":
            cid = self._cid()
            if cid is None:
                self._send(400, "bad client id")
                return
            self._stream(cid)
            return

        self._send(404, "not found")

    def do_POST(self):
        if urlparse(self.path).path != "/api/cmd":
            self._send(404, "not found")
            return

        cid = self._cid()
        if cid is None:
            self._send(400, "bad client id")
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_BODY_BYTES:
                raise ValueError
            payload = json.loads(self.rfile.read(length))
        except (ValueError, json.JSONDecodeError):
            self._send(400, "bad request")
            return

        ok = self.net.submit(cid, payload)
        self._send(200 if ok else 429, "ok" if ok else "ignored")

    def _stream(self, cid):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()

        self.net.client_opened(cid)
        last = -1
        try:
            while not self.net._stopped:
                version = self.net.wait_for_change(last, KEEPALIVE_SECONDS)
                if version != last:
                    last, data = self.net.snapshot_for(cid)
                    chunk = f"data: {json.dumps(data)}\n\n"
                else:
                    chunk = ": ping\n\n"
                self.wfile.write(chunk.encode("utf-8"))
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        finally:
            self.net.client_closed(cid)