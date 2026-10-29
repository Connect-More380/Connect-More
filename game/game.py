import pygame
import pygame_gui
import sys
from game.attract_mode import AttractMode
from game.classic import classicMode
from game.powerup_mode import powerupMode
from game.board import Board
from game.renderer import Renderer

FPS = 60


class Game:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        global WIDTH, HEIGHT
        WIDTH = width
        HEIGHT = height

        self.board = Board()
        self.renderer = Renderer(width, height)
        self.screen = pygame.display.set_mode((width, height))
        self.clock = pygame.time.Clock()
        self.current_player = 1
        self.winner = 0
        self.running = True

        self.gameStateManager = GameStateManager('attract')
        self.attract = AttractMode(width, height)
        self.level = Level(self.screen, self.gameStateManager)
        self.classic = Classic(self.screen, self.gameStateManager)
        self.powerup = PowerUp(self.screen, self.gameStateManager)

        self.states = {
            'attract': self.attract,
            'level': self.level,
            'classic': self.classic,
            'powerup': self.powerup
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

        elif key == pygame.K_p:
            self.gameStateManager.set_state('powerup')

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


class PowerUp:
    def __init__(self, display, gameStateManager):
        self.display = display
        self.gameStateManager = gameStateManager

    def run(self):
        powerup = powerupMode(WIDTH, HEIGHT)
        powerup.run()
        self.gameStateManager.set_state('attract')


class GameStateManager:
    def __init__(self, current_state):
        self.current_state = current_state

    def get_state(self):
        return self.current_state

    def set_state(self, state):
        self.current_state = state