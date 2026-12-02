# Adapted from Oskar Jönsson's Connect 4 implementation:
# https://github.com/oskarjonszon/Connect_4
# Copyright (c) 2021 Oskar Jönsson
# Licensed under the MIT License.
import copy
import random

from game.board import ROWS, COLUMNS, CONNECT_LENGTH
from game.powerups import TARGET_NONE


AI_PIECE = 2
HUMAN_PIECE = 1
EMPTY = 0

DIFFICULTIES = {
    "easy": 1,
    "normal": 2,
    "impossible": 4,
}


class AIPlayer:
    def __init__(self, difficulty="easy"):
        self.difficulty = difficulty.lower()
        self.depth = DIFFICULTIES.get(self.difficulty, 2)

    @staticmethod
    def opponent(player):
        return HUMAN_PIECE if player == AI_PIECE else AI_PIECE

    def immediate_winning_columns(self, board, player):
        winning_columns = []

        for column in board.get_valid_columns():
            test_board = copy.deepcopy(board)
            row = test_board.drop_piece(column, player)

            if row is not None and test_board.check_win(row, column, player):
                winning_columns.append(column)

        return winning_columns

    def choose_move(self, board, legal_columns=None, player=AI_PIECE):
        """Choose a strong normal drop, with randomness between close moves."""
        if legal_columns is None:
            legal_columns = board.get_valid_columns()

        if not legal_columns:
            return None

        opponent = self.opponent(player)
        scored_moves = []

        for column in self.order_moves(legal_columns):
            test_board = copy.deepcopy(board)
            row = test_board.drop_piece(column, player)

            if row is None:
                continue

            if test_board.check_win(row, column, player):
                return column

            score = self.minimax(
                test_board,
                self.depth - 1,
                float("-inf"),
                float("inf"),
                False,
                player,
            )

            # Never allow an immediate opponent win if another move avoids it.
            if self.immediate_winning_columns(test_board, opponent):
                score -= 500

            scored_moves.append((score, column))

        if not scored_moves:
            return None

        best_score = max(score for score, _ in scored_moves)
        close_moves = [
            column for score, column in scored_moves
            if score >= best_score - 8
        ]
        return random.choice(close_moves)

    def choose_powerup(self, board, manager, player=AI_PIECE):
        """Return (inventory_slot, target) when a power-up improves the position."""
        if manager.used_this_turn:
            return None

        legal_columns = manager.legal_columns(board, player)
        if not legal_columns:
            return None

        normal_score = self.best_followup_score(board, manager, player)
        best_score = normal_score
        best_choices = []
        opponent = self.opponent(player)
        opponent_wins = self.immediate_winning_columns(board, opponent)

        for slot, powerup in enumerate(manager.inventory[player]):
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

                if not test_manager.use(test_board, player, slot, target):
                    continue

                if test_board.has_four(player):
                    return slot, target

                if test_board.has_four(opponent) or test_board.is_full():
                    continue

                score = self.best_followup_score(
                    test_board, test_manager, player
                )

                # Blocking an immediate winning column is especially valuable.
                if powerup.name == "Block" and target in opponent_wins:
                    score += 1000

                if score > best_score + 20:
                    best_score = score
                    best_choices = [(slot, target)]
                elif score >= best_score - 8 and score > normal_score + 20:
                    best_choices.append((slot, target))

        return random.choice(best_choices) if best_choices else None

    def best_followup_score(self, board, manager, player):
        """Evaluate the best piece drop available after a power-up."""
        legal = manager.legal_columns(board, player)
        if not legal:
            return float("-inf")

        opponent = self.opponent(player)
        best_score = float("-inf")

        for column in legal:
            test_board = copy.deepcopy(board)
            row = test_board.drop_piece(column, player)
            if row is None:
                continue

            if test_board.check_win(row, column, player):
                return 100000

            score = self.evaluate(test_board, player)
            score += self.count_threats(test_board, player) * 25
            score -= self.count_threats(test_board, opponent) * 35

            # Penalize moves that leave the opponent an immediate winning drop.
            opponent_wins = self.immediate_winning_columns(test_board, opponent)
            if opponent_wins:
                score -= 500 + 100 * len(opponent_wins)

            best_score = max(best_score, score)

        return best_score

    def minimax(self, board, depth, alpha, beta, maximizing, player=AI_PIECE):
        opponent = self.opponent(player)
        valid_columns = board.get_valid_columns()

        if depth == 0 or not valid_columns or board.is_full():
            return self.evaluate(board, player)

        if maximizing:
            value = float("-inf")
            for column in self.order_moves(valid_columns):
                test_board = copy.deepcopy(board)
                row = test_board.drop_piece(column, player)
                if row is None:
                    continue

                if test_board.check_win(row, column, player):
                    return 100000 + depth

                value = max(
                    value,
                    self.minimax(test_board, depth - 1, alpha, beta, False, player)
                )
                alpha = max(alpha, value)
                if alpha >= beta:
                    break
            return value

        value = float("inf")
        for column in self.order_moves(valid_columns):
            test_board = copy.deepcopy(board)
            row = test_board.drop_piece(column, opponent)
            if row is None:
                continue

            if test_board.check_win(row, column, opponent):
                return -100000 - depth

            value = min(
                value,
                self.minimax(test_board, depth - 1, alpha, beta, True, player)
            )
            beta = min(beta, value)
            if alpha >= beta:
                break
        return value

    def evaluate(self, board, player=AI_PIECE):
        """Evaluate the board from the requested player's perspective."""
        opponent = self.opponent(player)
        grid = board.grid
        score = 0

        center_column = COLUMNS // 2
        for row in range(ROWS):
            if grid[row][center_column] == player:
                score += 6
            elif grid[row][center_column] == opponent:
                score -= 6

        for row in range(ROWS):
            for column in range(COLUMNS - 3):
                window = [grid[row][column + i] for i in range(4)]
                score += self.evaluate_window(window, player)

        for column in range(COLUMNS):
            for row in range(ROWS - 3):
                window = [grid[row + i][column] for i in range(4)]
                score += self.evaluate_window(window, player)

        for row in range(ROWS - 3):
            for column in range(COLUMNS - 3):
                window = [grid[row + i][column + i] for i in range(4)]
                score += self.evaluate_window(window, player)

        for row in range(3, ROWS):
            for column in range(COLUMNS - 3):
                window = [grid[row - i][column + i] for i in range(4)]
                score += self.evaluate_window(window, player)

        return score

    def evaluate_window(self, window, player=AI_PIECE):
        opponent = self.opponent(player)
        player_count = window.count(player)
        opponent_count = window.count(opponent)
        empty_count = window.count(EMPTY)

        if player_count == 4:
            return 100000
        if opponent_count == 4:
            return -100000
        if player_count == 3 and empty_count == 1:
            return 100
        if player_count == 2 and empty_count == 2:
            return 10
        if opponent_count == 3 and empty_count == 1:
            return -120
        if opponent_count == 2 and empty_count == 2:
            return -10
        return 0

    def count_threats(self, board, player):
        """Count connect-four windows with three pieces and one empty cell."""
        grid = board.grid
        count = 0
        directions = ((0, 1), (1, 0), (1, 1), (-1, 1))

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
                        if cells.count(player) == 3 and cells.count(EMPTY) == 1:
                            count += 1
        return count

    @staticmethod
    def order_moves(columns):
        """Try central columns first, randomizing columns with equal priority."""
        center = COLUMNS // 2
        shuffled = list(columns)
        random.shuffle(shuffled)
        return sorted(shuffled, key=lambda column: abs(column - center))
