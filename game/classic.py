import os
import pygame
from game.sounds import get_sound
from game.board import Board
from game.renderer import Renderer
from game.AI import AIPlayer


FPS = 60
MOVE_DELAY = 0.6


class classicMode:
    def __init__(
            self,
            width,
            height,
            multiplayer=False,
            difficulty="easy",
            net=None,
            seats=None,
    ):
        self.width = width
        self.height = height

        self.board = Board()
        self.renderer = Renderer(width, height)
        self.clock = pygame.time.Clock()

        self.multiplayer = multiplayer
        self.ai = None

        if not multiplayer:
            self.ai = AIPlayer(difficulty)

        self.current_player = 1
        self.winner = 0
        self.running = True
        self.ai_move_timer = 0
        self.ai_move_delay = MOVE_DELAY

        # Phone play. net is None for kiosk-only games, so Classic Mode
        # behaves exactly as before. seats maps player number to
        # "phone" or "kiosk".
        self.net = net
        self.seats = seats or {1: "kiosk", 2: "kiosk"}
        self.net_font = pygame.font.Font(None, 28)
        self.phone_input = False   # True only while applying a phone command
        self.exit_to = "attract"   # where ModeState goes when this mode ends
        self.win_recorded = False
        self.ruleset = "classic"

    def run(self):
        while self.running:
            self.clock.tick(FPS)
            self.handle_events()
            self.process_network()
            self.record_winner()

            # Wait before the AI makes its move.
            if (
                    not self.multiplayer
                    and self.current_player == 2
                    and self.winner == 0
            ):
                self.ai_move_timer += self.clock.get_time() / 1000

                if self.ai_move_timer >= self.ai_move_delay:
                    self.make_ai_move()
                    self.ai_move_timer = 0
            else:
                self.ai_move_timer = 0

            # Always draw the board, regardless of whose turn it is.
            self.renderer.draw(
                self.board,
                self.current_player,
                self.winner
            )
            self.draw_net_overlay()
            self.publish_state()

            pygame.display.flip()

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.KEYDOWN:
                self.handle_key(event.key)

            elif (
                    event.type == pygame.MOUSEBUTTONDOWN
                    and event.button == 1
            ):
                self.handle_mouse_click(event.pos[0])

    def handle_key(self, key):
        if key == pygame.K_ESCAPE:
            self.running = False
            return
        if key == pygame.K_r:
            self.restart()
            return
        # Ignore input while the AI is thinking or playing.
        if (
                not self.multiplayer
                and self.current_player == 2
        ) or self.winner != 0:
            return

        # A phone owns this turn; the kiosk keyboard must not play it.
        if (
                self.seats.get(self.current_player) == "phone"
                and not self.phone_input
        ):
            return

        if key in (pygame.K_LEFT, pygame.K_a):
            self.renderer.move_cursor(-1)

        elif key in (pygame.K_RIGHT, pygame.K_d):
            self.renderer.move_cursor(1)

        elif key in (
                pygame.K_SPACE,
                pygame.K_RETURN,
                pygame.K_DOWN
        ):
            self.make_move(self.renderer.cursor_column)

    def handle_mouse_click(self, mouse_x):
        if (
                not self.multiplayer
                and self.current_player == 2
        ) or self.winner != 0:
            return

        if self.seats.get(self.current_player) == "phone":
            return

        column = self.renderer.column_at_x(mouse_x)

        if column is not None:
            self.renderer.cursor_column = column
            self.make_move(column)

    def make_move(self, column):
        if self.winner != 0:
            return

        # Only human moves come through this method.
        if not self.multiplayer and self.current_player == 2:
            return

        row = self.board.drop_piece(
            column,
            self.current_player
        )
        get_sound("piece_place.mp3", True).play()

        if row is None:
            return

        if self.board.check_win(
                row, column, self.current_player
        ):
            self.winner = self.current_player
            return

        if self.board.is_full():
            self.winner = 3
            return

        self.current_player = (
            2 if self.current_player == 1 else 1
        )

    def make_ai_move(self):
        column = self.ai.choose_move(self.board)

        if column is None:
            self.winner = 3
            return

        row = self.board.drop_piece(column, 2)

        if row is None:
            return

        if self.board.check_win(row, column, 2):
            self.winner = 2

        elif self.board.is_full():
            self.winner = 3

        else:
            self.current_player = 1

    # ==========================================
    # PHONE CONTROLLER
    # ==========================================
    # A phone sends the same intents as the keyboard (left, right, drop,
    # power-up 1-5, cancel). They are turned into key presses and go through
    # handle_key, so Classic and Power-Up rules live in exactly one place.

    def record_winner(self):
        """Add one win to the leaderboard for this mode."""
        if self.winner not in (1, 2) or self.win_recorded:
            return

        name = ""
        if self.net is not None and self.seats.get(self.winner) == "phone":
            name = self.net.get_player_name(self.winner)
        if not name:
            name = f"Player {self.winner}"

        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        filename = "powerup.txt" if self.ruleset == "powerup" else "classic.txt"
        path = os.path.join(project_root, filename)

        scores = []
        found = False
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as file:
                for line in file:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        old_name, count = line.rsplit(",", 1)
                        count = int(count)
                    except (ValueError, TypeError):
                        continue

                    if old_name.casefold() == name.casefold():
                        count += 1
                        name = old_name
                        found = True
                    scores.append([old_name, count])

        if not found:
            scores.append([name, 1])

        with open(path, "w", encoding="utf-8") as file:
            for player_name, count in scores:
                file.write(f"{player_name},{count}\\n")

        self.win_recorded = True

    def restart(self):
        """Start a fresh game with the same settings, seats and phones."""
        self.__init__(
            self.width,
            self.height,
            multiplayer=self.multiplayer,
            difficulty=self.ai.difficulty if self.ai else "easy",
            net=self.net,
            seats=self.seats,
        )

    def process_network(self):
        """Apply commands queued by phones. The kiosk stays authoritative."""
        if self.net is None:
            return

        for event in self.net.poll():
            if event[0] != "cmd":
                continue
            _, seat, command = event
            if self.seats.get(seat) == "phone":
                self.handle_remote_command(seat, command)

    def press_from_phone(self, key):
        self.phone_input = True
        try:
            self.handle_key(key)
        finally:
            self.phone_input = False

    def handle_remote_command(self, seat, command):
        kind = command["type"]

        # After game over either phone can rematch or go back to the menu.
        if kind == "rematch":
            if self.winner != 0:
                self.restart()
            return

        if kind == "quit":
            if self.winner != 0:
                self.exit_to = "setup"
                self.running = False
            return

        # Everything else is only accepted from the player whose turn it is.
        if self.winner != 0 or seat != self.current_player:
            return

        if kind == "move":
            self.press_from_phone(
                pygame.K_LEFT if command["dir"] < 0 else pygame.K_RIGHT
            )

        elif kind == "drop":
            self.press_from_phone(pygame.K_RETURN)

    def snapshot(self):
        """Everything a phone needs to draw the controller."""
        return {
            "phase": "over" if self.winner != 0 else "playing",
            "ruleset": "classic",
            "turn": self.current_player,
            "winner": self.winner,
            "cursor": self.renderer.cursor_column,
            "seats": {str(seat): kind for seat, kind in self.seats.items()},
            "message": "",
        }

    def publish_state(self):
        if self.net is not None:
            self.net.publish(self.snapshot())

    def draw_net_overlay(self):
        """Phone status at the bottom of the kiosk screen."""
        if self.net is None:
            return

        screen = self.renderer.screen
        height = screen.get_height()
        width = screen.get_width()

        colors = {1: (230, 55, 65), 2: (255, 220, 50)}
        missing = []
        for seat, left in ((1, True), (2, False)):
            kind = self.seats[seat]
            if kind == "phone":
                online = self.net.is_connected(seat)
                state = "phone" if online else "phone (reconnecting...)"
                if not online:
                    missing.append(seat)
            elif kind == "ai":
                state = "computer"
            else:
                state = "this screen"
            text = self.net_font.render(f"Player {seat}: {state}", True, colors[seat])
            rect = text.get_rect(bottom=height - 14)
            if left:
                rect.left = 20
            else:
                rect.right = width - 20
            screen.blit(text, rect)

        # A phone dropped out: show the QR so it (or a new phone) can rejoin.
        if missing and self.winner == 0:
            from game.join_panel import draw_join_panel

            draw_join_panel(
                screen, self.net,
                f"Player {missing[0]}: scan\nto reconnect",
                corner="topright",
            )