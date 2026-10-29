"""
Power-up framework for Connect-More Power-Up Mode.

This file only contains game RULES. It has no pygame code,
so every rule can be tested without opening a window
(see tests/test_powerups.py).

How the pieces fit together:

    PowerUp          Base class. Describes one ability:
                     its name, what the player must target,
                     and what it does to the board.

    RemovePiece,     The 8 abilities from the SRS. Each one
    PieceSteal,      is a small subclass of PowerUp.
    Block, PieceSwap,
    RowClear, WildPiece,
    Bomb, BoardFlip

    PowerUpManager   Runs power-ups during a match: hides
                     them on the board, tracks each
                     player's inventory, enforces
                     "one power-up per turn", and remembers
                     which column is blocked.

    check_result()   After a power-up changes the board,
                     decides whether someone now has four
                     in a row.

Rules (from the SRS and team decisions, 10/29):
    - 5 to 30 hidden power-ups per game (SRS req. 24).
    - Each hidden cell gets a fixed ability at game start.
    - Landing a dropped piece on a hidden cell adds that
      power-up to the player's inventory (max 5). If the
      inventory is full, the power-up stays hidden there.
    - A player may use at most one power-up per turn,
      before making their normal drop (SRS Figure 5).
    - A used power-up is removed from the inventory
      (SRS req. 28).
"""

import random

from game.board import ROWS, COLUMNS


MAX_INVENTORY = 5
MIN_POWERUPS = 5
MAX_POWERUPS = 30

# What a power-up asks the player to select.
TARGET_NONE = "none"                       # nothing, it just happens
TARGET_OPPONENT_PIECE = "opponent_piece"   # a (row, column) with an opponent piece
TARGET_COLUMN = "column"                   # a column number
TARGET_ROW = "row"                         # a row number
TARGET_ANY_PIECE = "any_piece"             # a (row, column) with any piece
TARGET_PIECE_PAIR = "piece_pair"           # ((your row, col), (opponent row, col))


def other_player(player):
    """Return the opponent's number: 1 -> 2, 2 -> 1."""
    return 2 if player == 1 else 1


def opponent_pieces(board, player):
    """Return every (row, column) holding an opponent piece."""
    opponent = other_player(player)

    return [
        (row, column)
        for row in range(ROWS)
        for column in range(COLUMNS)
        if board.grid[row][column] == opponent
    ]


def all_pieces(board):
    """Return every (row, column) that holds any piece."""
    return [
        (row, column)
        for row in range(ROWS)
        for column in range(COLUMNS)
        if board.grid[row][column] != 0
    ]


# ==========================================
# BASE CLASS
# ==========================================

class PowerUp:
    """Template that every power-up follows.

    To add a new power-up:
      1. Make a subclass of PowerUp.
      2. Set name, description and target_type.
      3. Write valid_targets() (if it needs a target).
      4. Write apply().
      5. Add the class to POWERUP_TYPES below.
    """

    name = "Power-Up"
    description = ""
    target_type = TARGET_NONE

    def valid_targets(self, board, player, manager):
        """Return the list of targets the player may pick right now."""
        return []

    def can_use(self, board, player, manager):
        """SRS req. 26: a power-up can be used only when its
        conditions are met. By default that means "there is
        at least one legal target"."""
        if self.target_type == TARGET_NONE:
            return True

        return len(self.valid_targets(board, player, manager)) > 0

    def apply(self, board, player, target, manager):
        """Change the game. Every subclass must write this."""
        raise NotImplementedError

    def __repr__(self):
        return self.name


# ==========================================
# POWER-UPS
# ==========================================

class RemovePiece(PowerUp):
    name = "Remove Piece"
    description = "Remove one opponent piece. Pieces above it fall."
    target_type = TARGET_OPPONENT_PIECE

    def valid_targets(self, board, player, manager):
        return opponent_pieces(board, player)

    def apply(self, board, player, target, manager):
        row, column = target
        board.set_piece(row, column, 0)
        board.apply_gravity()


