import pygame

from game.board import Board
from game.renderer import Renderer
from game.state_manager import GameStateManager
from game.net_server import NetServer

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

        # Phone-play server. If it cannot start (port in use, missing
        # file), the kiosk still works exactly as before without phones.
        self.net = None
        try:
            self.net = NetServer()
            self.net.start()
            print(f"Phone server listening on port {self.net.port}; "
                  f"QR codes point to {self.net.public_host}")
        except Exception as error:
            print(f"Phone server failed to start: {error}")
            self.net = None

        # The title and the AI demo are one screen now (attract mode).
        self.gameStateManager = GameStateManager(
            self,
            initial_state="attract",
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

        if self.net is not None:
            self.net.stop()
        pygame.quit()