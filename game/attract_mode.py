import pygame
import sys
from game.classic import classicMode
from game.powerup_mode import powerupMode
from game.AI import AIPlayer

from game.powerups import check_result


FPS = 60
MOVE_DELAY = 0.2
RESTART_DELAY = 2.0


class AttractMode:
    def __init__(self, width, height):
        self.width = width
        self.height = height

        self.clock = pygame.time.Clock()

        self.ai_one = AIPlayer(difficulty="impossible")
        self.ai_two = AIPlayer(difficulty="impossible")

        self.current_player = 1
        self.winner = 0
        self.running = True

        self.ruleset = "classic"

        self.move_timer = 0
        self.restart_timer = 0

        self.start_classic_game()

    def start_classic_game(self):
        self.game = classicMode(
            self.width,
            self.height,
            multiplayer=True
        )

        self.game.current_player = 1
        self.game.winner = 0

        self.ruleset = "classic"

    def start_powerup_game(self):
        self.game = powerupMode(
            self.width,
            self.height,
            multiplayer=True,
            difficulty="impossible"
        )

        self.game.current_player = 1
        self.game.winner = 0

        self.ruleset = "powerup"

    def run(self):
        while self.running:
            delta_time = self.clock.tick(FPS) / 1000

            self.handle_events()

            if self.game.winner == 0:
                self.move_timer += delta_time

                if self.move_timer >= MOVE_DELAY:
                    self.make_ai_move()
                    self.move_timer = 0

            else:
                self.restart_timer += delta_time

                if self.restart_timer >= RESTART_DELAY:
                    self.reset_game()

            self.game.renderer.draw(
                self.game.board,
                self.game.current_player,
                self.game.winner
            )

            if self.ruleset == "powerup":
                self.game.draw_overlay(self.game.renderer.screen)

            pygame.display.flip()

        return

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_m:
                    self.running = False

                elif event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
    def make_ai_move(self):
        player = self.game.current_player

        ai = self.ai_one if player == 1 else self.ai_two

        if self.ruleset == "classic":
            column = ai.choose_move(self.game.board)

            if column is None:
                self.game.winner = 3
                return

            row = self.game.board.drop_piece(column, player)

            if row is None:
                return

            if self.game.board.check_win(row, column, player):
                self.game.winner = player

            elif self.game.board.is_full():
                self.game.winner = 3

            else:
                self.game.current_player = 2 if player == 1 else 1

        else:
            self.make_powerup_move(ai, player)

    def make_powerup_move(self, ai, player):
        board = self.game.board
        powerups = self.game.powerups

        legal = powerups.legal_columns(board, player)

        if not legal:
            self.game.winner = 3
            return

        choice = ai.choose_powerup(board, powerups, player)

        if choice is not None:
            slot, target = choice

            if powerups.use(board, player, slot, target):
                result = check_result(board, player)

                if result != 0:
                    self.game.winner = result
                    return

                if board.is_full():
                    self.game.winner = 3
                    return

        legal = powerups.legal_columns(board, player)

        if not legal:
            self.game.winner = 3
            return

        column = ai.choose_move(board, legal)

        if column is None:
            self.game.winner = 3
            return

        self.game.drop_for(player, column)

    def reset_game(self):
        if self.ruleset == "classic":
            self.start_powerup_game()
        else:
            self.start_classic_game()

        self.move_timer = 0
        self.restart_timer = 0