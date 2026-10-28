import os
import pygame
from game.input import to_action

FONT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "assets", "fonts", "PixeloidSans-Bold.ttf"
)

BG = (20, 24, 40)
WHITE = (255, 255, 255)
YELLOW = (255, 210, 60)
GRAY = (120, 120, 130)

def draw_colored_title(screen, font, y):
    parts = [
        ("C", WHITE),
        ("o", (220, 40, 45)),       # Red
        ("nnectM", WHITE),
        ("o", YELLOW),             # Yellow
        ("re", WHITE)
    ]

    images = [
        font.render(text, True, color)
        for text, color in parts
    ]

    total_width = sum(image.get_width() for image in images)
    x = (screen.get_width() - total_width) // 2

    for image in images:
        screen.blit(image, (x, y))
        x += image.get_width()


class State:
    def __init__(self, app):
        self.app = app

    def enter(self, **kwargs): pass
    def handle_event(self, event): pass
    def update(self, dt): pass
    def draw(self, screen): pass


class AttractState(State):
    """Idle kiosk screen. Any input goes to the main menu."""
    
    def __init__(self, app):
        super().__init__(app)
        self.t = 0
        self.title_font = pygame.font.Font(FONT_PATH, 100)
        self.font = pygame.font.Font(FONT_PATH, 36)

    def enter(self, **kw):
        self.t = 0

    def handle_event(self, event):
        if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN,
                          pygame.JOYBUTTONDOWN, pygame.JOYHATMOTION):
            self.app.change_state("setup")

    def update(self, dt):
        self.t += dt

    def draw(self, screen):
        w, h = screen.get_size()
        screen.fill(BG)
        draw_colored_title(screen, self.title_font, 200)
        msg = self.font.render("Touch anywhere to start", True, YELLOW)
        screen.blit(msg, msg.get_rect(center=(w // 2, h * 0.65)))


# class MenuState(State):
#     """
#     Generic menu. items = list of (label, callback, enabled).
#     `label` may be a string or a function returning a string
#     (useful for toggles like "Power-ups: On").
#     """
#     IDLE_TIMEOUT = 60  # seconds before returning to attract screen

#     def __init__(self, app, title, items, back_to=None):
#         super().__init__(app)
#         self.title = title
#         self.items = items
#         self.back_to = back_to
#         self.index = 0
#         self.rects = []
#         self.idle = 0
#         self.title_font = pygame.font.Font(FONT_PATH, 100)
#         self.font = pygame.font.Font(FONT_PATH, 45)

#     def enter(self, **kw):
#         self.idle = 0
#         self.index = next((i for i, it in enumerate(self.items) if it[2]), 0)

#     def move(self, step):
#         for _ in range(len(self.items)):
#             self.index = (self.index + step) % len(self.items)
#             if self.items[self.index][2]:
#                 return

#     def activate(self):
#         label, callback, enabled = self.items[self.index]
#         if enabled:
#             callback()

#     def handle_event(self, event):
#         self.idle = 0
#         action = to_action(event)

#         if action == "up":
#             self.move(-1)
#         elif action == "down":
#             self.move(1)
#         elif action == "select":
#             self.activate()
#         elif action == "back" and self.back_to:
#             self.app.change_state(self.back_to)

#         elif event.type == pygame.MOUSEMOTION:
#             for i, r in enumerate(self.rects):
#                 if r.collidepoint(event.pos) and self.items[i][2]:
#                     self.index = i
#         elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
#             for i, r in enumerate(self.rects):
#                 if r.collidepoint(event.pos) and self.items[i][2]:
#                     self.index = i
#                     self.activate()

#     def update(self, dt):
#         self.idle += dt
#         if self.idle > self.IDLE_TIMEOUT:
#             self.app.change_state("attract")

#     def draw(self, screen):
#         w, h = screen.get_size()
#         screen.fill(BG)
#         draw_colored_title(screen, self.title_font, 130)

#         self.rects = []
#         for i, (label, _, enabled) in enumerate(self.items):
#             text = label() if callable(label) else label
#             if not enabled:
#                 color = GRAY
#             elif i == self.index:
#                 color = YELLOW
#             else:
#                 color = WHITE
#             if i == self.index:
#                 text = "> " + text + " <"
#             surf = self.font.render(text, True, color)
#             rect = surf.get_rect(center=(w // 2, h * 0.50 + i * h * 0.11))
#             screen.blit(surf, rect)
#             self.rects.append(rect.inflate(40, 20))  # bigger touch target