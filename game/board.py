ROWS = 6
COLUMNS = 7
CONNECT_LENGTH = 4


class Board:
    def __init__(self):
        self.grid = [
            [0 for _ in range(COLUMNS)]
            for _ in range(ROWS)
        ]

    def drop_piece(self, column, player):
        if column < 0 or column >= COLUMNS:
            return None

        # Start at the bottom and find the first empty space.
        for row in range(ROWS - 1, -1, -1):
            if self.grid[row][column] == 0:
                self.grid[row][column] = player
                return row

        # The column is full.
        return None

    def check_win(self, row, column, player):
        directions = [
            (0, 1),   # Horizontal
            (1, 0),   # Vertical
            (1, 1),   # Diagonal down-right
            (1, -1)   # Diagonal down-left
        ]

        for row_step, col_step in directions:
            count = 1

            # Count matching pieces in both directions.
            for direction in (1, -1):
                r = row + row_step * direction
                c = column + col_step * direction

                while (
                        0 <= r < ROWS
                        and 0 <= c < COLUMNS
                        and self.grid[r][c] == player
                ):
                    count += 1
                    r += row_step * direction
                    c += col_step * direction

            if count >= CONNECT_LENGTH:
                return True

        return False

    def is_full(self):
        return all(
            self.grid[0][column] != 0
            for column in range(COLUMNS)
        )