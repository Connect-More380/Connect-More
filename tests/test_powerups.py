"""
Tests for the power-up rules (game/powerups.py) and the
Board helpers they use.

Run from the project folder:
    python -m pytest tests -v
"""

import random
from collections import Counter

from game.board import Board, ROWS, COLUMNS
from game.powerups import (
    PowerUpManager,
    RemovePiece,
    PieceSteal,
    Block,
    PieceSwap,
    RowClear,
    WildPiece,
    Bomb,
    BoardFlip,
    POWERUP_TYPES,
    MAX_INVENTORY,
    check_result,
)


def make_board(*rows):
    """Build a board from 6 strings, top row first.
    '.' = empty, '1' = player 1, '2' = player 2."""
    board = Board()
    for r, text in enumerate(rows):
        for c, char in enumerate(text):
            board.grid[r][c] = 0 if char == "." else int(char)
    return board


def manager_with(*powerup_classes, seed=0):
    """A manager whose hidden power-ups are only these types."""
    return PowerUpManager(count=10, rng=random.Random(seed),
                          powerup_types=list(powerup_classes))


# ---------- Board helpers ----------

def test_apply_gravity_closes_gaps():
    board = make_board(
        ".......",
        ".......",
        "1......",
        ".......",
        "2......",
        ".......",
    )
    board.apply_gravity()
    assert board.grid[5][0] == 2
    assert board.grid[4][0] == 1
    assert board.grid[3][0] == 0


def test_has_four_finds_line_anywhere():
    board = make_board(
        ".......",
        ".......",
        ".......",
        ".......",
        ".......",
        "..1111.",
    )
    assert board.has_four(1)
    assert not board.has_four(2)


# ---------- Placing hidden power-ups ----------

def test_count_is_kept_between_5_and_30():
    assert PowerUpManager(count=1).count == 5
    assert PowerUpManager(count=99).count == 30
    assert PowerUpManager(count=12).count == 12


def test_place_hidden_uses_unique_cells_on_board():
    manager = PowerUpManager(count=30, rng=random.Random(1))
    manager.place_hidden()
    assert len(manager.hidden) == 30
    for row, column in manager.hidden:
        assert 0 <= row < ROWS and 0 <= column < COLUMNS


def test_each_cell_has_a_fixed_powerup_from_the_start():
    manager = PowerUpManager(count=5, rng=random.Random(2))
    manager.place_hidden()
    first_look = dict(manager.hidden)
    assert all(p is first_look[cell] for cell, p in manager.hidden.items())


def test_hidden_powerup_rarity_is_consistent_across_slider_counts():
    rng = random.Random(380)
    total_picks = 0
    for count, boards in ((10, 200), (20, 100), (30, 200)):
        manager = PowerUpManager(count=count, rng=rng)
        frequencies = Counter()
        for _ in range(boards):
            manager.place_hidden()
            frequencies.update(type(powerup) for powerup in manager.hidden.values())

        total_picks += sum(frequencies.values())
        assert set(frequencies) == set(POWERUP_TYPES)
        for common in (Block, Bomb):
            for rare in (PieceSwap, PieceSteal, RemovePiece):
                assert frequencies[common] > 4 * frequencies[rare]
    assert total_picks == 10_000


# ---------- Collecting ----------

def test_landing_on_hidden_cell_collects_it():
    manager = manager_with(Block)
    manager.hidden = {(5, 3): Block()}
    found = manager.collect(5, 3, player=1)
    assert isinstance(found, Block)
    assert manager.inventory[1] == [found]
    assert (5, 3) not in manager.hidden


def test_landing_on_normal_cell_collects_nothing():
    manager = manager_with(Block)
    manager.hidden = {(5, 3): Block()}
    assert manager.collect(5, 4, player=1) is None
    assert manager.inventory[1] == []


def test_full_inventory_leaves_powerup_hidden():
    manager = manager_with(Block)
    manager.inventory[1] = [Block() for _ in range(MAX_INVENTORY)]
    manager.hidden = {(5, 3): Block()}
    assert manager.collect(5, 3, player=1) is None
    assert (5, 3) in manager.hidden
    assert len(manager.inventory[1]) == MAX_INVENTORY


# ---------- Remove Piece ----------

def test_remove_piece_removes_and_pieces_fall():
    board = make_board(
        ".......",
        ".......",
        ".......",
        "1......",
        "2......",
        "1......",
    )
    manager = manager_with(RemovePiece)
    manager.inventory[1] = [RemovePiece()]
    assert manager.use(board, 1, 0, target=(4, 0))
    assert board.grid[5][0] == 1
    assert board.grid[4][0] == 1
    assert board.grid[3][0] == 0
    assert manager.inventory[1] == []          # removed after use


