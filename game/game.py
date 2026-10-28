import pygame
<<<<<<< Updated upstream
import pygame_gui
import sys
from game.attract_mode import AttractMode
from game.classic import classicMode
from game.board import Board
from game.renderer import Renderer
=======
from game.states import AttractState
from game.setup import SetupState
from game.classic import ClassicState
>>>>>>> Stashed changes

FPS = 60


class Game:
    def __init__(self, width, height):
<<<<<<< Updated upstream
        self.width = width
        self.height = height
        global WIDTH, HEIGHT
        WIDTH = width
        HEIGHT = height

        self.board = Board()
        self.renderer = Renderer(width, height)
=======
>>>>>>> Stashed changes
        self.screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption("Connect More")
        self.clock = pygame.time.Clock()
        self.running = True

<<<<<<< Updated upstream
        self.gameStateManager = GameStateManager('attract')
        self.attract = AttractMode(width, height)
        self.level = Level(self.screen, self.gameStateManager)
        self.classic = Classic(self.screen, self.gameStateManager)

        self.states = {
            'attract': self.attract,
            'level': self.level,
            'classic': self.classic
        }

    def run(self):
        while self.running:
            self.clock.tick(FPS)
            self.handle_events()

            self.states[self.gameStateManager.get_state()].run()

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

        elif key in (pygame.K_LEFT, pygame.K_a):
            self.gameStateManager.set_state('attract')
            self.renderer.move_cursor(-1)

        elif key in (pygame.K_RIGHT, pygame.K_d):
            self.gameStateManager.set_state('level')
            self.renderer.move_cursor(1)

        elif key in (pygame.K_UP, pygame.K_w):
            self.gameStateManager.set_state('classic')
            self.renderer.move_cursor(1)

        elif key in (
                pygame.K_SPACE,
                pygame.K_RETURN,
                pygame.K_DOWN
        ):
            self.make_move(self.renderer.cursor_column)

    def handle_mouse_click(self, mouse_x):
        print("Mouse clicked at x:", mouse_x)
        return


class Level:
    def __init__(self, display, gameStateManager):
        self.display = display
        self.gameStateManager = gameStateManager

    def run(self):
        self.display.fill(('blue'))


class Classic:
    def __init__(self, display, gameStateManager):
        self.display = display
        self.gameStateManager = gameStateManager

    def run(self):
        classic = classicMode(WIDTH, HEIGHT)
        self.display.fill(('green'))
        classic.run()
        self.gameStateManager.set_state('attract')


class GameStateManager:
    def __init__(self, current_state):
        self.current_state = current_state

    def get_state(self):
        return self.current_state

    def set_state(self, state):
        self.current_state = state
=======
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
>>>>>>> Stashed changes
