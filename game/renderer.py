import os
import pygame

from game.board import ROWS, COLUMNS


# ==========================================
# DISPLAY SETTINGS
# ==========================================

WIDTH = 1280
HEIGHT = 720


# ==========================================
# IMAGE FILES
# ==========================================

ASSET_DIR = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "assets"
)

BACKGROUND_FILE = "background.png"
BOARD_FILE = "board.png"
PLAYER1_FILE = "player1.png"
PLAYER2_FILE = "player2.png"


# ==========================================
# BACKGROUND POSITION AND SCALE
# ==========================================

BACKGROUND_X = 0
BACKGROUND_Y = 0
BACKGROUND_SCALE = 1


# ==========================================
# BOARD POSITION AND SCALE
# ==========================================

BOARD_SCALE = .25


# ==========================================
# GRID POSITION AND SIZE
# ==========================================

GRID_OFFSET_X = 65
GRID_OFFSET_Y = 59


# ==========================================
# TOKEN POSITION AND SPACING
# ==========================================

PIECE_SPACING_X = 384 * BOARD_SCALE
PIECE_SPACING_Y = PIECE_SPACING_X

# ==========================================
# TOKEN SIZE
# ==========================================

PIECE_SCALE = BOARD_SCALE

CURSOR_Y_OFFSET = 45
CURSOR_SCALE = 0.85


class Renderer:
    def __init__(self, width, height):
        self.screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption("Connect More")

        self.cursor_column = COLUMNS // 2
        self.font = pygame.font.Font(None, 42)

        # Load original PNG images.
        self.background = self.load_image(BACKGROUND_FILE)
        self.background = self.scale_image(self.background, BACKGROUND_SCALE)

        self.board_image = self.load_image(BOARD_FILE)
        self.board_image = self.scale_image(self.board_image, BOARD_SCALE)

        self.player1_image = self.load_image(PLAYER1_FILE)
        self.player1_image = self.scale_image(self.player1_image, PIECE_SCALE)

        self.player2_image = self.load_image(PLAYER2_FILE)
        self.player2_image = self.scale_image(self.player2_image, PIECE_SCALE)

        # Center board on screen.
        board_w, board_h = self.board_image.get_size()
        self.board_x = (width - board_w) // 2
        self.board_y = (height - board_h) // 2

        # Bottom-left token position relative to board.
        self.piece_start_x = self.board_x + GRID_OFFSET_X
        self.piece_start_y = self.board_y + board_h - GRID_OFFSET_Y

        # Token spacing.
        self.piece_spacing_x = PIECE_SPACING_X
        self.piece_spacing_y = PIECE_SPACING_Y

        self.piece_start_x = self.board_x + GRID_OFFSET_X
        self.piece_start_y = self.board_y + board_h - GRID_OFFSET_Y
        

    def load_image(self, filename):
        path = os.path.join(ASSET_DIR, filename)
        return pygame.image.load(path).convert_alpha()

    def scale_image(self, image, scale):
        """Scale an image uniformly without stretching it."""
        width, height = image.get_size()

        new_size = (
            max(1, round(width * scale)),
            max(1, round(height * scale))
        )

        return pygame.transform.scale(image, new_size)

    def move_cursor(self, amount):
        self.cursor_column = max(
            0,
            min(COLUMNS - 1, self.cursor_column + amount)
        )

    def column_at_x(self, x):
        grid_x = self.piece_start_x - self.piece_spacing_x / 2
        grid_width = self.piece_spacing_x * COLUMNS

        if grid_x <= x < grid_x + grid_width:
            return int(
                (x - grid_x) / (grid_width / COLUMNS)
            )

        return None


    def draw(self, board, current_player, winner):
        # Background image.
        self.screen.blit(
            self.background,
            (BACKGROUND_X, BACKGROUND_Y)
        )
        # Game pieces.
        self.draw_pieces(board)
        
        # Board image.
        self.screen.blit(self.board_image, (self.board_x, self.board_y))

        

        # Current player's cursor.
        self.draw_cursor(current_player, winner)

        # Game title and winner.
        self.draw_status(winner)

    def draw_pieces(self, board):
        for row in range(ROWS):
            for column in range(COLUMNS):
                player = board.grid[row][column]

                if player == 0:
                    continue

                if player == 1:
                    image = self.player1_image
                else:
                    image = self.player2_image

                # Positions are based on the fixed bottom-left
                # reference point, not the grid dimensions.
                center_x = (
                    self.piece_start_x

                        + column * PIECE_SPACING_X
                )

                center_y = (

                               self.piece_start_y
                        - (ROWS - 1 - row) * PIECE_SPACING_Y
                )

                rect = image.get_rect(
                    center=(
                        round(center_x),
                        round(center_y)
                    )
                )

                self.screen.blit(image, rect)

    def draw_cursor(self, current_player, winner):
        if winner != 0:
            return

        # Cursor is horizontally aligned with the token columns.
        center_x = (
            self.piece_start_x

                + self.cursor_column * PIECE_SPACING_X
        )

        # Position above the top row.
        center_y = (

            self.piece_start_y
                - ROWS * PIECE_SPACING_Y
                - CURSOR_Y_OFFSET
        )

        if current_player == 1:
            image = self.player1_image
        else:
            image = self.player2_image

        cursor_image = self.scale_image(
            image, CURSOR_SCALE
        )

        rect = cursor_image.get_rect(
            center=(
                round(center_x),
                round(center_y)
            )
        )

        self.screen.blit(cursor_image, rect)

    def draw_status(self, winner):
        if winner == 1:
            message = "Player 1 Wins!"
        elif winner == 2:
            message = "Player 2 Wins!"
        elif winner == 3:
            message = "It's a Draw!"
        else:
            message = "Connect More"

        text = self.font.render(
            message, True, (255, 255, 255)
        )

        rect = text.get_rect(
            center=(WIDTH // 2, 40)
        )

        self.screen.blit(text, rect)