def test_remove_piece_cannot_target_own_piece():
    board = make_board(".......", ".......", ".......",
                       ".......", ".......", "12.....")
    manager = manager_with(RemovePiece)
    manager.inventory[1] = [RemovePiece()]
    assert not manager.use(board, 1, 0, target=(5, 0))
    assert board.grid[5][0] == 1
    assert len(manager.inventory[1]) == 1      # not used up


def test_remove_piece_needs_an_opponent_piece():
    board = make_board(".......", ".......", ".......",
                       ".......", ".......", "1......")
    manager = manager_with(RemovePiece)
    manager.inventory[1] = [RemovePiece()]
    assert manager.usable_slots(board, 1) == []


# ---------- Piece Steal ----------

def test_piece_steal_changes_color_in_place():
    board = make_board(".......", ".......", ".......",
                       ".......", ".......", "12.....")
    manager = manager_with(PieceSteal)
    manager.inventory[1] = [PieceSteal()]
    assert manager.use(board, 1, 0, target=(5, 1))
    assert board.grid[5][1] == 1


def test_piece_steal_can_win_the_game():
    board = make_board(".......", ".......", ".......",
                       ".......", ".......", "1121...")
    manager = manager_with(PieceSteal)
    manager.inventory[1] = [PieceSteal()]
    manager.use(board, 1, 0, target=(5, 2))
    assert check_result(board, 1) == 1


# ---------- Block ----------

def test_block_stops_opponent_for_one_turn():
    board = Board()
    manager = manager_with(Block)
    manager.inventory[1] = [Block()]
    assert manager.use(board, 1, 0, target=3)
    manager.end_turn(1)
    assert 3 not in manager.legal_columns(board, 2)
    manager.end_turn(2)
    assert 3 in manager.legal_columns(board, 2)


def test_block_does_not_affect_the_player_who_used_it():
    board = Board()
    manager = manager_with(Block)
    manager.inventory[1] = [Block()]
    manager.use(board, 1, 0, target=3)
    assert 3 in manager.legal_columns(board, 1)


def test_cannot_block_the_last_open_column():
    board = make_board(
        "111.222",
        "222.111",
        "111.222",
        "222.111",
        "111.222",
        "222.111",
    )
    manager = manager_with(Block)
    manager.inventory[1] = [Block()]
    assert manager.usable_slots(board, 1) == []


# ---------- Turn rules ----------

def test_only_one_powerup_per_turn():
    board = make_board(".......", ".......", ".......",
                       ".......", ".......", "22.....")
    manager = manager_with(PieceSteal)
    manager.inventory[1] = [PieceSteal(), PieceSteal()]
    assert manager.use(board, 1, 0, target=(5, 0))
    assert not manager.use(board, 1, 0, target=(5, 1))
    manager.start_turn(1)
    assert manager.use(board, 1, 0, target=(5, 1))


def test_bad_slot_is_rejected():
    manager = manager_with(Block)
    assert not manager.use(Board(), 1, 3, target=0)


# ---------- Result after a power-up ----------

def test_player_wins_if_their_pieces_fall_into_four():
    # Player 2 removes player 1's piece; the 2s above fall
    # and make four in a column.
    board = make_board(
        ".......",
        "2......",
        "2......",
        "2......",
        "1......",
        "2......",
    )
    manager = manager_with(RemovePiece)
    manager.inventory[2] = [RemovePiece()]
    manager.use(board, 2, 0, target=(4, 0))
    assert check_result(board, 2) == 2


def test_opponent_wins_if_power_up_gives_them_four():
    # Player 1 removes player 2's piece at the bottom of
    # column 3. Player 2's piece above falls into row 4,
    # completing 2-2-2-2 for player 2.
    board = make_board(
        ".......",
        ".......",
        ".......",
        "...2...",
        "2221...",
        "1212...",
    )
    assert not board.has_four(1) and not board.has_four(2)
    manager = manager_with(RemovePiece)
    manager.inventory[1] = [RemovePiece()]
    assert manager.use(board, 1, 0, target=(5, 3))
    assert check_result(board, 1) == 2


def test_no_winner_returns_zero():
    assert check_result(Board(), 1) == 0


# ---------- Piece Swap ----------

def test_piece_swap_exchanges_two_pieces():
    board = make_board(".......", ".......", ".......",
                       ".......", ".......", "1.2....")
    manager = manager_with(PieceSwap)
    manager.inventory[1] = [PieceSwap()]
    assert manager.use(board, 1, 0, target=((5, 0), (5, 2)))
    assert board.grid[5][0] == 2
    assert board.grid[5][2] == 1


