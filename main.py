import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import pygame
#http://localhost:8080
from game.game import Game

WIDTH = 100
HEIGHT = 100

def main():
    global WIDTH, HEIGHT
    pygame.init()
    monitors = pygame.display.get_desktop_sizes()
    # Select the primary monitor's width and height
    WIDTH = monitors[0][0]
    HEIGHT = monitors[0][1]

    WIDTH = int(WIDTH * 0.8)
    HEIGHT = int(HEIGHT * 0.8)

    print(f"Primary monitor width: {WIDTH}, height: {HEIGHT}")

    game = Game(WIDTH, HEIGHT)
    game.run()

    pygame.quit()


if __name__ == "__main__":
    main()