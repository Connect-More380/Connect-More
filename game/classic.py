import pygame
from game.board import Board, COLUMNS
from game.renderer import Renderer
from game.states import State
from game.input import to_action

RESET_DELAY = 6  # seconds to show the result before returning to the menu


class ClassicState(State):
    def __init__(self, app):
        super().__init__(app)
        self.renderer = Renderer(*app.screen.get_size())
        self.reset()

    def reset(self):
        self.board = Board()
        self.current_player = 1
        self.winner = 0
        self.end_timer = 0
        self.renderer.cursor_column = COLUMNS // 2

    def enter(self, mode="local", powerups=False, slider=10,
            difficulty="medium", **kw):
        self.mode = mode
        self.powerups = powerups
        self.slider = slider
        self.difficulty = difficulty
        self.reset()

    def handle_event(self, event):
        if self.winner != 0:
            return
        action = to_action(event)
        if action == "back":
            self.app.change_state("main_menu")
        elif action == "left":
            self.renderer.move_cursor(-1)
        elif action == "right":
            self.renderer.move_cursor(1)
        elif action in ("select", "down"):
            self.make_move(self.renderer.cursor_column)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            col = self.renderer.column_at_x(event.pos[0])
            if col is not None:
                self.renderer.cursor_column = col
                self.make_move(col)

    def make_move(self, column):
        row = self.board.drop_piece(column, self.current_player)
        if row is None:
            return
        if self.board.check_win(row, column, self.current_player):
            self.winner = self.current_player
        elif self.board.is_full():
            self.winner = 3
        else:
            self.current_player = 2 if self.current_player == 1 else 1

    def update(self, dt):
        if self.winner != 0:
            self.end_timer += dt
            if self.end_timer > RESET_DELAY:
                self.app.change_state("main_menu")

    def draw(self, screen):
        self.renderer.draw(self.board, self.current_player, self.winner)