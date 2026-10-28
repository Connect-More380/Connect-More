import pygame
import pygame_gui
from game.board import Board
from game.renderer import Renderer


FPS = 60


class classicMode:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        # self.display = display
        # self.gameStateManager = gameStateManager

        self.board = Board()
        self.renderer = Renderer(width, height)
        self.clock = pygame.time.Clock()
        self.current_player = 1
        self.winner = 0
        self.running = True

    def run(self):
        while self.running:
            # self.display.fill(('white'))
            self.clock.tick(FPS)

            self.handle_events()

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
            self.renderer.move_cursor(-1)

        elif key in (pygame.K_RIGHT, pygame.K_d):
            self.renderer.move_cursor(1)

        elif key in (
                pygame.K_SPACE,
                pygame.K_RETURN,
                pygame.K_DOWN
        ):
            self.make_move(self.renderer.cursor_column)

    def handle_mouse_click(self, mouse_x):
        if self.winner != 0:
            return

        column = self.renderer.column_at_x(mouse_x)

        if column is not None:
            self.renderer.cursor_column = column
            self.make_move(column)

    def make_move(self, column):
        if self.winner != 0:
            return

        row = self.board.drop_piece(
            column,
            self.current_player
        )

        if row is None:
            return

        if self.board.check_win(
                row,
                column,
                self.current_player
        ):
            self.winner = self.current_player

        elif self.board.is_full():
            self.winner = 3

        else:
            self.current_player = (
                2 if self.current_player == 1 else 1
            )