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
SPRITESHEET_FILE = "tokenSprites.png"
WINSPRITESHEET_FILE = "tokenAniWin.png"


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
CURSOR_SCALE = 1

MS_PER_FRAME = 60  # Adjust speed (60ms per frame = 240ms total)


class Renderer:
    def __init__(self, width, height):
        self.drop_anim = None
        self.animation_in_progress = False
        self.screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption("Connect More")

        self.cursor_column = COLUMNS // 2
        self.font = pygame.font.Font(None, 42)

        # Load original PNG images. The unscaled originals are kept so the
        # board can be re-scaled (see set_scale) without losing quality.
        self.background = self.load_image(BACKGROUND_FILE)
        self.background = self.scale_image(self.background, BACKGROUND_SCALE)

        
        self.sheet = self.load_image(SPRITESHEET_FILE)
        self._raw_board = self.load_image(BOARD_FILE)
        # self.drop_anim = None
        
        self._raw_player1 = self.load_image(PLAYER1_FILE)
        self._raw_player2 = self.load_image(PLAYER2_FILE)

        self.winSheet = self.load_image(WINSPRITESHEET_FILE)


        self.set_scale(1.0)

    def set_scale(self, factor):
        """Scale the board, tokens, spacing and cursor together, keeping the
        board centered on screen. 1.0 is the normal size used by real games;
        the start screen uses a smaller board to make room for the title."""
        width, height = self.screen.get_size()
        self.scale_factor = factor

        self.board_image = self.scale_image(self._raw_board, BOARD_SCALE * factor)
        self.player1_image = self.scale_image(self._raw_player1, PIECE_SCALE * factor)
        self.player2_image = self.scale_image(self._raw_player2, PIECE_SCALE * factor)

        self.player1_frames = [self.get_frame(i * 384, 0, 384, 384, PIECE_SCALE * factor, self.sheet) for i in range(12)]
        self.player2_frames = [self.get_frame(i * 384, 384, 384, 384, PIECE_SCALE * factor, self.sheet) for i in range(12)]

        self.player1Win_frames = [self.get_frame(i * 384, 0, 384, 384, PIECE_SCALE * factor, self.winSheet) for i in range(6)]
        self.player2Win_frames = [self.get_frame(i * 384, 384, 384, 384, PIECE_SCALE * factor, self.winSheet) for i in range(6)]

        # Center board on screen.
        board_w, board_h = self.board_image.get_size()
        self.board_x = (width - board_w) // 2
        self.board_y = (height - board_h) // 2

        # Token spacing and cursor offset scale with the board.
        self.piece_spacing_x = PIECE_SPACING_X * factor
        self.piece_spacing_y = PIECE_SPACING_Y * factor
        self.cursor_y_offset = CURSOR_Y_OFFSET * factor

        # Bottom-left token position relative to board.
        self.piece_start_x = self.board_x + GRID_OFFSET_X * factor
        self.piece_start_y = self.board_y + board_h - GRID_OFFSET_Y * factor

    def load_image(self, filename):
        path = os.path.join(ASSET_DIR, filename)
        return pygame.image.load(path).convert_alpha()

    def get_frame(self, x, y, width, height, scale, sheet):
        frame = pygame.Surface((width, height), pygame.SRCALPHA).convert_alpha()
        frame.blit(sheet, (0, 0), (x, y, width, height))
        return self.scale_image(frame, scale)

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


    def draw(self, board, current_player, winner, turn_time=None):
        # Background image.
        self.screen.blit(
            self.background,
            (BACKGROUND_X, BACKGROUND_Y)
        )
        # Game pieces.
        
        self.draw_pieces(board)
        self.draw_drop_anim(board)
        # Board image.    

        # Current player's cursor.
        
        self.screen.blit(self.board_image, (self.board_x, self.board_y))
        self.draw_cursor(current_player, winner)
        self.draw_win_anim(board, winner)

        # Game title and winner.
        self.draw_status(winner)
        if turn_time is not None and winner == 0:
            seconds = max(0, int(turn_time + 0.999))
            color = (255, 255, 255)
            if seconds <= 10:
                color = (239, 68, 68)
            elif seconds <= 15:
                color = (255, 220, 50)
            timer = self.font.render(str(seconds), True, color)
            self.screen.blit(
                timer,
                timer.get_rect(topright=(self.screen.get_width() - 30, 18)),
            )

    def draw_pieces(self, board):
        drawingBoard = [row[:] for row in board.grid]
        if board.animationDue and board.last_move:
            row, column = board.last_move
            self.trigger_drop_anim(board.grid[row][column], column, row)
            drawingBoard[row][column] = 0
        else: 
            if board.animationDue == False:
                drawingBoard = [row[:] for row in board.grid]
           

        board.animationDue = False

        for row in range(ROWS):
            for column in range(COLUMNS):
                player = drawingBoard[row][column]
                if player == 0 or self.animation_in_progress is True and (row, column) == board.last_move:
                    continue

                image = self.player1_image if player == 1 else self.player2_image
                center_x = self.piece_start_x + column * self.piece_spacing_x
                center_y = self.piece_start_y - (ROWS - 1 - row) * self.piece_spacing_y
                rect = image.get_rect(center=(round(center_x), round(center_y)))
                self.screen.blit(image, rect)

    def draw_cursor(self, current_player, winner):
        if winner != 0 or self.animation_in_progress is True:
            return

        # Cursor is horizontally aligned with the token columns.
        center_x = (
            self.piece_start_x
                + self.cursor_column * self.piece_spacing_x
        )

        # Position above the top row.
        center_y = (
            self.piece_start_y
                - ROWS * self.piece_spacing_y
                - self.cursor_y_offset
        )

        if current_player == 1:
            image = self.player1_image
        else:
            image = self.player2_image

        

        rect = image.get_rect(
            center=(
                round(center_x),
                round(center_y)
            )
        )

        self.screen.blit(image, rect)




    def trigger_drop_anim(self, player, column, row):
        self.drop_anim = {
        "player": player,
        "column": column,
        "row": row,
        "start_time": pygame.time.get_ticks(),
    }



    def trigger_place_anim(self, player, x, y):
            self.place_anim = {
                "player": player,
                "x": x,
                "y": y,
                "start_time": pygame.time.get_ticks(),
            }
            

    # 3. Add a method to draw frames 1-4 above the board:
    def draw_drop_anim(self, board):
        if self.drop_anim is None:
            return
        self.animation_in_progress = True
        elapsed = pygame.time.get_ticks() - self.drop_anim["start_time"]
          # Adjust speed (60ms per frame = 240ms total)
        step = elapsed // MS_PER_FRAME  # Each frame lasts 60ms

        # Frames 1, 2, 3, 4 
        if step >= 11:
            self.animation_in_progress = False

        if step >= 12:
            self.drop_anim = None
            return

        frame_idx = 0 + step
        frames = self.player1_frames if self.drop_anim["player"] == 1 else self.player2_frames
        image = self.scale_image(frames[frame_idx], 1.3)

        top_y = self.piece_start_y - ROWS * self.piece_spacing_y - self.cursor_y_offset

        center_x = self.piece_start_x + board.last_move[1] * self.piece_spacing_x
        center_y = self.piece_start_y - (ROWS - 1 - board.last_move[0]) * self.piece_spacing_y

        top = image.get_rect(center=(round(center_x), round(top_y)))
        destination = image.get_rect(center=(round(center_x), round(center_y)))


        if step < 4:
            move = image.get_rect(center=(round(center_x), round(top_y + 5**step)))
            self.screen.blit(image, move)
        else:
        
            rect = image.get_rect(center=(round(center_x), round(center_y)))  # Move down over time

            move = image.get_rect(center=(round(center_x), round(center_y)))

            # move = image.get_rect(center=(round(center_x), round(center_y)+(elapsed*(board.last_move[0]))))  # Move down over time
            # if move.y >= rect.y:
            #     self.screen.blit(image, move)
            # else:
            self.screen.blit(image, rect)
            
                    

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

    def reset(self):
        self.drop_anim = None
        self.animation_in_progress = False
        self.cursor_column = COLUMNS // 2

    def draw_win_anim(self, board, winner):
        if winner == 0 or not board.winning_cells or self.animation_in_progress:
            self.win_anim_start = None
            return

        if self.win_anim_start is None:
            self.win_anim_start = pygame.time.get_ticks()


        frames = self.player1Win_frames if winner == 1 else self.player2Win_frames

        elapsed = pygame.time.get_ticks() - self.win_anim_start
        step = elapsed // (MS_PER_FRAME+20)
        frame_idx = step % len(frames)
        image = self.scale_image(frames[frame_idx], 1.3)

        # move = image.get_rect(center=(round(center_x), round(center_y)+(elapsed*(board.last_move[0]))))  # Move down over time
        # if move.y >= rect.y:
        #     self.screen.blit(image, move)
        # else:

        for row, column in board.winning_cells:
            center_x = self.piece_start_x + column * self.piece_spacing_x
            center_y = self.piece_start_y - (ROWS - 1 - row) * self.piece_spacing_y
            rect = image.get_rect(center=(round(center_x), round(center_y)))
            self.screen.blit(image, rect)

        



        

    