class PieceSteal(PowerUp):
    name = "Piece Steal"
    description = "Turn one opponent piece into your color."
    target_type = TARGET_OPPONENT_PIECE

    def valid_targets(self, board, player, manager):
        return opponent_pieces(board, player)

    def apply(self, board, player, target, manager):
        row, column = target
        board.set_piece(row, column, player)


class Block(PowerUp):
    name = "Block"
    description = "Your opponent can't use one column next turn."
    target_type = TARGET_COLUMN

    def valid_targets(self, board, player, manager):
        open_columns = board.get_valid_columns()

        # Blocking the last open column would leave the
        # opponent with no legal move, so don't allow it.
        if len(open_columns) <= 1:
            return []

        return open_columns

    def apply(self, board, player, target, manager):
        manager.block_column(other_player(player), target)


class PieceSwap(PowerUp):
    name = "Piece Swap"
    description = "Swap one of your pieces with an opponent piece."
    target_type = TARGET_PIECE_PAIR

    def valid_targets(self, board, player, manager):
        # Every pairing of (your piece, opponent piece).
        own = opponent_pieces(board, other_player(player))
        theirs = opponent_pieces(board, player)
        return [(mine, other) for mine in own for other in theirs]

    def apply(self, board, player, target, manager):
        (row1, col1), (row2, col2) = target
        # Pieces only differ by color, so swapping their
        # positions is the same as swapping the two colors.
        board.set_piece(row1, col1, other_player(player))
        board.set_piece(row2, col2, player)


class RowClear(PowerUp):
    name = "Row Clear"
    description = "Remove every piece in one row. Pieces above fall."
    target_type = TARGET_ROW

    def valid_targets(self, board, player, manager):
        return [
            row for row in range(ROWS)
            if any(board.grid[row][column] != 0 for column in range(COLUMNS))
        ]

    def apply(self, board, player, target, manager):
        for column in range(COLUMNS):
            board.set_piece(target, column, 0)
        board.apply_gravity()


class WildPiece(PowerUp):
    name = "Wild Piece"
    description = "Drop an extra piece that is randomly your color or theirs."
    target_type = TARGET_COLUMN

    def valid_targets(self, board, player, manager):
        return manager.legal_columns(board, player)

    def apply(self, board, player, target, manager):
        color = manager.rng.choice([player, other_player(player)])
        board.drop_piece(target, color)
        # Remember the color so the screen can announce it.
        manager.last_wild_color = color


class Bomb(PowerUp):
    name = "Bomb"
    description = "Pick a piece: the 8 spaces around it are cleared."
    target_type = TARGET_ANY_PIECE

    def valid_targets(self, board, player, manager):
        # Only pieces with at least one neighbour, otherwise
        # the bomb would do nothing.
        return [
            (row, column) for row, column in all_pieces(board)
            if bomb_area(board, row, column)
        ]

    def apply(self, board, player, target, manager):
        row, column = target
        for r, c in bomb_area(board, row, column):
            board.set_piece(r, c, 0)
        board.apply_gravity()


def bomb_area(board, row, column):
    """The occupied cells in the 8 spaces around (row, column)."""
    cells = []
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            r, c = row + dr, column + dc
            if (dr, dc) != (0, 0) and 0 <= r < ROWS and 0 <= c < COLUMNS:
                if board.grid[r][c] != 0:
                    cells.append((r, c))
    return cells


class BoardFlip(PowerUp):
    name = "Board Flip"
    description = "Flip the board upside down. Everything falls back down."
    target_type = TARGET_NONE

    def can_use(self, board, player, manager):
        return len(all_pieces(board)) > 0

    def apply(self, board, player, target, manager):
        # Turn the grid upside down (top row becomes bottom row),
        # then let gravity pull every piece back to the bottom.
        board.grid.reverse()
        board.apply_gravity()


