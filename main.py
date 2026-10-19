import pygame

from game.board import Board, ROWS, COLUMNS


# Window settings
FPS = 60

# Fullscreen setup for Batocera
pygame.init()
pygame.mouse.set_visible(True)
screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
WIDTH, HEIGHT = screen.get_size()
pygame.display.set_caption("Connect Four")

# Board settings
CELL_SIZE = min((WIDTH - 40) // COLUMNS, (HEIGHT - 110) // ROWS)

DROP_SPEED = 3000

BOARD_WIDTH = COLUMNS * CELL_SIZE
BOARD_HEIGHT = ROWS * CELL_SIZE

BOARD_X = (WIDTH - BOARD_WIDTH) // 2
BOARD_Y = (HEIGHT - BOARD_HEIGHT) // 2


# Colors
BACKGROUND_COLOR = (20, 20, 30)

BOARD_BLUE = (30, 90, 220)

EMPTY_CELL = (12, 16, 35)

PLAYER_1_COLOR = (235, 65, 65)

PLAYER_2_COLOR = (255, 210, 50)


def draw_board(screen, board, falling_piece=None):

    # Draw the blue board background
    pygame.draw.rect(
        screen,
        BOARD_BLUE,
        (BOARD_X, BOARD_Y, BOARD_WIDTH, BOARD_HEIGHT),
        border_radius=15
    )

    # Draw every position on the board
    for row in range(ROWS):

        for column in range(COLUMNS):

            # Calculate the center of the circle
            x = BOARD_X + column * CELL_SIZE + CELL_SIZE // 2

            y = BOARD_Y + row * CELL_SIZE + CELL_SIZE // 2

            # Determine circle color
            piece = board.grid[row][column]

            # Hide the final piece while it is falling
            if falling_piece is not None:

                if (
                    row == falling_piece["row"]
                    and column == falling_piece["column"]
                ):
                    piece = 0

            if piece == 1:
                color = PLAYER_1_COLOR

            elif piece == 2:
                color = PLAYER_2_COLOR

            else:
                color = EMPTY_CELL

            # Draw the circle
            pygame.draw.circle(
                screen,
                color,
                (x, y),
                CELL_SIZE // 2 - 8
            )


def draw_falling_piece(screen, falling_piece):

    if falling_piece is None:
        return

    # Get the selected column
    column = falling_piece["column"]

    # Calculate horizontal position
    x = BOARD_X + column * CELL_SIZE + CELL_SIZE // 2

    # Get current vertical position
    y = int(falling_piece["y"])

    # Determine piece color
    if falling_piece["player"] == 1:
        color = PLAYER_1_COLOR
    else:
        color = PLAYER_2_COLOR

    # Draw the falling piece
    pygame.draw.circle(
        screen,
        color,
        (x, y),
        CELL_SIZE // 2 - 8
    )

def main():

    # Initialize Pygame
    pygame.init()

    # Create window
    screen = pygame.display.set_mode((WIDTH, HEIGHT))

    pygame.display.set_caption("Connect-More")

    # Create clock
    clock = pygame.time.Clock()

    # Create Connect Four board
    
    board = Board()

    falling_piece = None

    # Temporary player tracking for testing
    current_player = 1


    running = True

    while running:

        dt = clock.tick(FPS) / 1000.0

        # Handle events
        for event in pygame.event.get():

            # Close the game
            if event.type == pygame.QUIT:
                running = False

            # Detect left mouse clicks
            elif event.type == pygame.MOUSEBUTTONDOWN:

                # Only allow left clicks when no piece is falling
                if event.button == 1 and falling_piece is None:

                    mouse_x, mouse_y = event.pos

                    # Check whether the click is inside the board
                    if (
                        BOARD_X <= mouse_x < BOARD_X + BOARD_WIDTH
                        and BOARD_Y <= mouse_y < BOARD_Y + BOARD_HEIGHT
                    ):

                        # Determine selected column
                        column = (mouse_x - BOARD_X) // CELL_SIZE

                        # Place piece in board data
                        row = board.drop_piece(column, current_player)

                        if row is not None:

                            # Start falling animation
                            falling_piece = {
                                "column": column,
                                "row": row,
                                "player": current_player,
                                "y": BOARD_Y - CELL_SIZE // 2
                            }

            elif event.type == pygame.KEYDOWN:

                if event.key == pygame.K_r:

                    board.reset()

                    current_player = 1

                    falling_piece = None

        # Clear screen
        screen.fill(BACKGROUND_COLOR)

        # Update falling-piece animation
        if falling_piece is not None:

            row = falling_piece["row"]

            # Calculate where the piece should stop
            target_y = (
                BOARD_Y
                + row * CELL_SIZE
                + CELL_SIZE // 2
            )

            # Move the piece downward
            falling_piece["y"] += DROP_SPEED * dt

            # Check if the piece reached its destination
            if falling_piece["y"] >= target_y:

                falling_piece = None

                # Switch to the next player
                current_player = 3 - current_player

        # Draw Connect Four board
        draw_board(screen, board, falling_piece)

        draw_falling_piece(screen, falling_piece)
        # for cursor in Batocera just for testing
        mouse_x, mouse_y = pygame.mouse.get_pos()
        if current_player == 1:
            cursor_color = PLAYER_1_COLOR
        else:
            cursor_color = PLAYER_2_COLOR
        pygame.draw.circle(screen, (0, 0, 0), (mouse_x, mouse_y), 17)
        pygame.draw.circle(screen, cursor_color, (mouse_x, mouse_y), 14)
        # Update display
        pygame.display.flip()

        # Control frame rate
        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    main()
