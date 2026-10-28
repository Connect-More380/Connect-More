
import os
import pygame

from game.states import State, YELLOW, WHITE, GRAY
from game.input import to_action


# --------------------
# Colors
# --------------------

BLACK = (0, 0, 0)
RED = (220, 40, 45)
DARK = (28, 32, 43)
BORDER = (95, 105, 125)


# --------------------
# Menu options
# --------------------

ROWS = ["players", "ruleset", "slider", "difficulty", "start"]

OPTIONS = {
    "players": ["Single Player", "Multiplayer"],
    "ruleset": ["Classic Mode", "Power-up Mode"],
    "difficulty": ["Easy", "Medium", "Impossible"]
}

DENSITIES = [10, 20, 30]


class SetupState(State):

    IDLE_TIMEOUT = 60

    def __init__(self, app):
        super().__init__(app)

        # Load retro font
        font_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "assets", "fonts", "PixeloidSans-Bold.ttf"
        )

        def load_font(size):
            if os.path.exists(font_path):
                return pygame.font.Font(font_path, size)
            return pygame.font.Font(None, size)

        self.title_font = load_font(92)
        self.font = load_font(30)
        self.small_font = load_font(27)
        self.start_font = load_font(42)

        # Button positions
        self.buttons = {
            "players": [
                pygame.Rect(300, 185, 325, 58),
                pygame.Rect(655, 185, 325, 58)
            ],

            "ruleset": [
                pygame.Rect(300, 280, 325, 58),
                pygame.Rect(655, 280, 325, 58)
            ],

            "difficulty": [
                pygame.Rect(300 + i * 230, 495, 210, 58)
                for i in range(3)
            ]
        }

        # Slider
        self.slider_stops = [380, 640, 900]
        self.slider_y = 415
        self.slider_area = pygame.Rect(350, 380, 580, 85)

        # Start button
        self.start_button = pygame.Rect(425, 600, 430, 70)

        self.reset()

    # --------------------
    # Reset settings
    # --------------------

    def reset(self):
        self.selected = {
            "players": 0,
            "ruleset": 0,
            "slider": 0,
            "difficulty": 1
        }

        self.focus = 0
        self.idle = 0
        self.dragging = False

    def enter(self, **kwargs):
        self.reset()

    # --------------------
    # Enable / disable options
    # --------------------

    def enabled(self, row):

        if row == "slider":
            return self.selected["ruleset"] == 1

        if row == "difficulty":
            return self.selected["players"] == 0

        return True

    # --------------------
    # Keyboard navigation
    # --------------------

    def move_focus(self, step):

        for _ in ROWS:
            self.focus = (self.focus + step) % len(ROWS)

            if self.enabled(ROWS[self.focus]):
                break

    def change_option(self, step):

        row = ROWS[self.focus]

        if row == "start":
            return

        if row == "slider":
            count = len(DENSITIES)
        else:
            count = len(OPTIONS[row])

        self.selected[row] = max(
            0,
            min(count - 1, self.selected[row] + step)
        )

    # --------------------
    # Slider
    # --------------------

    def set_slider(self, x):

        closest = min(
            range(len(self.slider_stops)),
            key=lambda i: abs(self.slider_stops[i] - x)
        )

        self.selected["slider"] = closest

    # --------------------
    # Start game
    # --------------------

    def start_game(self):

        single_player = self.selected["players"] == 0

        self.app.change_state(
            "classic",
            mode="ai" if single_player else "local",
            powerups=self.selected["ruleset"] == 1,
            slider=DENSITIES[self.selected["slider"]],
            difficulty=OPTIONS["difficulty"][
                self.selected["difficulty"]
            ].lower()
        )

    # --------------------
    # Input handling
    # --------------------

    def handle_event(self, event):

        # Reset inactivity timer
        if event.type in (
            pygame.KEYDOWN,
            pygame.MOUSEBUTTONDOWN,
            pygame.MOUSEMOTION,
            pygame.JOYBUTTONDOWN,
            pygame.JOYHATMOTION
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
            self.app.change_state("main_menu")

        # Mouse click
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:

            for row, rects in self.buttons.items():

                if not self.enabled(row):
                    continue

                for i, rect in enumerate(rects):

                    if rect.collidepoint(event.pos):
                        self.selected[row] = i
                        self.focus = ROWS.index(row)
                        return

            # Slider click
            if (
                self.enabled("slider")
                and self.slider_area.collidepoint(event.pos)
            ):
                self.focus = ROWS.index("slider")
                self.dragging = True
                self.set_slider(event.pos[0])

            # Start button
            elif self.start_button.collidepoint(event.pos):
                self.start_game()

        # Slider dragging
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            self.set_slider(event.pos[0])

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging = False

    # --------------------
    # Update
    # --------------------

    def update(self, dt):

        self.idle += dt

        if self.idle >= self.IDLE_TIMEOUT:
            self.app.change_state("attract")

    # --------------------
    # Draw text
    # --------------------

    def draw_text(self, screen, text, font, color, center):

        image = font.render(text, True, color)

        screen.blit(
            image,
            image.get_rect(center=center)
        )

    # --------------------
    # Draw title
    # --------------------

    def draw_title(self, screen):

        parts = [
            ("C", WHITE),
            ("o", RED),
            ("nnectM", WHITE),
            ("o", YELLOW),
            ("re", WHITE)
        ]

        images = [
            self.title_font.render(text, True, color)
            for text, color in parts
        ]

        total_width = sum(image.get_width() for image in images)

        x = (screen.get_width() - total_width) // 2

        for image in images:
            screen.blit(image, (x, 48))
            x += image.get_width()

    # --------------------
    # Draw button
    # --------------------

    def draw_button(
        self,
        screen,
        rect,
        text,
        selected,
        enabled=True,
        focused=False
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

        # Rounded button
        pygame.draw.rect(
            screen,
            fill,
            rect,
            border_radius=10
        )

        pygame.draw.rect(
            screen,
            border,
            rect,
            2,
            border_radius=10
        )

        # Button text
        font = self.start_font if text == "START GAME" else self.font

        self.draw_text(
            screen,
            text,
            font,
            text_color,
            rect.center
        )

    # --------------------
    # Draw slider
    # --------------------

    def draw_slider(self, screen):

        active = self.enabled("slider")

        x0 = self.slider_stops[0]
        x1 = self.slider_stops[-1]

        knob_x = self.slider_stops[self.selected["slider"]]

        track_color = BORDER if active else (45, 45, 50)

        # Slider track
        pygame.draw.line(
            screen,
            track_color,
            (x0, self.slider_y),
            (x1, self.slider_y),
            7
        )

        # Yellow filled section
        if active:
            pygame.draw.line(
                screen,
                YELLOW,
                (x0, self.slider_y),
                (knob_x, self.slider_y),
                7
            )

        # Slider values
        for x, value in zip(self.slider_stops, DENSITIES):

            pygame.draw.line(
                screen,
                track_color,
                (x, self.slider_y + 12),
                (x, self.slider_y + 19),
                2
            )

            self.draw_text(
                screen,
                str(value),
                self.small_font,
                WHITE if active else GRAY,
                (x, self.slider_y + 35)
            )

        # Slider knob
        pygame.draw.circle(
            screen,
            YELLOW if active else GRAY,
            (knob_x, self.slider_y),
            13
        )

        if active and ROWS[self.focus] == "slider":
            pygame.draw.circle(
                screen,
                WHITE,
                (knob_x, self.slider_y),
                17,
                2
            )

    # --------------------
    # Draw complete menu
    # --------------------

    def draw(self, screen):

        screen.fill((20, 24, 40))

        self.draw_title(screen)

        # Selection buttons
        for row in ("players", "ruleset", "difficulty"):

            active = self.enabled(row)

            for i, (rect, label) in enumerate(
                zip(self.buttons[row], OPTIONS[row])
            ):

                self.draw_button(
                    screen,
                    rect,
                    label,
                    i == self.selected[row],
                    active,
                    ROWS[self.focus] == row
                    and i == self.selected[row]
                )

        # Slider
        self.draw_slider(screen)

        # Start game
        self.draw_button(
            screen,
            self.start_button,
            "START GAME",
            True,
            True,
            ROWS[self.focus] == "start"
        )