# Every power-up that can appear on the board.
# To add a new one, write the class and add it here.
POWERUP_TYPES = [
    RemovePiece,
    PieceSteal,
    Block,
    PieceSwap,
    RowClear,
    WildPiece,
    Bomb,
    BoardFlip,
]


# ==========================================
# MANAGER
# ==========================================

class PowerUpManager:
    """Keeps track of all power-up state for one match."""

    def __init__(self, count=10, rng=None, powerup_types=None):
        # rng lets tests pass random.Random(seed) so results repeat.
        self.rng = rng or random.Random()
        self.powerup_types = powerup_types or POWERUP_TYPES

        # Keep the count inside the SRS range of 5 to 30.
        self.count = max(MIN_POWERUPS, min(MAX_POWERUPS, count))

        self.hidden = {}                 # (row, column) -> PowerUp
        self.inventory = {1: [], 2: []}  # player -> list of PowerUp
        self.blocked = {1: None, 2: None}  # player -> column they can't use
        self.used_this_turn = False
        self.last_wild_color = None      # set by WildPiece for the screen

    # ---------- setup ----------

    def place_hidden(self):
        """Pick random cells and give each a fixed power-up."""
        all_cells = [
            (row, column)
            for row in range(ROWS)
            for column in range(COLUMNS)
        ]

        chosen_cells = self.rng.sample(all_cells, self.count)

        self.hidden = {
            cell: self.rng.choice(self.powerup_types)()
            for cell in chosen_cells
        }

    # ---------- collecting ----------

    def collect(self, row, column, player):
        """Call right after a piece is dropped at (row, column).

        Returns the PowerUp the player picked up, or None.
        """
        cell = (row, column)

        if cell not in self.hidden:
            return None

        # Full inventory: leave it hidden in that cell.
        if len(self.inventory[player]) >= MAX_INVENTORY:
            return None

        powerup = self.hidden.pop(cell)
        self.inventory[player].append(powerup)
        return powerup

    # ---------- turns ----------

    def start_turn(self, player):
        self.used_this_turn = False

    def end_turn(self, player):
        # A block only lasts for one turn of the blocked player.
        self.blocked[player] = None

    def block_column(self, player, column):
        self.blocked[player] = column

    def legal_columns(self, board, player):
        """Columns this player may drop into this turn."""
        open_columns = board.get_valid_columns()
        unblocked = [
            column for column in open_columns
            if column != self.blocked[player]
        ]

        # If the blocked column is the only one left,
        # let the player use it rather than get stuck.
        return unblocked or open_columns

    # ---------- using ----------

    def usable_slots(self, board, player):
        """Inventory slot numbers the player could use right now."""
        if self.used_this_turn:
            return []

        return [
            slot
            for slot, powerup in enumerate(self.inventory[player])
            if powerup.can_use(board, player, self)
        ]

    def use(self, board, player, slot, target=None):
        """Use the power-up in inventory slot `slot`.

        Returns True if it worked, False if the move was not allowed.
        """
        if self.used_this_turn:
            return False

        inventory = self.inventory[player]

        if not 0 <= slot < len(inventory):
            return False

        powerup = inventory[slot]

        if not powerup.can_use(board, player, self):
            return False

        if powerup.target_type != TARGET_NONE:
            if target not in powerup.valid_targets(board, player, self):
                return False

        powerup.apply(board, player, target, self)

        inventory.pop(slot)           # SRS req. 28
        self.used_this_turn = True
        return True


# ==========================================
# RESULT CHECK AFTER A POWER-UP
# ==========================================

def check_result(board, player):
    """Check the whole board after `player` uses a power-up.

    Returns:
        player          if the player now has four in a row
        other player    if only the opponent has four in a row
                        (for example, pieces fell into a line)
        0               if nobody has won

    If both players have four in a row, the player who used
    the power-up wins.
    """
    if board.has_four(player):
        return player

    if board.has_four(other_player(player)):
        return other_player(player)

    return 0
