import pygame
from game.states import AttractState
from game.setup import SetupState
from game.classic import ClassicState

FPS = 60


class Game:
    def __init__(self, width, height):
        self.screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption("Connect More")
        self.clock = pygame.time.Clock()
        self.running = True

        pygame.joystick.init()
        self.joysticks = [pygame.joystick.Joystick(i)
                          for i in range(pygame.joystick.get_count())]

        self.states = {
            "attract": AttractState(self),
            # "main_menu": MenuState(self, "Connect More", [
            #     ("Play", lambda: self.change_state("setup"), True),
            #     ("Quit", self.quit, True),
            # ], back_to="attract"),
            "setup": SetupState(self),
            "classic": ClassicState(self),
        }
        self.current = None
        self.change_state("attract")

    def change_state(self, name, **kwargs):
        self.current = self.states[name]
        self.current.enter(**kwargs)

    def quit(self):
        self.running = False

    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                else:
                    self.current.handle_event(event)
            self.current.update(dt)
            self.current.draw(self.screen)
            pygame.display.flip()