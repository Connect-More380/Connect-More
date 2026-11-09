import os
import pygame

from game.input import to_action

FONT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "assets", "fonts", "PixeloidSans-Bold.ttf"
)

BG = (20, 24, 40)
WHITE = (255, 255, 255)
YELLOW = (255, 220, 50)
GRAY = (140, 145, 160)


def load_font(size):
    project_root = os.path.dirname(os.path.dirname(__file__))
    font_path = os.path.join(
        project_root, "assets", "fonts", "PixeloidSans-Bold.ttf"
    )

    if os.path.exists(font_path):
        return pygame.font.Font(font_path, size)

    return pygame.font.Font(None, size)


def draw_colored_title(screen, font, y):
    parts = [
        ("C", WHITE),
        ("o", (230, 55, 65)),
        ("nnectM", WHITE),
        ("o", YELLOW),
        ("re", WHITE),
    ]

    images = [font.render(text, True, color) for text, color in parts]
    x = (screen.get_width() - sum(img.get_width() for img in images)) // 2

    for img in images:
        screen.blit(img, (x, y))
        x += img.get_width()


class State:
    def __init__(self, app):
        self.app = app

    def enter(self, **kwargs):
        pass

    def handle_event(self, event):
        pass

    def update(self, dt):
        pass

    def draw(self, screen):
        pass


class TitleScreenState(State):
    """Initial screen shown when Connect More starts."""

    def __init__(self, app):
        super().__init__(app)
        self.title_font = pygame.font.Font(FONT_PATH, 100)
        self.font = pygame.font.Font(FONT_PATH, 36)

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            self.app.running = False
            return

        action = to_action(event)

        if action == "back":
            # Escape quits from the title screen.
            self.app.running = False

        elif action is not None:
            # Any mapped keyboard/controller action starts attract mode.
            self.app.gameStateManager.set_state("attract")

        elif event.type == pygame.MOUSEBUTTONDOWN:
            self.app.gameStateManager.set_state("attract")

    def enter(self, **kwargs):
        if self.app.net is not None:
            self.app.net.publish({"phase": "idle"})

    def update(self, dt):
        net = self.app.net
        if net is None:
            return

        net.publish({"phase": "idle"})

        # A phone connecting (or tapping "open menu") skips straight to setup.
        for event in net.poll():
            if event[0] == "connect" or (
                    event[0] == "cmd" and event[2]["type"] == "wake"
            ):
                self.app.gameStateManager.set_state("setup")
                return

    def draw(self, screen):
        screen.fill(BG)

        draw_colored_title(
            screen,
            self.title_font,
            int(self.app.height * 0.30),
        )

        prompt = self.font.render(
            "Touch anywhere to start", True, WHITE
)

        screen.blit(
            prompt,
            prompt.get_rect(
                center=(
                    self.app.width // 2,
                    int(self.app.height * 0.68),
                )
            ),
        )

        from game.join_panel import draw_join_panel, draw_connected_badge

        net = self.app.net
        if net is not None:
            if net.connected_seats():
                draw_connected_badge(screen)
            else:
                draw_join_panel(
                    screen, net, "Use your phone\nas the controller"
                )