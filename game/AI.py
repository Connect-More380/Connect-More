import math
import random

from game.board import ROWS, COLUMNS, CONNECT_LENGTH
# Adapted from Oskar Jonszon's Connect 4 implementation:
# https://github.com/oskarjonszon/Connect_4/blob/main/Main.py
# Licensed under the MIT License.

AI_PIECE = 2
HUMAN_PIECE = 1
EMPTY = 0

DIFFICULTIES = {
    "easy": 2,
    "normal": 4,
    "impossible": 6,
}


class AIPlayer:
    def __init__(self, difficulty="normal"):
        self.difficulty = difficulty.lower()

    def choose_move(self, board):
        """Return the best column for the AI to play."""
        grid = board.grid
        valid_moves = self.available_moves(grid)

        if not valid_moves:
            return None

        # Always take a winning move immediately.
        for column in valid_moves:
            test_grid = self.copy_grid(grid)
            row = self.drop_piece(test_grid, column, AI_PIECE)

            if self.winning_move(test_grid, row, column, AI_PIECE):
                return column

        depth = DIFFICULTIES.get(self.difficulty, 4)

        best_score = -math.inf
        best_moves = []

        for column in self.order_moves(valid_moves):
            test_grid = self.copy_grid(grid)
            row = self.drop_piece(test_grid, column, AI_PIECE)

            if self.winning_move(test_grid, row, column, AI_PIECE):
                score = 10**9
            else:
                score = self.minimax(
                    test_grid,
                    depth - 1,
                    -math.inf,
                    math.inf,
                    False,
                    row,
                    column,
                    AI_PIECE
                )

            if score > best_score:
                best_score = score
                best_moves = [column]
            elif score == best_score:
                best_moves.append(column)

        return random.choice(best_moves)

    def minimax(
            self, grid, depth, alpha, beta, maximizing,
            last_row, last_column, last_player
    ):
        # Only the most recent move needs to be checked for a win.
        if self.winning_move(
                grid, last_row, last_column, last_player
        ):
            if last_player == AI_PIECE:
                return 10**9 + depth
            return -(10**9 + depth)

        valid_moves = self.available_moves(grid)

        if not valid_moves:
            return 0

        if depth == 0:
            return self.evaluate(grid)

        valid_moves = self.order_moves(valid_moves)

        if maximizing:
            value = -math.inf

            for column in valid_moves:
                next_grid = self.copy_grid(grid)
                row = self.drop_piece(next_grid, column, AI_PIECE)

                score = self.minimax(
                    next_grid, depth - 1, alpha, beta, False,
                    row, column, AI_PIECE
                )

                value = max(value, score)
                alpha = max(alpha, value)

                if alpha >= beta:
                    break

            return value

        else:
            value = math.inf

            for column in valid_moves:
                next_grid = self.copy_grid(grid)
                row = self.drop_piece(next_grid, column, HUMAN_PIECE)

                score = self.minimax(
                    next_grid, depth - 1, alpha, beta, True,
                    row, column, HUMAN_PIECE
                )

                value = min(value, score)
                beta = min(beta, value)

                if alpha >= beta:
                    break

            return value

    @staticmethod
    def copy_grid(grid):
        return [row[:] for row in grid]

    @staticmethod
    def available_moves(grid):
        return [
            column for column in range(COLUMNS)
            if grid[0][column] == EMPTY
        ]

    @staticmethod
    def drop_piece(grid, column, player):
        for row in range(ROWS - 1, -1, -1):
            if grid[row][column] == EMPTY:
                grid[row][column] = player
                return row

        return None

    @staticmethod
    def order_moves(moves):
        # Search central columns first to improve alpha-beta pruning.
        center = COLUMNS // 2
        return sorted(moves, key=lambda col: abs(col - center))

    @staticmethod
    def winning_move(grid, row, column, player):
        directions = [
            (0, 1),
            (1, 0),
            (1, 1),
            (1, -1),
        ]

        for row_step, col_step in directions:
            count = 1

            for direction in (1, -1):
                r = row + row_step * direction
                c = column + col_step * direction

                while (
                        0 <= r < ROWS
                        and 0 <= c < COLUMNS
                        and grid[r][c] == player
                ):
                    count += 1
                    r += row_step * direction
                    c += col_step * direction

            if count >= CONNECT_LENGTH:
                return True

        return False

    @staticmethod
    def evaluate_window(window):
        score = 0

        if window.count(AI_PIECE) == 4:
            score += 100

        elif (
                window.count(AI_PIECE) == 3
                and window.count(EMPTY) == 1
        ):
            score += 5

        elif (
                window.count(AI_PIECE) == 2
                and window.count(EMPTY) == 2
        ):
            score += 2

        if (
                window.count(HUMAN_PIECE) == 3
                and window.count(EMPTY) == 1
        ):
            score -= 8

        return score

    def evaluate(self, grid):
        score = 0

        # Favor the center column.
        center = [
            grid[row][COLUMNS // 2]
            for row in range(ROWS)
        ]
        score += center.count(AI_PIECE) * 3

        # Horizontal windows.
        for row in range(ROWS):
            for col in range(COLUMNS - CONNECT_LENGTH + 1):
                window = grid[row][col:col + CONNECT_LENGTH]
                score += self.evaluate_window(window)

        # Vertical windows.
        for row in range(ROWS - CONNECT_LENGTH + 1):
            for col in range(COLUMNS):
                window = [
                    grid[row + i][col]
                    for i in range(CONNECT_LENGTH)
                ]
                score += self.evaluate_window(window)

        # Diagonal down-right windows.
        for row in range(ROWS - CONNECT_LENGTH + 1):
            for col in range(COLUMNS - CONNECT_LENGTH + 1):
                window = [
                    grid[row + i][col + i]
                    for i in range(CONNECT_LENGTH)
                ]
                score += self.evaluate_window(window)

        # Diagonal up-right windows.
        for row in range(ROWS - CONNECT_LENGTH + 1):
            for col in range(COLUMNS - CONNECT_LENGTH + 1):
                window = [
                    grid[row + CONNECT_LENGTH - 1 - i][col + i]
                    for i in range(CONNECT_LENGTH)
                ]
                score += self.evaluate_window(window)

        return score
