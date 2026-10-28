import pygame

from game.board import Board
from game.renderer import Renderer
from game.AI import AIPlayer


FPS = 60
MOVE_DELAY = 0.5
RESTART_DELAY = 2.0


class AttractMode:
    def __init__(self, width, height):
        self.width = width
        self.height = height

        self.board = Board()
        self.renderer = Renderer(width, height)
        self.clock = pygame.time.Clock()

        # Two independent AI players.
        self.ai_one = AIPlayer(difficulty="impossible")
        self.ai_two = AIPlayer(difficulty="impossible")

        self.current_player = 1
        self.winner = 0
        self.running = True

        self.move_timer = 0
        self.restart_timer = 0

    def run(self):
        while self.running:
            delta_time = self.clock.tick(FPS) / 1000

            self.handle_events()

            if self.winner == 0:
                self.move_timer += delta_time

                if self.move_timer >= MOVE_DELAY:
                    self.make_ai_move()
                    self.move_timer = 0
            else:
                self.restart_timer += delta_time

                if self.restart_timer >= RESTART_DELAY:
                    self.reset_game()

            self.renderer.draw(
                self.board,
                self.current_player,
                self.winner
            )

            pygame.display.flip()

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False

    def make_ai_move(self):
        if self.current_player == 1:
            ai = self.ai_one
        else:
            ai = self.ai_two

        column = ai.choose_move(self.board)

        if column is None:
            self.winner = 3
            return

        row = self.board.drop_piece(
            column,
            self.current_player
        )

        if row is None:
            return

        if self.board.check_win(
                row, column, self.current_player
        ):
            self.winner = self.current_player

        elif self.board.is_full():
            self.winner = 3

        else:
            self.current_player = (
                2 if self.current_player == 1 else 1
            )

    def reset_game(self):
        self.board = Board()
        self.current_player = 1
        self.winner = 0
        self.move_timer = 0
        self.restart_timer = 0