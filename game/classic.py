import pygame
<<<<<<< Updated upstream

from game.board import Board
from game.renderer import Renderer
from game.AI import AIPlayer


FPS = 60
MOVE_DELAY = 0.6


class classicMode:
    def __init__(
            self,
            width,
            height,
            multiplayer=False,
            difficulty="normal"
    ):
        self.width = width
        self.height = height
=======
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
>>>>>>> Stashed changes

    def reset(self):
        self.board = Board()
<<<<<<< Updated upstream
        self.renderer = Renderer(width, height)
        self.clock = pygame.time.Clock()

        self.multiplayer = multiplayer
        self.ai = None

        if not multiplayer:
            self.ai = AIPlayer(difficulty)

        self.current_player = 1
        self.winner = 0
        self.running = True
        self.ai_move_timer = 0
        self.ai_move_delay = MOVE_DELAY

    def run(self):
        while self.running:
            self.clock.tick(FPS)
            self.handle_events()

            # Wait before the AI makes its move.
            if (
                    not self.multiplayer
                    and self.current_player == 2
                    and self.winner == 0
            ):
                self.ai_move_timer += self.clock.get_time() / 1000

                if self.ai_move_timer >= self.ai_move_delay:
                    self.make_ai_move()
                    self.ai_move_timer = 0
            else:
                self.ai_move_timer = 0

            # Always draw the board, regardless of whose turn it is.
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
            return

        # Ignore input while the AI is thinking or playing.
        if (
                not self.multiplayer
                and self.current_player == 2
        ) or self.winner != 0:
            return

        if key in (pygame.K_LEFT, pygame.K_a):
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
        if (
                not self.multiplayer
                and self.current_player == 2
        ) or self.winner != 0:
=======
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
>>>>>>> Stashed changes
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
<<<<<<< Updated upstream
        if self.winner != 0:
            return

        # Only human moves come through this method.
        if not self.multiplayer and self.current_player == 2:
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
            return

        if self.board.is_full():
            self.winner = 3
            return

        self.current_player = (
            2 if self.current_player == 1 else 1
        )

    def make_ai_move(self):
        column = self.ai.choose_move(self.board)

        if column is None:
            self.winner = 3
            return

        row = self.board.drop_piece(column, 2)

        if row is None:
            return

        if self.board.check_win(row, column, 2):
            self.winner = 2

=======
        row = self.board.drop_piece(column, self.current_player)
        if row is None:
            return
        if self.board.check_win(row, column, self.current_player):
            self.winner = self.current_player
>>>>>>> Stashed changes
        elif self.board.is_full():
            self.winner = 3
        else:
<<<<<<< Updated upstream
            self.current_player = 1
=======
            self.current_player = 2 if self.current_player == 1 else 1

    def update(self, dt):
        if self.winner != 0:
            self.end_timer += dt
            if self.end_timer > RESET_DELAY:
                self.app.change_state("main_menu")

    def draw(self, screen):
        self.renderer.draw(self.board, self.current_player, self.winner)
>>>>>>> Stashed changes
