import pygame
from game.game import Game

WIDTH = 1280
HEIGHT = 720


def main():
    pygame.init()
    game = Game(WIDTH, HEIGHT)
    game.run()
    pygame.quit()


if __name__ == "__main__":
    main()