def test_piece_swap_needs_one_of_each_color():
    board = make_board(".......", ".......", ".......",
                       ".......", ".......", "11.....")
    manager = manager_with(PieceSwap)
    manager.inventory[1] = [PieceSwap()]
    assert manager.usable_slots(board, 1) == []


def test_piece_swap_rejects_two_own_pieces():
    board = make_board(".......", ".......", ".......",
                       ".......", ".......", "112....")
    manager = manager_with(PieceSwap)
    manager.inventory[1] = [PieceSwap()]
    assert not manager.use(board, 1, 0, target=((5, 0), (5, 1)))


# ---------- Row Clear ----------

def test_row_clear_empties_row_and_pieces_fall():
    board = make_board(
        ".......",
        ".......",
        ".......",
        "2......",
        "1......",
        "1212...",
    )
    manager = manager_with(RowClear)
    manager.inventory[1] = [RowClear()]
    assert manager.use(board, 1, 0, target=5)
    assert board.grid[5][0] == 1      # the 1 from row 4 fell
    assert board.grid[4][0] == 2      # the 2 from row 3 fell
    assert board.grid[5][1:4] == [0, 0, 0]


def test_row_clear_only_targets_rows_with_pieces():
    board = make_board(".......", ".......", ".......",
                       ".......", ".......", "1......")
    assert RowClear().valid_targets(board, 1, manager_with(RowClear)) == [5]


# ---------- Wild Piece ----------

def test_wild_piece_drops_one_piece_of_either_color():
    board = Board()
    manager = manager_with(WildPiece, seed=3)
    manager.inventory[1] = [WildPiece()]
    assert manager.use(board, 1, 0, target=3)
    assert board.grid[5][3] in (1, 2)
    assert board.grid[5][3] == manager.last_wild_color
    assert sum(cell != 0 for row in board.grid for cell in row) == 1


def test_wild_piece_gives_both_colors_over_many_games():
    colors = set()
    for seed in range(20):
        board = Board()
        manager = manager_with(WildPiece, seed=seed)
        manager.inventory[1] = [WildPiece()]
        manager.use(board, 1, 0, target=0)
        colors.add(board.grid[5][0])
    assert colors == {1, 2}


def test_wild_piece_cannot_use_full_column():
    board = make_board("1......", "2......", "1......",
                       "2......", "1......", "2......")
    manager = manager_with(WildPiece)
    manager.inventory[1] = [WildPiece()]
    assert not manager.use(board, 1, 0, target=0)


# ---------- Bomb ----------

def test_bomb_clears_neighbours_but_not_center():
    board = make_board(
        ".......",
        ".......",
        ".......",
        ".212...",
        ".121...",
        ".212.1.",
    )
    manager = manager_with(Bomb)
    manager.inventory[1] = [Bomb()]
    assert manager.use(board, 1, 0, target=(4, 2))
    # Only the center piece (a 2) survives in that 3x3 area,
    # and it falls to the bottom of its column.
    assert board.grid[5][1] == 0
    assert board.grid[5][2] == 2
    assert board.grid[5][3] == 0
    assert board.grid[4][2] == 0
    assert board.grid[5][5] == 1      # outside the blast, untouched


def test_bomb_needs_a_piece_with_neighbours():
    board = make_board(".......", ".......", ".......",
                       ".......", ".......", "1.....2")
    manager = manager_with(Bomb)
    manager.inventory[1] = [Bomb()]
    assert manager.usable_slots(board, 1) == []


# ---------- Board Flip ----------

def test_board_flip_reverses_each_column_stack():
    board = make_board(
        ".......",
        ".......",
        ".......",
        "2......",
        "1......",
        "1.2....",
    )
    manager = manager_with(BoardFlip)
    manager.inventory[1] = [BoardFlip()]
    assert manager.use(board, 1, 0)
    # Column 0 was (bottom-up) 1,1,2 -> now 2,1,1
    assert [board.grid[r][0] for r in (5, 4, 3)] == [2, 1, 1]
    assert board.grid[5][2] == 2
    assert board.grid[2][0] == 0


def test_board_flip_needs_pieces():
    manager = manager_with(BoardFlip)
    manager.inventory[1] = [BoardFlip()]
    assert manager.usable_slots(Board(), 1) == []


# ---------- All power-ups ----------

def test_all_eight_srs_powerups_are_in_the_game():
    names = {cls.name for cls in POWERUP_TYPES}
    assert names == {
        "Block", "Remove Piece", "Piece Swap", "Row Clear",
        "Wild Piece", "Piece Steal", "Bomb", "Board Flip",
    }
