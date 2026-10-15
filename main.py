import pygame

from game.board import Board, ROWS, COLUMNS


# Window settings
WIDTH = 1280
HEIGHT = 720
FPS = 60

# Board settings
CELL_SIZE = 80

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


def draw_board(screen, board):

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

    board.drop_piece(3, 1)
    board.drop_piece(3, 2)
    board.drop_piece(4, 1)

    running = True

    while running:

        # Handle events
        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                running = False

        # Clear screen
        screen.fill(BACKGROUND_COLOR)

        # Draw Connect Four board
        draw_board(screen, board)

        # Update display
        pygame.display.flip()

        # Control frame rate
        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    main()