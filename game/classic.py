import copy
import time

import pygame

from game import renderer
from game.board import Board
from game.renderer import Renderer
from game.AI import AIPlayer


FPS = 60
MOVE_DELAY = 0.7


class classicMode:
    def __init__(
            self,
            width,
            height,
            multiplayer=False,
            difficulty="easy",
            net=None,
            seats=None,
            renderer=None
    ):
        self.width = width
        self.height = height

        self.board = Board()

        self.renderer = Renderer(width, height) if renderer is None else renderer
        if renderer is not None:
            self.renderer.reset()

        self.clock = pygame.time.Clock()

        self.multiplayer = multiplayer
        self.ruleset = "classic"
        self._leaderboard_recorded = False
        self.ai = None

        if not multiplayer:
            self.ai = AIPlayer(difficulty)

        self.current_player = 1
        self.winner = 0
        self.running = True
        self.ai_move_timer = 0
        self.ai_move_delay = MOVE_DELAY
        self.turn_timer = 30.0
        self.missed_turns = {1: False, 2: False}
        self.timeout_move_in_progress = False
        self.return_request = None
        self.timeout_warning = None
        self.results_timer = 10.0

        # Phone play. net is None for kiosk-only games, so Classic Mode
        # behaves exactly as before. seats maps player number to
        # "phone" or "kiosk".
        self.net = net
        self.seats = seats or {1: "kiosk", 2: "kiosk"}
        self.net_font = pygame.font.Font(None, 28)
        self.phone_input = False   # True only while applying a phone command
        self.exit_to = "attract"   # where ModeState goes when this mode ends

    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            self.handle_events()
            self.process_network()
            self.update_return_request()
            self.update_turn_timer(dt)
            self.update_results_timer(dt)

            # Wait before the AI makes its move.
            if (
                    not self.multiplayer
                    and self.current_player == 2
                    and self.winner == 0
            ):
                self.ai_move_timer += self.clock.get_time() / 1000

                if self.ai_move_timer >= self.ai_move_delay:
                    self.make_ai_move()
                    self.ai_move_timer = 0
            else:
                self.ai_move_timer = 0

            # Always draw the board, regardless of whose turn it is.
            self.renderer.draw(
                self.board,
                self.current_player,
                self.winner,
                self.turn_timer if (self.multiplayer or self.current_player == 1) else None,
            )
            self.draw_timeout_message()
            self.draw_results_timer()
            self.draw_net_overlay()
            self.publish_state()

            pygame.display.flip()

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.KEYDOWN:
                self.handle_key(event.key)

            elif (
                    event.type == pygame.MOUSEBUTTONDOWN
                    and event.button == 1
            ):
                self.handle_mouse_click(event.pos[0])

    def handle_key(self, key):
        if key == pygame.K_ESCAPE:
            self.running = False
            return
        if key == pygame.K_r:
            self.restart()
            return
        # Ignore input while the AI is thinking or playing.
        if (
                not self.multiplayer
                and self.current_player == 2
        ) or self.winner != 0:
            return

        # A phone owns this turn; the kiosk keyboard must not play it.
        if (
                self.seats.get(self.current_player) == "phone"
                and not self.phone_input
        ):
            return

        if key in (pygame.K_LEFT, pygame.K_a):
            self.renderer.move_cursor(-1)

        elif key in (pygame.K_RIGHT, pygame.K_d):
            self.renderer.move_cursor(1)

        elif key in (
                pygame.K_SPACE,
                pygame.K_RETURN,
                pygame.K_DOWN
        ):
            self.make_move(self.renderer.cursor_column)

    def handle_mouse_click(self, mouse_x):
        if (
                not self.multiplayer
                and self.current_player == 2
        ) or self.winner != 0:
            return

        if self.seats.get(self.current_player) == "phone":
            return

        column = self.renderer.column_at_x(mouse_x)

        if column is not None:
            self.renderer.cursor_column = column
            self.make_move(column)

    def make_move(self, column):
        if self.winner != 0:
            return

        # Only human moves come through this method.
        if not self.multiplayer and self.current_player == 2:
            return
        
    

        row = self.board.drop_piece(column, self.current_player)

        if row is None:
            return

        if self.timeout_warning == self.current_player:
            self.timeout_warning = None
        
        #self.renderer.trigger_drop_anim(self.current_player, column, row)
        
        if self.board.check_win(
                row, column, self.current_player
        ):
            self.winner = self.current_player
            return

        if self.board.is_full():
            self.winner = 3
            return

        self.missed_turns[self.current_player] = False
        self.current_player = (
            2 if self.current_player == 1 else 1
        )
        self.turn_timer = 30.0

    def make_ai_move(self):
        column = self.ai.choose_move(self.board)

        if column is None:
            self.winner = 3
            return

        row = self.board.drop_piece(column, 2)

        if row is None:
            return

        if self.board.check_win(row, column, 2):
            self.winner = 2

        elif self.board.is_full():
            self.winner = 3

        else:
            self.current_player = 1
            self.turn_timer = 30.0

    def update_turn_timer(self, dt):
        if self.winner != 0 or (not self.multiplayer and self.current_player == 2):
            return
        self.turn_timer -= dt
        if self.turn_timer <= 0:
            self.handle_turn_timeout()

    def handle_turn_timeout(self):
        player = self.current_player
        if self.missed_turns[player]:
            self.winner = 2 if player == 1 else 1
            return
        self.missed_turns[player] = True
        self.timeout_warning = player
        self.make_timeout_move(player)

    def update_results_timer(self, dt):
        if self.winner == 0:
            return
        if not self._leaderboard_recorded:
            self._leaderboard_recorded = True
            if self.multiplayer and self.net is not None and self.winner in (1, 2):
                from game.leaderboard import record_win

                name = self.net.get_player_name(self.winner)
                record_win(self.ruleset, name)
        self.results_timer -= dt
        if self.results_timer <= 0:
            self.exit_to = "setup"
            self.running = False

    def draw_results_timer(self):
        if self.winner == 0:
            return
        seconds = max(0, int(self.results_timer + 0.999))
        text = self.net_font.render(
            f"Returning to menu in {seconds} seconds", True, (255, 255, 255)
        )
        rect = text.get_rect(center=(self.width // 2, 88))
        self.renderer.screen.blit(text, rect)

    def make_timeout_move(self, player):
        test_board = copy.deepcopy(self.board)
        if player == 1:
            for row in test_board.grid:
                for column, piece in enumerate(row):
                    if piece == 1:
                        row[column] = 2
                    elif piece == 2:
                        row[column] = 1
        ai = AIPlayer("normal")
        column = ai.choose_move(test_board)
        if column is None:
            self.winner = 3
            return
        row = self.board.drop_piece(column, player)
        if row is None:
            self.winner = 3
        elif self.board.check_win(row, column, player):
            self.winner = player
        elif self.board.is_full():
            self.winner = 3
        else:
            self.current_player = 2 if player == 1 else 1
            self.turn_timer = 30.0

    def draw_timeout_message(self):
        if self.timeout_warning is None:
            return
        message = (
            f"Player {self.timeout_warning} timed out. AI made the move. "
            "Next timeout loses."
        )
        text = self.net_font.render(message, True, (255, 255, 255))
        rect = text.get_rect(center=(self.width // 2, 88))
        background = pygame.Surface(rect.inflate(20, 10).size, pygame.SRCALPHA)
        background.fill((20, 24, 40, 210))
        self.renderer.screen.blit(background, rect.inflate(20, 10))
        self.renderer.screen.blit(text, rect)

    def update_return_request(self):
        if self.return_request is None:
            return
        online = (
            self.net.connected_seats()
            if self.net is not None else []
        )
        phone_players = [
            seat for seat in (1, 2)
            if self.seats.get(seat) == "phone" and seat in online
        ]
        if len(phone_players) == 1:
            if phone_players[0] == self.return_request["requester"]:
                self.exit_to = "setup"
                self.running = False
            else:
                self.return_request = None
        elif not phone_players or time.monotonic() >= self.return_request["deadline"]:
            self.return_request = None

    def request_return(self, seat):
        if self.seats.get(seat) != "phone":
            return
        online = self.net.connected_seats() if self.net is not None else []
        phone_players = [
            player for player in (1, 2)
            if self.seats.get(player) == "phone" and player in online
        ]
        if len(phone_players) <= 1:
            self.exit_to = "setup"
            self.running = False
            return
        now = time.monotonic()
        if self.return_request is not None and now >= self.return_request["deadline"]:
            self.return_request = None
        if self.return_request is None:
            self.return_request = {
                "requester": seat,
                "agreed": {seat},
                "deadline": now + 10.0,
            }
        elif seat != self.return_request["requester"]:
            self.return_request["agreed"].add(seat)
            if len(self.return_request["agreed"]) == 2:
                self.exit_to = "setup"
                self.running = False

    # ==========================================
    # PHONE CONTROLLER
    # ==========================================
    # A phone sends the same intents as the keyboard (left, right, drop,
    # power-up 1-5, cancel). They are turned into key presses and go through
    # handle_key, so Classic and Power-Up rules live in exactly one place.

    def restart(self):
        """Start a fresh game with the same settings, seats and phones."""
        self.__init__(
            self.width,
            self.height,
            multiplayer=self.multiplayer,
            difficulty=self.ai.difficulty if self.ai else "easy",
            net=self.net,
            seats=self.seats,
        )

    def process_network(self):
        """Apply commands queued by phones. The kiosk stays authoritative."""
        if self.net is None:
            return

        for event in self.net.poll():
            if event[0] != "cmd":
                continue
            _, seat, command = event
            if self.seats.get(seat) == "phone":
                self.handle_remote_command(seat, command)

    def press_from_phone(self, key):
        self.phone_input = True
        try:
            self.handle_key(key)
        finally:
            self.phone_input = False

    def handle_remote_command(self, seat, command):
        kind = command["type"]

        # After game over either phone can rematch or go back to the menu.
        if kind == "rematch":
            if self.winner != 0:
                self.restart()
            return

        if kind in ("quit", "return"):
            self.request_return(seat)
            return

        # Everything else is only accepted from the player whose turn it is.
        if self.winner != 0 or seat != self.current_player:
            return

        if kind == "move":
            self.press_from_phone(
                pygame.K_LEFT if command["dir"] < 0 else pygame.K_RIGHT
            )

        elif kind == "drop":
            self.press_from_phone(pygame.K_RETURN)

    def snapshot(self):
        """Everything a phone needs to draw the controller."""
        return {
            "phase": "over" if self.winner != 0 else "playing",
            "ruleset": "classic",
            "turn": self.current_player,
            "winner": self.winner,
            "cursor": self.renderer.cursor_column,
            "seats": {str(seat): kind for seat, kind in self.seats.items()},
            "message": (
                f"Player {self.timeout_warning} timed out. AI made the move. Next timeout loses."
                if self.timeout_warning is not None else ""
            ),
            "timeout_warning": self.timeout_warning,
            "turn_time": (
                max(0, int(self.turn_timer + 0.999))
                if self.multiplayer or self.current_player == 1 else None
            ),
            "return_request": (
                {
                    "requester": self.return_request["requester"],
                    "remaining": max(0, int(self.return_request["deadline"] - time.monotonic() + 0.999)),
                    "waiting_for": 2 if self.return_request["requester"] == 1 else 1,
                }
                if self.return_request is not None else None
            ),
        }

    def publish_state(self):
        if self.net is not None:
            self.net.publish(self.snapshot())

    def draw_net_overlay(self):
        """Phone status at the bottom of the kiosk screen."""
        if self.net is None:
            return

        screen = self.renderer.screen
        height = screen.get_height()
        width = screen.get_width()

        colors = {1: (230, 55, 65), 2: (255, 220, 50)}
        missing = []
        for seat, left in ((1, True), (2, False)):
            kind = self.seats[seat]
            if kind == "phone":
                online = self.net.is_connected(seat)
                state = "phone" if online else "phone (reconnecting...)"
                if not online:
                    missing.append(seat)
            elif kind == "ai":
                state = "computer"
            else:
                state = "this screen"
            text = self.net_font.render(f"Player {seat}: {state}", True, colors[seat])
            rect = text.get_rect(bottom=height - 14)
            if left:
                rect.left = 20
            else:
                rect.right = width - 20
            screen.blit(text, rect)

        # A phone dropped out: show the QR so it (or a new phone) can rejoin.
        if missing and self.winner == 0:
            from game.join_panel import draw_join_panel

            draw_join_panel(
                screen, self.net,
                f"Player {missing[0]}: scan\nto reconnect",
                corner="topright",
            )