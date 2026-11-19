import os
import pygame

from game.states import State, YELLOW, WHITE, GRAY, draw_colored_title
from game.input import to_action


BLACK = (0, 0, 0)
DARK = (28, 32, 43)
BORDER = (95, 105, 125)
BG = (20, 24, 40)

ROWS = ["players", "ruleset", "slider", "difficulty", "start"]

OPTIONS = {
    "players": ["Single Player", "Multiplayer"],
    "ruleset": ["Classic Mode", "Power-up Mode"],
    "difficulty": ["Easy", "Normal", "Impossible"],
}

DENSITIES = [10, 20, 30]


class SetupState(State):
    """Menu for selecting players, game mode, board size, and difficulty."""

    IDLE_TIMEOUT = 90

    def __init__(self, app):
        super().__init__(app)

        font_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "assets",
            "fonts",
            "PixeloidSans-Bold.ttf",
        )

        def load_font(size):
            if os.path.exists(font_path):
                return pygame.font.Font(font_path, size)
            return pygame.font.Font(None, size)

        self.title_font = load_font(92)
        self.font = load_font(30)
        self.small_font = load_font(27)
        self.start_font = load_font(42)

        self.buttons = {}
        self.slider_stops = []
        self.slider_y = 0
        self.slider_area = pygame.Rect(0, 0, 0, 0)
        self.start_button = pygame.Rect(0, 0, 0, 0)

        self._layout()
        self.reset()

    def _layout(self):
        width = self.app.width
        height = self.app.height

        scale_x = width / 1280
        scale_y = height / 720

        def rect(x, y, w, h):
            return pygame.Rect(
                round(x * scale_x),
                round(y * scale_y),
                round(w * scale_x),
                round(h * scale_y),
            )

        self.buttons = {
            "players": [
                rect(300, 185, 325, 58),
                rect(655, 185, 325, 58),
            ],
            "ruleset": [
                rect(300, 280, 325, 58),
                rect(655, 280, 325, 58),
            ],
            "difficulty": [
                rect(300 + i * 230, 495, 210, 58)
                for i in range(3)
            ],
        }

        self.slider_stops = [
            round(x * scale_x) for x in (380, 640, 900)
        ]
        self.slider_y = round(415 * scale_y)
        self.slider_area = rect(350, 380, 580, 85)
        self.start_button = rect(425, 600, 430, 70)

    def reset(self):
        self.selected = {
            "players": 0,
            "ruleset": 0,
            "slider": 0,
            "difficulty": 1,
        }

        self.focus = 0
        self.idle = 0
        self.dragging = False
        self.start_error = ""

    def enter(self, **kwargs):
        self.reset()

    def enabled(self, row):
        if row == "slider":
            return self.selected["ruleset"] == 1

        if row == "difficulty":
            return self.selected["players"] == 0

        return True

    def move_focus(self, step):
        for _ in ROWS:
            self.focus = (self.focus + step) % len(ROWS)

            if self.enabled(ROWS[self.focus]):
                break

    def change_option(self, step):
        row = ROWS[self.focus]

        if row == "start" or not self.enabled(row):
            return

        if row == "slider":
            count = len(DENSITIES)
        else:
            count = len(OPTIONS[row])

        self.selected[row] = max(
            0,
            min(count - 1, self.selected[row] + step),
        )

    def set_slider(self, x):
        self.selected["slider"] = min(
            range(len(self.slider_stops)),
            key=lambda i: abs(self.slider_stops[i] - x),
        )

    def start_game(self):
        single_player = self.selected["players"] == 0
        if not single_player:
            phones = self.app.net.connected_seats() if self.app.net is not None else []
            if len(phones) < 2:
                self.start_error = "Connect both phones before starting."
                return
        self.start_error = ""
        is_powerup = self.selected["ruleset"] == 1

        difficulty = OPTIONS["difficulty"][
            self.selected["difficulty"]
        ].lower()

        self.app.game_settings = {
            "mode": "ai" if single_player else "local",
            "ruleset": "powerup" if is_powerup else "classic",
            "powerups": is_powerup,
            "slider": DENSITIES[self.selected["slider"]],
            "difficulty": difficulty,
        }

        # Which seats are driven by a phone. A seat with no phone is played
        # on the kiosk exactly as before; in single player seat 2 is the AI.
        net = self.app.net
        phones = net.connected_seats() if net is not None else []
        self.app.game_settings["seats"] = {
            1: "phone" if 1 in phones else "kiosk",
            2: "ai" if single_player else ("phone" if 2 in phones else "kiosk"),
        }

        self.app.gameStateManager.set_state(
            "powerup" if is_powerup else "classic"
        )

    def handle_event(self, event):
        if event.type in (
                pygame.KEYDOWN,
                pygame.MOUSEBUTTONDOWN,
                pygame.MOUSEMOTION,
                pygame.JOYBUTTONDOWN,
                pygame.JOYHATMOTION,
        ):
            self.idle = 0

        action = to_action(event)

        if action == "up":
            self.move_focus(-1)

        elif action == "down":
            self.move_focus(1)

        elif action == "left":
            self.change_option(-1)

        elif action == "right":
            self.change_option(1)

        elif action == "select":
            if ROWS[self.focus] == "start":
                self.start_game()
            else:
                self.move_focus(1)

        elif action == "back":
            # Return to the AI-vs-AI attract demo.
            self.app.gameStateManager.set_state("attract")
            return

        if (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
        ):
            for row, rects in self.buttons.items():
                if not self.enabled(row):
                    continue

                for i, button_rect in enumerate(rects):
                    if button_rect.collidepoint(event.pos):
                        self.selected[row] = i
                        self.focus = ROWS.index(row)
                        return

            if (
                    self.enabled("slider")
                    and self.slider_area.collidepoint(event.pos)
            ):
                self.focus = ROWS.index("slider")
                self.dragging = True
                self.set_slider(event.pos[0])

            elif self.start_button.collidepoint(event.pos):
                self.start_game()

        elif (
                event.type == pygame.MOUSEMOTION
                and self.dragging
        ):
            self.set_slider(event.pos[0])

        elif (
                event.type == pygame.MOUSEBUTTONUP
                and event.button == 1
        ):
            self.dragging = False

    # ------------------------------------------------------------------
    # PHONE CONTROLLER
    # ------------------------------------------------------------------
    def snapshot(self):
        """What the phone needs to draw this same menu."""
        return {
            "phase": "setup",
            "menu_time": max(0, int(self.IDLE_TIMEOUT - self.idle + 0.999)),
            "start_allowed": (
                self.selected["players"] == 0
                or (
                    self.app.net is not None
                    and len(self.app.net.connected_seats()) == 2
                )
            ),
            "menu": {
                "selected": dict(self.selected),
                "enabled": {row: self.enabled(row) for row in ROWS if row != "start"},
                "options": {
                    "players": OPTIONS["players"],
                    "ruleset": OPTIONS["ruleset"],
                    "difficulty": OPTIONS["difficulty"],
                    "slider": [str(value) for value in DENSITIES],
                },
            },
        }

    def process_network(self):
        net = self.app.net
        if net is None:
            return

        for event in net.poll():
            if event[0] != "cmd":
                continue
            _, seat, command = event
            if seat != 1 or command["type"] != "menu":
                continue  # only Player 1's phone drives the menu

            self.idle = 0

            if command["action"] == "set":
                row = command["row"]
                count = len(DENSITIES) if row == "slider" else len(OPTIONS[row])
                if self.enabled(row) and command["index"] < count:
                    self.selected[row] = command["index"]
                    self.focus = ROWS.index(row)

            elif command["action"] == "start":
                self.start_game()
                return

        # Publish after applying commands so phones never lag a frame.
        net.publish(self.snapshot())

    def update(self, dt):
        self.process_network()
        self.idle += dt

        if self.idle >= self.IDLE_TIMEOUT:
            self.app.gameStateManager.set_state("attract")

    def draw_text(self, screen, text, font, color, center):
        image = font.render(text, True, color)
        screen.blit(image, image.get_rect(center=center))

    def draw_button(
            self,
            screen,
            rect,
            text,
            selected,
            enabled=True,
            focused=False,
    ):
        if not enabled:
            fill = (22, 22, 25)
            text_color = GRAY
            border = (45, 45, 50)
        elif selected:
            fill = YELLOW
            text_color = BLACK
            border = WHITE if focused else BORDER
        else:
            fill = DARK
            text_color = WHITE
            border = WHITE if focused else BORDER

        pygame.draw.rect(screen, fill, rect, border_radius=10)
        pygame.draw.rect(
            screen, border, rect, 2, border_radius=10
        )

        font = self.start_font if text == "START GAME" else self.font

        self.draw_text(
            screen,
            text,
            font,
            text_color,
            rect.center,
        )

    def draw_slider(self, screen):
        active = self.enabled("slider")

        x0 = self.slider_stops[0]
        x1 = self.slider_stops[-1]
        knob_x = self.slider_stops[self.selected["slider"]]

        track_color = BORDER if active else (45, 45, 50)

        pygame.draw.line(
            screen, track_color,
            (x0, self.slider_y),
            (x1, self.slider_y),
            7,
        )

        if active:
            pygame.draw.line(
                screen, YELLOW,
                (x0, self.slider_y),
                (knob_x, self.slider_y),
                7,
            )

        for x, value in zip(self.slider_stops, DENSITIES):
            pygame.draw.line(
                screen, track_color,
                (x, self.slider_y + 12),
                (x, self.slider_y + 19),
                2,
            )

            self.draw_text(
                screen,
                str(value),
                self.small_font,
                WHITE if active else GRAY,
                (x, self.slider_y + 35),
            )

        pygame.draw.circle(
            screen,
            YELLOW if active else GRAY,
            (knob_x, self.slider_y),
            13,
        )

        if active and ROWS[self.focus] == "slider":
            pygame.draw.circle(
                screen,
                WHITE,
                (knob_x, self.slider_y),
                17,
                2,
            )

    def draw(self, screen):
        screen.fill(BG)

        draw_colored_title(
            screen,
            self.title_font,
            round(self.app.height * 0.067),
        )

        labels = {
            "players": OPTIONS["players"],
            "ruleset": OPTIONS["ruleset"],
            "difficulty": OPTIONS["difficulty"],
        }

        for row in ("players", "ruleset", "difficulty"):
            active = self.enabled(row)

            for i, (button_rect, label) in enumerate(
                    zip(self.buttons[row], labels[row])
            ):
                self.draw_button(
                    screen,
                    button_rect,
                    label,
                    i == self.selected[row],
                    active,
                    ROWS[self.focus] == row
                    and i == self.selected[row],
                    )

        self.draw_text(
            screen,
            "POWERUP DENSITY",
            self.small_font,
            WHITE if self.enabled("slider") else GRAY,
            (
                self.app.width // 2,
                round(self.app.height * 0.51),
            ),
        )

        self.draw_slider(screen)

        self.draw_button(
            screen,
            self.start_button,
            "START GAME",
            True,
            (
                self.selected["players"] == 0
                or (
                    self.app.net is not None
                    and len(self.app.net.connected_seats()) == 2
                )
            ),
            ROWS[self.focus] == "start",
            )

        remaining = max(0, int(self.IDLE_TIMEOUT - self.idle + 0.999))
        timer_color = (239, 68, 68) if remaining <= 10 else (
            YELLOW if remaining <= 15 else WHITE
        )
        timer_text = self.small_font.render(
            f"Time remaining: {remaining // 60}:{remaining % 60:02d}",
            True,
            timer_color,
        )
        screen.blit(timer_text, timer_text.get_rect(topright=(self.app.width - 25, 25)))

        if self.start_error:
            error = self.small_font.render(self.start_error, True, (255, 90, 90))
            screen.blit(error, error.get_rect(center=(self.app.width // 2, self.start_button.top - 25)))

        self.draw_phone_panel(screen)

    def draw_phone_panel(self, screen):
        from game.join_panel import draw_join_panel, draw_connected_badge

        net = self.app.net
        if net is None:
            return

        phones = net.connected_seats()
        multiplayer = self.selected["players"] == 1

        if not phones:
            draw_join_panel(screen, net, "Use your phone\nas the controller")
        elif multiplayer and 2 not in phones:
            draw_join_panel(
                screen, net, "Player 2:\nscan to join",
            )
        else:
            draw_connected_badge(
                screen, "PHONES CONNECTED" if len(phones) > 1 else "PHONE CONNECTED"
            )