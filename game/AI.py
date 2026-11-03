# Adapted from Oskar Jönsson's Connect 4 implementation:
# https://github.com/oskarjonszon/Connect_4
# Copyright (c) 2021 Oskar Jönsson
# Licensed under the MIT License.
import copy

from game.board import ROWS, COLUMNS, CONNECT_LENGTH
from game.powerups import TARGET_NONE


AI_PIECE = 2
HUMAN_PIECE = 1
EMPTY = 0

DIFFICULTIES = {
    "easy": 1,
    "normal": 2,
    "impossible": 5,
}


class AIPlayer:
    def __init__(self, difficulty="easy"):
        self.difficulty = difficulty.lower()
        self.depth = DIFFICULTIES.get(self.difficulty, 2)
    def immediate_winning_columns(self, board, player):
        winning_columns = []

        for column in board.get_valid_columns():
            test_board = copy.deepcopy(board)

            row = test_board.drop_piece(column, player)

            if row is not None and test_board.check_win(row, column, player):
                winning_columns.append(column)

        return winning_columns
    def choose_move(self, board, legal_columns=None):
        """Choose the best column for a normal piece drop."""
        if legal_columns is None:
            legal_columns = board.get_valid_columns()

        if not legal_columns:
            return None

        best_score = float("-inf")
        best_column = legal_columns[0]

        for column in self.order_moves(legal_columns):
            test_board = copy.deepcopy(board)
            row = test_board.drop_piece(column, AI_PIECE)

            if row is None:
                continue

            if test_board.check_win(row, column, AI_PIECE):
                return column

            score = self.minimax(
                test_board,
                self.depth - 1,
                float("-inf"),
                float("inf"),
                False
            )

            if score > best_score:
                best_score = score
                best_column = column

        return best_column

    def choose_powerup(self, board, manager, player=AI_PIECE):
        """
        Return (inventory_slot, target) for the best power-up.

        Return None when using a power-up is not better than
        making a normal move.
        """
        if manager.used_this_turn:
            return None

        legal_columns = manager.legal_columns(board, player)

        if not legal_columns:
            return None

        normal_score = self.best_followup_score(
            board, manager, player
        )

        best_score = normal_score
        best_choice = None

        inventory = manager.inventory[player]

        for slot, powerup in enumerate(inventory):
            if not powerup.can_use(board, player, manager):
                continue

            targets = (
                [None]
                if powerup.target_type == TARGET_NONE
                else powerup.valid_targets(board, player, manager)
            )

            for target in targets:
                test_board = copy.deepcopy(board)
                test_manager = copy.deepcopy(manager)

                # Simulate the power-up without changing the real game.
                if not test_manager.use(
                        test_board, player, slot, target
                ):
                    continue

                # A power-up that immediately wins is always worth using.
                if test_board.has_four(player):
                    return slot, target

                # Do not use a power-up that immediately gives the
                # opponent a winning position.
                if test_board.has_four(1 if player == 2 else 2):
                    continue

                if test_board.is_full():
                    continue

                score = self.best_followup_score(
                    test_board, test_manager, player
                )

                # Give Block a bonus if it blocks an opponent's winning column.
                if powerup.name == "Block":
                    opponent = 1 if player == 2 else 2

                    if target in self.immediate_winning_columns(board, opponent):
                        score += 1000

                # Prefer power-ups that create a real improvement.
                if score > best_score + 25:
                    best_score = score
                    best_choice = (slot, target)

        return best_choice

    def best_followup_score(self, board, manager, player):
        """Score the best normal move available after a power-up."""
        legal = manager.legal_columns(board, player)

        if not legal:
            return float("-inf")

        best_score = float("-inf")

        for column in legal:
            test_board = copy.deepcopy(board)
            row = test_board.drop_piece(column, player)

            if row is None:
                continue

            if test_board.check_win(row, column, player):
                return 100000

            score = self.evaluate(test_board)

            # Prefer moves that create multiple threats.
            score += self.count_threats(test_board, player) * 20

            opponent = 1 if player == 2 else 2
            score -= self.count_threats(test_board, opponent) * 25

            if score > best_score:
                best_score = score

        return best_score

    def minimax(self, board, depth, alpha, beta, maximizing):
        valid_columns = board.get_valid_columns()

        if depth == 0 or not valid_columns or board.is_full():
            return self.evaluate(board)

        if maximizing:
            value = float("-inf")

            for column in self.order_moves(valid_columns):
                test_board = copy.deepcopy(board)
                row = test_board.drop_piece(column, AI_PIECE)

                if row is None:
                    continue

                if test_board.check_win(row, column, AI_PIECE):
                    return 100000 + depth

                value = max(
                    value,
                    self.minimax(
                        test_board, depth - 1,
                        alpha, beta, False
                    )
                )

                alpha = max(alpha, value)

                if alpha >= beta:
                    break

            return value

        value = float("inf")

        for column in self.order_moves(valid_columns):
            test_board = copy.deepcopy(board)
            row = test_board.drop_piece(column, HUMAN_PIECE)

            if row is None:
                continue

            if test_board.check_win(row, column, HUMAN_PIECE):
                return -100000 - depth

            value = min(
                value,
                self.minimax(
                    test_board, depth - 1,
                    alpha, beta, True
                )
            )

            beta = min(beta, value)

            if alpha >= beta:
                break

        return value

    def evaluate(self, board):
        """Evaluate the board from the AI's perspective."""
        grid = board.grid
        score = 0

        # Center control is useful in Connect Four.
        center_column = COLUMNS // 2

        for row in range(ROWS):
            if grid[row][center_column] == AI_PIECE:
                score += 6
            elif grid[row][center_column] == HUMAN_PIECE:
                score -= 6

        # Horizontal windows.
        for row in range(ROWS):
            for column in range(COLUMNS - 3):
                window = [
                    grid[row][column + i] for i in range(4)
                ]
                score += self.evaluate_window(window)

        # Vertical windows.
        for column in range(COLUMNS):
            for row in range(ROWS - 3):
                window = [
                    grid[row + i][column] for i in range(4)
                ]
                score += self.evaluate_window(window)

        # Diagonal windows.
        for row in range(ROWS - 3):
            for column in range(COLUMNS - 3):
                window = [
                    grid[row + i][column + i] for i in range(4)
                ]
                score += self.evaluate_window(window)

        for row in range(3, ROWS):
            for column in range(COLUMNS - 3):
                window = [
                    grid[row - i][column + i] for i in range(4)
                ]
                score += self.evaluate_window(window)

        return score

    def evaluate_window(self, window):
        ai_count = window.count(AI_PIECE)
        human_count = window.count(HUMAN_PIECE)
        empty_count = window.count(EMPTY)

        if ai_count == 4:
            return 100000
        if human_count == 4:
            return -100000

        if ai_count == 3 and empty_count == 1:
            return 100
        if ai_count == 2 and empty_count == 2:
            return 10

        if human_count == 3 and empty_count == 1:
            return -120
        if human_count == 2 and empty_count == 2:
            return -10

        return 0

    def count_threats(self, board, player):
        """Count windows containing three of a player's pieces and one empty."""
        grid = board.grid
        count = 0

        directions = (
            (0, 1),
            (1, 0),
            (1, 1),
            (-1, 1),
        )

        for row in range(ROWS):
            for column in range(COLUMNS):
                for dr, dc in directions:
                    cells = []

                    for i in range(CONNECT_LENGTH):
                        r = row + dr * i
                        c = column + dc * i

                        if not (0 <= r < ROWS and 0 <= c < COLUMNS):
                            break

                        cells.append(grid[r][c])

                    if len(cells) == CONNECT_LENGTH:
                        if (
                                cells.count(player) == 3
                                and cells.count(EMPTY) == 1
                        ):
                            count += 1

        return count

    @staticmethod
    def order_moves(columns):
        """Try center columns first."""
        center = COLUMNS // 2
        return sorted(columns, key=lambda column: abs(column - center))
