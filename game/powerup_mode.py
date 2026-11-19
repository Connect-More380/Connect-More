import copy
import sys

import pygame
from game import renderer as R
from game.sounds import get_sound
from game.classic import classicMode, FPS
from game.board import ROWS, COLUMNS
from game.powerups import (
    PowerUpManager,
    MAX_INVENTORY,
    TARGET_NONE,
    TARGET_COLUMN,
    TARGET_ROW,
    TARGET_ANY_PIECE,
    TARGET_PIECE_PAIR,
    check_result,
)


# Colors
WHITE = (255, 255, 255)
GRAY = (150, 150, 160)
YELLOW = (255, 210, 60)
RED = (220, 40, 45)
GREEN = (60, 220, 120)
PANEL = (20, 24, 40, 200)

PANEL_WIDTH = 170
SLOT_HEIGHT = 46

NUMBER_KEYS = [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5]


class powerupMode(classicMode):
    def __init__(
            self,
            width,
            height,
            multiplayer=False,
            difficulty="easy",
            powerup_count=30,
            show_hidden=False,
            net=None,
            seats=None,

    ):
        # Let classicMode set up the board, renderer, AI, etc.
        super().__init__(width, height, multiplayer, difficulty, net, seats)
        self.powerup_count = powerup_count
        self.ruleset = "powerup"
        self.powerups = PowerUpManager(powerup_count)
        self.powerups.place_hidden()

        # When not None, the player is choosing a target:
        # {"slot": int, "powerup": PowerUp, "targets": list, "index": int}
        self.targeting = None

        self.show_hidden = show_hidden
        self.message = "Power-Up Mode! Find hidden power-ups."

        self.small_font = pygame.font.Font(None, 28)
        self.tiny_font = pygame.font.Font(None, 22)

    # MAIN LOOP

    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            self.handle_events()
            self.process_network()
            self.update_return_request()
            self.update_turn_timer(dt)
            self.update_results_timer(dt)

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

            self.renderer.draw(
                self.board,
                self.current_player,
                self.winner,
                self.turn_timer if (self.multiplayer or self.current_player == 1) else None,
            )
            self.draw_overlay(self.renderer.screen)
            self.draw_results_timer()
            self.draw_net_overlay()
            self.publish_state()

            pygame.display.flip()

    # INPUT
    def is_human_turn(self):
        if self.winner != 0:
            return False
        return self.multiplayer or self.current_player == 1

    def restart(self):
        self.__init__(
            self.width,
            self.height,
            multiplayer=self.multiplayer,
            difficulty=self.ai.difficulty if self.ai else "easy",
            powerup_count=self.powerup_count,
            net=self.net,
            seats=self.seats,
        )

    def handle_key(self, key):
        if key == pygame.K_r:
            self.restart()
            return
        if key == pygame.K_h:
            self.show_hidden = not self.show_hidden
            return

        # A phone owns this turn: the kiosk keyboard can't use its power-ups.
        if (
                key != pygame.K_ESCAPE
                and self.seats.get(self.current_player) == "phone"
                and not self.phone_input
        ):
            return

        if self.targeting is not None:
            self.handle_targeting_key(key)
            return

        if key in NUMBER_KEYS and self.is_human_turn():
            self.start_powerup(NUMBER_KEYS.index(key))
            return

        # Everything else (cursor, drop, Esc) works like Classic.
        super().handle_key(key)

    def handle_targeting_key(self, key):
        targets = self.targeting["targets"]

        if key in (pygame.K_RIGHT, pygame.K_d, pygame.K_UP, pygame.K_w):
            self.targeting["index"] = (self.targeting["index"] + 1) % len(targets)

        elif key in (pygame.K_LEFT, pygame.K_a, pygame.K_DOWN, pygame.K_s):
            self.targeting["index"] = (self.targeting["index"] - 1) % len(targets)

        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            self.confirm_target(targets[self.targeting["index"]])

        elif key in (pygame.K_BACKSPACE, pygame.K_ESCAPE):
            self.targeting = None
            self.message = "Power-up cancelled."

    def handle_mouse_click(self, mouse_x):
        if self.seats.get(self.current_player) == "phone":
            return

        if self.targeting is None:
            super().handle_mouse_click(mouse_x)
            return

        # While targeting, a click picks the closest target.
        mouse_y = pygame.mouse.get_pos()[1]
        targets = self.targeting["targets"]

        target_type = self.targeting["powerup"].target_type

        def distance(target):
            if target_type == TARGET_COLUMN:
                x, _ = self.cell_center(0, target)
                return abs(x - mouse_x)
            if target_type == TARGET_ROW:
                _, y = self.cell_center(target, 0)
                return abs(y - mouse_y)
            x, y = self.cell_center(*target)
            return (x - mouse_x) ** 2 + (y - mouse_y) ** 2

        closest = min(targets, key=distance)
        self.confirm_target(closest)

    # USING POWER-UPS

    def start_powerup(self, slot):
        player = self.current_player
        inventory = self.powerups.inventory[player]

        if slot >= len(inventory):
            self.message = f"No power-up in slot {slot + 1}."
            return

        if self.powerups.used_this_turn:
            self.message = "Only one power-up per turn."
            return

        powerup = inventory[slot]

        if not powerup.can_use(self.board, player, self.powerups):
            self.message = f"{powerup.name} can't be used right now."
            return

        if powerup.target_type == TARGET_NONE:
            self.finish_powerup(slot, None)
            return

        all_targets = powerup.valid_targets(self.board, player, self.powerups)

        if powerup.target_type == TARGET_PIECE_PAIR:
            # Step 1 of 2: pick one of your own pieces.
            targets = sorted({mine for mine, other in all_targets}, key=cell_order)
            prompt = "pick YOUR piece to swap"
        else:
            targets = sorted(all_targets, key=cell_order)
            prompt = "pick a target"

        self.targeting = {
            "slot": slot,
            "powerup": powerup,
            "targets": targets,
            "index": 0,
            "first": None,      # Piece Swap: your chosen piece
        }
        self.message = f"{powerup.name}: {prompt}, Enter to confirm, Backspace to cancel."

    def confirm_target(self, target):
        powerup = self.targeting["powerup"]

        # Piece Swap, step 1 done: now pick the opponent piece.
        if (
                powerup.target_type == TARGET_PIECE_PAIR
                and self.targeting["first"] is None
        ):
            all_targets = powerup.valid_targets(
                self.board, self.current_player, self.powerups
            )
            self.targeting["first"] = target
            self.targeting["targets"] = sorted(
                [other for mine, other in all_targets if mine == target],
                key=cell_order
            )
            self.targeting["index"] = 0
            self.message = "Piece Swap: now pick the OPPONENT piece."
            return

        if powerup.target_type == TARGET_PIECE_PAIR:
            target = (self.targeting["first"], target)

        self.finish_powerup(self.targeting["slot"], target)

    def finish_powerup(self, slot, target):
        player = self.current_player
        powerup = self.powerups.inventory[player][slot]
        self.targeting = None

        if not self.powerups.use(self.board, player, slot, target):
            self.message = f"{powerup.name} didn't work there."
            return

        self.message = f"Player {player} used {powerup.name}! Now drop a piece."

        if powerup.name == "Wild Piece":
            color = self.powerups.last_wild_color
            owner = "their own" if color == player else "the OPPONENT'S"
            self.message = f"Wild Piece landed as {owner} color! Now drop a piece."

        # A power-up can change many cells, so check the whole board.
        result = check_result(self.board, player)

        if result != 0:
            self.winner = result
        elif self.board.is_full():
            self.winner = 3

    # DROPPING PIECES
    def make_move(self, column):
        if self.targeting is not None:
            return

        if not self.is_human_turn():
            return

        self.drop_for(self.current_player, column)

    def make_ai_move(self):
        player = 2

        legal = self.powerups.legal_columns(self.board, player)

        if not legal:
            self.winner = 3
            return

        # First, decide whether a power-up would improve the AI's position.
        choice = self.ai.choose_powerup(
            self.board,
            self.powerups,
            player
        )

        if choice is not None:
            slot, target = choice
            powerup = self.powerups.inventory[player][slot]

            if self.powerups.use(
                    self.board,
                    player,
                    slot,
                    target
            ):
                self.message = f"AI used {powerup.name}!"

                # Power-ups can immediately create a winning condition.
                result = check_result(self.board, player)

                if result != 0:
                    self.winner = result
                    return

                if self.board.is_full():
                    self.winner = 3
                    return

        # Recalculate legal columns because a power-up may have changed
        # the board or blocked a column.
        legal = self.powerups.legal_columns(self.board, player)

        if not legal:
            self.winner = 3
            return

        # Make the normal piece drop.
        column = self.ai.choose_move(self.board, legal)

        if column is None:
            self.winner = 3
            return

        self.drop_for(player, column)
        get_sound("piece_place.mp3", True).play()

    def make_timeout_move(self, player):
        legal = self.powerups.legal_columns(self.board, player)
        if not legal:
            self.winner = 3
            return
        test_board = copy.deepcopy(self.board)
        if player == 1:
            for row in test_board.grid:
                for column, piece in enumerate(row):
                    if piece == 1:
                        row[column] = 2
                    elif piece == 2:
                        row[column] = 1
        column = self.ai.choose_move(test_board, legal) if self.ai else None
        if column is None:
            from game.AI import AIPlayer
            column = AIPlayer("normal").choose_move(test_board, legal)
        self.timeout_move_in_progress = True
        try:
            self.drop_for(player, column)
            self.message = f"Player {player} timed out. AI made the move. Next timeout loses."
        finally:
            self.timeout_move_in_progress = False

    def drop_for(self, player, column):
        """Drop a piece for player, collect a power-up, check the result."""
        if column not in self.powerups.legal_columns(self.board, player):
            if column == self.powerups.blocked[player]:
                self.message = "That column is blocked this turn!"
            return False

        row = self.board.drop_piece(column, player)

        if row is None:
            return False

        if not self.timeout_move_in_progress:
            self.missed_turns[player] = False
            if self.timeout_warning == player:
                self.timeout_warning = None
        if self.timeout_warning is None:
            self.message = ""
        found = self.powerups.collect(row, column, player)

        if found is not None:
            self.message = f"Player {player} found {found.name}!"
            get_sound("power-up.mp3", True).play()
        elif (row, column) in self.powerups.hidden:
            self.message = f"Player {player}'s inventory is full!"

        if self.board.check_win(row, column, player):
            self.winner = player
        elif self.board.is_full():
            self.winner = 3
        else:
            self.end_turn()

            if self.message == "":
                self.message = f"Player {self.current_player}'s turn."

        return True

    def end_turn(self):
        self.powerups.end_turn(self.current_player)
        self.current_player = 2 if self.current_player == 1 else 1
        self.powerups.start_turn(self.current_player)
        self.turn_timer = 30.0

    # PHONE CONTROLLER (extends Classic's handling)
    def handle_remote_command(self, seat, command):
        kind = command["type"]

        if kind in ("power", "cancel"):
            if self.winner == 0 and seat == self.current_player:
                if kind == "power":
                    self.press_from_phone(NUMBER_KEYS[command["slot"]])
                else:
                    self.press_from_phone(pygame.K_BACKSPACE)
            return

        # move / drop / rematch / quit. While targeting, move cycles the
        # targets and drop confirms, because handle_key routes them there.
        super().handle_remote_command(seat, command)

    def snapshot(self):
        data = super().snapshot()
        data["ruleset"] = "powerup"
        data["message"] = (
            f"Player {self.timeout_warning} timed out. AI made the move. Next timeout loses."
            if self.timeout_warning is not None else self.message
        )
        data["timeout_warning"] = self.timeout_warning
        data["max_inventory"] = MAX_INVENTORY

        inventory = {}
        for player in (1, 2):
            usable = []
            if player == self.current_player and self.winner == 0:
                usable = self.powerups.usable_slots(self.board, player)

            inventory[str(player)] = [
                {
                    "name": powerup.name,
                    "slug": powerup.name.lower().replace(" ", "_"),
                    "description": powerup.description,
                    "usable": slot in usable,
                }
                for slot, powerup in enumerate(self.powerups.inventory[player])
            ]

        data["inventory"] = inventory
        data["targeting"] = (
            {"name": self.targeting["powerup"].name}
            if self.targeting is not None
            else None
        )
        return data

    # DRAWING
    def cell_center(self, row, column):
        """Pixel center of a board cell, using the renderer's layout numbers."""
        x = self.renderer.piece_start_x + column * self.renderer.piece_spacing_x
        y = self.renderer.piece_start_y - (ROWS - 1 - row) * self.renderer.piece_spacing_y

        return round(x), round(y)

    def draw_overlay(self, screen):
        if self.show_hidden:
            self.draw_hidden_cells(screen)

        self.draw_blocked_column(screen)

        if self.targeting is not None:
            self.draw_targets(screen)

        self.draw_inventory(screen, 1, 10)
        self.draw_inventory(screen, 2, screen.get_width() - PANEL_WIDTH - 10)
        self.draw_message(screen)

    def draw_hidden_cells(self, screen):
        for (row, column), powerup in self.powerups.hidden.items():
            x, y = self.cell_center(row, column)
            pygame.draw.circle(screen, GREEN, (x, y), 10, 3)

    def draw_blocked_column(self, screen):
        if self.winner != 0:
            return

        column = self.powerups.blocked[self.current_player]

        if column is None:
            return

        x, top = self.cell_center(0, column)
        _, bottom = self.cell_center(ROWS - 1, column)
        half = self.renderer.piece_spacing_x / 2

        shade = pygame.Surface((int(half * 2), int(bottom - top + self.renderer.piece_spacing_y)), pygame.SRCALPHA)
        shade.fill((220, 40, 45, 90))
        screen.blit(shade, (x - half, top - self.renderer.piece_spacing_y / 2))

        label = self.small_font.render("BLOCKED", True, WHITE)
        screen.blit(label, label.get_rect(center=(x, top - self.renderer.piece_spacing_y / 2 - 14)))

    def draw_targets(self, screen):
        powerup = self.targeting["powerup"]
        targets = self.targeting["targets"]
        chosen = targets[self.targeting["index"]]

        if powerup.target_type == TARGET_COLUMN:
            x, top = self.cell_center(0, chosen)
            _, bottom = self.cell_center(ROWS - 1, chosen)
            half = self.renderer.piece_spacing_x / 2
            rect = pygame.Rect(x - half, top - self.renderer.piece_spacing_y / 2,
                               half * 2, bottom - top + self.renderer.piece_spacing_y)
            pygame.draw.rect(screen, YELLOW, rect, 5, border_radius=10)
            return

        if powerup.target_type == TARGET_ROW:
            left, y = self.cell_center(chosen, 0)
            right, _ = self.cell_center(chosen, COLUMNS - 1)
            half_w = self.renderer.piece_spacing_x / 2
            half_h = self.renderer.piece_spacing_y / 2
            rect = pygame.Rect(left - half_w, y - half_h,
                               right - left + half_w * 2, half_h * 2)
            pygame.draw.rect(screen, YELLOW, rect, 5, border_radius=10)
            return

        radius = int(self.renderer.piece_spacing_x * 0.42)

        for target in targets:
            pygame.draw.circle(screen, GRAY, self.cell_center(*target), radius, 2)

        # Piece Swap: keep showing the piece you already picked.
        if self.targeting["first"] is not None:
            pygame.draw.circle(screen, GREEN, self.cell_center(*self.targeting["first"]), radius, 6)

        # Bomb: outline the 3x3 blast area.
        if powerup.target_type == TARGET_ANY_PIECE:
            x, y = self.cell_center(*chosen)
            rect = pygame.Rect(0, 0, self.renderer.piece_spacing_x * 3, self.renderer.piece_spacing_y * 3)
            rect.center = (x, y)
            pygame.draw.rect(screen, RED, rect, 4, border_radius=10)

        pygame.draw.circle(screen, YELLOW, self.cell_center(*chosen), radius, 6)

    def draw_inventory(self, screen, player, x):
        active = player == self.current_player and self.winner == 0
        y = 110
        height = 50 + MAX_INVENTORY * SLOT_HEIGHT

        panel = pygame.Surface((PANEL_WIDTH, height), pygame.SRCALPHA)
        panel.fill(PANEL)
        screen.blit(panel, (x, y))

        border = YELLOW if active else GRAY
        pygame.draw.rect(screen, border, (x, y, PANEL_WIDTH, height), 3, border_radius=8)

        color = RED if player == 1 else YELLOW
        title = self.small_font.render(f"Player {player}", True, color)
        screen.blit(title, (x + 12, y + 12))

        inventory = self.powerups.inventory[player]
        usable = self.powerups.usable_slots(self.board, player) if active else []

        for slot in range(MAX_INVENTORY):
            slot_y = y + 45 + slot * SLOT_HEIGHT
            box = pygame.Rect(x + 10, slot_y, PANEL_WIDTH - 20, SLOT_HEIGHT - 8)
            pygame.draw.rect(screen, (45, 50, 70), box, border_radius=6)

            if slot < len(inventory):
                text_color = WHITE if slot in usable else GRAY
                label = f"{slot + 1}. {inventory[slot].name}"
            else:
                text_color = (90, 95, 110)
                label = f"{slot + 1}. -"

            text = self.tiny_font.render(label, True, text_color)
            screen.blit(text, text.get_rect(midleft=(box.x + 8, box.centery)))

    def draw_message(self, screen):
        message = (
            f"Player {self.timeout_warning} timed out. AI made the move. Next timeout loses."
            if self.timeout_warning is not None else self.message
        )
        text = self.small_font.render(message, True, WHITE)
        # Sits between the cursor piece and the top of the board.
        rect = text.get_rect(center=(screen.get_width() // 2, 128))
        background = rect.inflate(20, 10)

        panel = pygame.Surface(background.size, pygame.SRCALPHA)
        panel.fill(PANEL)
        screen.blit(panel, background)
        screen.blit(text, rect)


def cell_order(target):
    """Sort targets left-to-right (and bottom-to-top within a column)
    so the arrow keys move through them in a natural order."""
    if isinstance(target, int):
        return target
    row, column = target
    return (column, -row)


# Run this file directly to test Power-Up Mode on its own.
if __name__ == "__main__":
    pygame.init()
    two_players = "two" in sys.argv[1:]
    mode = powerupMode(R.WIDTH, R.HEIGHT, multiplayer=two_players)
    mode.run()
    pygame.quit()
