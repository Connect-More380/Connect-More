# Connect-More Board

ROWS = 6
COLUMNS = 7


class Board:

    def __init__(self):
        # Create the board when a Board object is initialized
        self.reset()

    def reset(self):
        # Create a new 6x7 board filled with zeros
        self.grid = [
            [0 for column in range(COLUMNS)]
            for row in range(ROWS)
        ]

    def is_valid_move(self, column):
        # Check whether the column exists
        if column < 0 or column >= COLUMNS:
            return False

        # Check whether the top position is empty
        return self.grid[0][column] == 0

    def drop_piece(self, column, player):
        # Make sure the player is valid
        if player not in (1, 2):
            raise ValueError("Player must be 1 or 2")

        # Check whether the column is available
        if not self.is_valid_move(column):
            return None

        # Start at the bottom row and move upward
        for row in range(ROWS - 1, -1, -1):

            if self.grid[row][column] == 0:

                # Place the player's piece
                self.grid[row][column] = player

                # Return the row where the piece landed
                return row

    def get_cell(self, row, column):
        # Return the value stored at a position
        return self.grid[row][column]

    def get_valid_columns(self):
        # Return every column that is not full
        valid_columns = []

        for column in range(COLUMNS):
            if self.is_valid_move(column):
                valid_columns.append(column)

        return valid_columns

    def get_board_state(self):
        # Return an independent copy of the board
        return [
            row.copy() for row in self.grid
        ]

    def reset(self):

        # Create a new empty board
        self.grid = [
            [0 for column in range(COLUMNS)]
            for row in range(ROWS)
        ]