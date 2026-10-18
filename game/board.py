# Connect-More Board

ROWS = 6
COLUMNS = 7


class Board:

    def __init__(self):

        # Create a 6x7 board filled with zeros
        self.grid = [
            [0 for column in range(COLUMNS)]
            for row in range(ROWS)
        ]

    def is_valid_move(self, column):

        # Check if the column exists
        if column < 0 or column >= COLUMNS:
            return False

        # Check if the top position is empty
        return self.grid[0][column] == 0

    def drop_piece(self, column, player):

        # Check if the column is available
        if not self.is_valid_move(column):
            return None

        # Search from bottom to top
        for row in range(ROWS - 1, -1, -1):

            if self.grid[row][column] == 0:

                self.grid[row][column] = player

                return row