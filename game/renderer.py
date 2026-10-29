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

# BOARD_X = 190
# BOARD_Y = 150
BOARD_SCALE = .25


# ==========================================
# GRID POSITION AND SIZE
# ==========================================

GRID_X = 285
GRID_Y = 203

GRID_WIDTH = 600
GRID_HEIGHT = 470


# ==========================================
# TOKEN POSITION AND SPACING
# ==========================================
# These settings are independent of GRID_WIDTH
# and GRID_HEIGHT.
#
# PIECE_START_X/Y are the center of the
# bottom-left token position.
#
# Increase PIECE_SPACING_X to spread columns.
# Increase PIECE_SPACING_Y to spread rows.



PIECE_SPACING_X = GRID_WIDTH / COLUMNS
PIECE_SPACING_X = 384 * BOARD_SCALE  # Token spacing is proportional to board size.
PIECE_SPACING_Y = PIECE_SPACING_X  # Keep token placement square, not rectangular.

PIECE_START_X = (GRID_X + (PIECE_SPACING_X)) - 55
PIECE_START_Y = (GRID_Y + GRID_HEIGHT) - (PIECE_SPACING_Y) + 75

# ==========================================
# TOKEN SIZE
# ==========================================
# 1.0 = original image size
# 0.5 = half original image size
# 0.75 = three-quarters original image size

PIECE_SCALE = BOARD_SCALE  # Token size is proportional to board size.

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
        self.background = self.scale_image( self.background, BACKGROUND_SCALE)

        self.board_image = self.load_image(BOARD_FILE)
        self.board_image = self.scale_image(self.board_image, BOARD_SCALE)

        self.player1_image = self.load_image(PLAYER1_FILE)
        self.player1_image = self.scale_image(self.player1_image, PIECE_SCALE)
        self.player2_image = self.load_image(PLAYER2_FILE)
        self.player2_image = self.scale_image(self.player2_image, PIECE_SCALE)

        GRID_WIDTH, GRID_HEIGHT = self.board_image.get_size()
        self.board_x = (width - GRID_WIDTH) // 2
        self.board_y = (height - GRID_HEIGHT) // 2 # position the board in the center of the screen


        # piece_w, piece_h = self.player1_image.get_size()
        # self.piece_spacing_x = piece_w
        # self.piece_spacing_y = piece_h 

        self.grid_width = self.board_x
        self.grid_height = self.board_y

        # 4. Automatically center the grid zone inside the board frame
        # This calculates the exact left/top border size of the board asset
        board_margin_x = (GRID_WIDTH - self.grid_width) // 2
        board_margin_y = (GRID_HEIGHT - self.grid_height) // 2

        # Final screen coordinates for the grid system
        self.grid_x = (width - GRID_WIDTH) // 2
        self.grid_y = (height - GRID_HEIGHT) // 2

        # 5. Position the centers of the token slots
        self.piece_start_x = self.grid_x + (PIECE_SPACING_X / 2)
        self.piece_start_y = self.grid_y + self.grid_height - (PIECE_SPACING_Y / 2)
        
        # Token size depends only on PIECE_SCALE.
        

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
        if GRID_X <= x < GRID_X + GRID_WIDTH:
            return int(
                (x - GRID_X) / (GRID_WIDTH / COLUMNS)
            )

        return None

    def draw(self, board, current_player, winner):
        # Background image.
        self.screen.blit(
            self.background,
            (BACKGROUND_X, BACKGROUND_Y)
        )

        # Board image.
        self.screen.blit(
            self.board_image,
            (self.board_x, self.board_y)
        )

        # Game pieces.
        self.draw_pieces(board)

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
                        PIECE_START_X
                        + column * PIECE_SPACING_X
                )

                center_y = (
                        PIECE_START_Y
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
                PIECE_START_X
                + self.cursor_column * PIECE_SPACING_X
        )

        # Position above the top row.
        center_y = (
                PIECE_START_Y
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