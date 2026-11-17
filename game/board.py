
ROWS = 6
COLUMNS = 7
CONNECT_LENGTH = 4
  # The four pieces that make a win (for highlighting)

class Board:
    def __init__(self):
        self.grid = [
            [0 for _ in range(COLUMNS)]
            for _ in range(ROWS)
        ]
        self.last_move = None  # (row, column) of the last piece placed
        self.animationDue = False
        self.winning_cells = []

    def drop_piece(self, column, player):
        if column < 0 or column >= COLUMNS:
            return None

        # Start at the bottom and find the first empty space.
        for row in range(ROWS - 1, -1, -1):
            if self.grid[row][column] == 0:
                self.animationDue = True
                self.grid[row][column] = player
                self.last_move = (row, column)
                return row

        # The column is full.
        return None

    def animation_due(self):
        self.animationDue = False
        return None

    def check_win(self, row, column, player):
        directions = [
            (0, 1),   # Horizontal
            (1, 0),   # Vertical
            (1, 1),   # Diagonal down-right
            (1, -1)   # Diagonal down-left
        ]

        for row_step, col_step in directions:
            cells = [(row, column)]

            # Count matching pieces in both directions.
            for direction in (1, -1):
                r = row + row_step * direction
                c = column + col_step * direction

                while (
                        0 <= r < ROWS
                        and 0 <= c < COLUMNS
                        and self.grid[r][c] == player
                ):
                    cells.append((r, c))
                    r += row_step * direction
                    c += col_step * direction

            if len(cells) >= CONNECT_LENGTH:
                self.winning_cells = cells  # Store the winning cells for highlighting
                return True
        self.winning_cells = []  # Clear winning cells if no win
        return False

    def is_full(self):
        return all(
            self.grid[0][column] != 0
            for column in range(COLUMNS)
        )

    # ==========================================
    # HELPERS USED BY POWER-UP MODE
    # ==========================================
    # These do not change how drop_piece, check_win
    # or is_full work, so Classic Mode is unaffected.

    def get_valid_columns(self):
        """Return a list of columns that still have room."""
        return [
            column for column in range(COLUMNS)
            if self.grid[0][column] == 0
        ]

    def set_piece(self, row, column, player):
        """Put a value (0, 1 or 2) directly into one cell.

        Unlike drop_piece, this ignores gravity. Power-ups
        use it to remove or recolor a specific piece.
        """
        self.grid[row][column] = player

    def apply_gravity(self):
        """Make every piece fall so no column has a gap.

        Used after a power-up removes pieces from the
        middle of a column.
        """
        for column in range(COLUMNS):
            # Collect the pieces in this column from the
            # bottom row upward, skipping empty cells.
            pieces = [
                self.grid[row][column]
                for row in range(ROWS - 1, -1, -1)
                if self.grid[row][column] != 0
            ]

            # Empty the column, then stack the pieces
            # back up starting from the bottom.
            for row in range(ROWS):
                self.grid[row][column] = 0

            for index, player in enumerate(pieces):
                self.grid[ROWS - 1 - index][column] = player

    def has_four(self, player):
        """Return True if player has four in a row anywhere.

        check_win only looks around the last piece placed.
        Power-ups can change many cells at once, so after
        a power-up we need to check the whole board.
        """
        for row in range(ROWS):
            for column in range(COLUMNS):
                if (
                        self.grid[row][column] == player
                        and self.check_win(row, column, player)
                ):
                    return True

        return False
