import pygame

from game.board import Board
from game.renderer import Renderer
from game.state_manager import GameStateManager

FPS = 60


class Game:
    def __init__(self, width, height):
        pygame.init()

        self.width = width
        self.height = height
        self.screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption("Connect More")
        self.clock = pygame.time.Clock()

        self.board = Board()
        self.renderer = Renderer(width, height)

        self.current_player = 1
        self.winner = 0
        self.running = True

        self.game_settings = {
            "mode": "ai",
            "ruleset": "classic",
            "powerups": False,
            "slider": 10,
            "difficulty": "normal",
        }

        # Start on the title screen, not the AI demo.
        self.gameStateManager = GameStateManager(
            self,
            initial_state="title",
        )

    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    break

                self.gameStateManager.handle_event(event)

                if not self.running:
                    break

            if not self.running:
                break

            state_name = self.gameStateManager.get_state()

            if state_name in ("attract", "classic", "powerup"):
                # These modes own their own run loops.
                self.gameStateManager.run_current_mode()
            else:
                self.gameStateManager.update(dt)
                self.gameStateManager.draw(self.screen)
                pygame.display.flip()

        pygame.quit()