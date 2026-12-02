import os
import pygame
import sys
from game import renderer
from game.classic import classicMode
from game.input import to_action
from game import renderer as R
from game.renderer import Renderer
from game.powerup_mode import powerupMode
from game.AI import AIPlayer
from game.powerups import check_result


FPS = 60
BOARD_SCALE = 0.8   # the demo board is 20% smaller than a real game's
TITLE_MAX_SIZE = 72
MOVE_DELAY = 0.73
RESTART_DELAY = 2.0
CONTRIBUTOR_SCREEN_DURATION = 8.0


class AttractMode:
    def __init__(self, width, height, net=None):

        self.width = width           
        self.height = height
        self.net = net

        self.clock = pygame.time.Clock()
        self.renderer = Renderer(width, height)
        self.draw_title(self.renderer.screen, self.renderer)
       
        self.ai_one = AIPlayer(difficulty="impossible")
        self.ai_two = AIPlayer(difficulty="impossible")

        self.current_player = 1
        self.winner = 0
        self.running = True

        self.ruleset = "classic"

        self.move_timer = 0
        self.restart_timer = 0
        self.contributor_screen = False
        self.contributor_timer = 0

        self.load_contributor_images()
        self.start_classic_game()

    def start_classic_game(self):
        self.game = classicMode(
            self.width,
            self.height,
            multiplayer=True
        )

        self.game.current_player = 1
        self.game.winner = 0
        self.game.renderer = self.renderer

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
        self.game.renderer = self.renderer

        self.ruleset = "powerup"

    def run(self):
        while self.running:
            delta_time = self.clock.tick(FPS) / 1000

            self.handle_events()
            self.process_network()

            if self.contributor_screen:
                self.contributor_timer += delta_time
                if self.contributor_timer >= CONTRIBUTOR_SCREEN_DURATION:
                    self.contributor_screen = False
                    self.contributor_timer = 0
                    self.reset_game()
            elif self.game.winner == 0:
                self.move_timer += delta_time

                if self.move_timer >= MOVE_DELAY:
                    self.make_ai_move()
                    self.move_timer = 0

            else:
                self.restart_timer += delta_time
                if self.restart_timer >= RESTART_DELAY:
                    self.contributor_screen = True
                    self.contributor_timer = 0

            if self.contributor_screen:
                self.draw_contributor_screen(self.game.renderer.screen)
            else:
                self.draw_scene()

                if self.ruleset == "powerup":
                    self.game.draw_overlay(self.game.renderer.screen)

                self.draw_phone_panel()

            pygame.display.flip()

        return

    def draw_scene(self):
        """Title on top, AI vs AI game below it (this is the start screen)."""
        renderer = self.game.renderer
        screen = renderer.screen

        screen.blit(renderer.background, (R.BACKGROUND_X, R.BACKGROUND_Y))
        renderer.draw_pieces(self.game.board)
        renderer.draw_drop_anim(self.game.board)
        screen.blit(renderer.board_image, (renderer.board_x, renderer.board_y))
        
        renderer.draw_cursor(self.game.current_player, self.game.winner)
        renderer.draw_win_anim(self.game.board, self.game.winner)

        self.draw_title(screen, renderer)

    def load_contributor_images(self):
        asset_dir = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "assets"
        )

        self.contributor_images = []
        for filename in (
                "person1.png",
                "person2.png",
                "person3.png",
                "person4.png",
        ):
            path = os.path.join(asset_dir, filename)
            image = pygame.image.load(path).convert_alpha() if os.path.exists(path) else None
            self.contributor_images.append(image)
        from game.states import load_font


        qr_path = os.path.join(asset_dir, "githubqr.png")
        self.github_qr = (
            pygame.image.load(qr_path).convert_alpha()
            if os.path.exists(qr_path) else None
        )

    def draw_contributor_screen(self, screen):
        screen.blit(self.renderer.background, (R.BACKGROUND_X, R.BACKGROUND_Y))

        width, height = screen.get_size()
        portrait_size = min(125, int(height * 0.18))
        positions = (
            (20, 20),
            (width - portrait_size - 20, 20),
            (20, height - portrait_size - 20),
            (width - portrait_size - 20, height - portrait_size - 20),
        )

        for image, position in zip(self.contributor_images, positions):
            if image is None:
                continue

            scaled = self.scale_to_fit(image, portrait_size, portrait_size)
            rect = scaled.get_rect(center=(
                position[0] + portrait_size // 2,
                position[1] + portrait_size // 2,
            ))
            screen.blit(scaled, rect)

        if self.github_qr is not None:
            qr_size = min(150, int(height * 0.22))
            qr = self.scale_to_fit(self.github_qr, qr_size, qr_size)
            qr_rect = qr.get_rect(center=(width // 2, height - qr_size // 2 - 12))
            screen.blit(qr, qr_rect)

            from game.states import load_font

            github_font = load_font(24)
            github_text = github_font.render("GITHUB", True, (255, 255, 255))
            github_rect = github_text.get_rect(
                center=(width // 2, qr_rect.top - 18)
            )
            screen.blit(github_text, github_rect)

        self.draw_leaderboards(screen)

    @staticmethod
    def scale_to_fit(image, max_width, max_height):
        image_width, image_height = image.get_size()
        scale = min(max_width / image_width, max_height / image_height)
        size = (
            max(1, round(image_width * scale)),
            max(1, round(image_height * scale)),
        )
        return pygame.transform.smoothscale(image, size)

    def draw_leaderboards(self, screen):
        from game.leaderboard import load_leaderboard
        from game.states import load_font

        title_font = load_font(23)
        label_font = load_font(16)
        row_font = load_font(17)
        panel_width = min(300, int(self.width * 0.27))
        panel_top = int(self.height * 0.22)
        panel_height = min(300, self.height - panel_top - 25)
        panels = (
            ("classic", "CLASSIC MODE", int(self.width * 0.16)),
            ("powerup", "POWER-UP MODE", self.width - panel_width - int(self.width * 0.16)),
        )

        for ruleset, title, x in panels:
            panel = pygame.Surface((panel_width, panel_height), pygame.SRCALPHA)
            panel.fill((20, 24, 40, 220))
            screen.blit(panel, (x, panel_top))
            pygame.draw.rect(screen, (95, 105, 125), (x, panel_top, panel_width, panel_height), 2, border_radius=8)

            heading = title_font.render(title, True, (255, 220, 50))
            screen.blit(heading, heading.get_rect(center=(x + panel_width // 2, panel_top + 25)))

            label = label_font.render("NUMBER OF WINS", True, (220, 220, 230))
            screen.blit(label, label.get_rect(center=(x + panel_width // 2, panel_top + 55)))

            entries = load_leaderboard(ruleset)
            for index in range(10):
                y = panel_top + 80 + index * 21
                if y + 22 > panel_top + panel_height:
                    break
                if index < len(entries):
                    name, wins = entries[index]
                    value = f"{index + 1}. {name.upper()}"
                    wins_text = str(wins)
                else:
                    value = f"{index + 1}. ---"
                    wins_text = "0"
                name_image = row_font.render(value, True, (255, 255, 255))
                wins_image = row_font.render(wins_text, True, (255, 220, 50))
                screen.blit(name_image, (x + 15, y))
                screen.blit(wins_image, wins_image.get_rect(topright=(x + panel_width - 15, y)))

    def draw_title(self, screen, renderer):
        from game.states import draw_colored_title, load_font

        # The cursor piece floats above the board; keep the title above it.
        cursor_half = renderer.player1_image.get_height() * R.CURSOR_SCALE / 2
        cursor_top = (
            renderer.piece_start_y
            - R.ROWS * renderer.piece_spacing_y
            - renderer.cursor_y_offset
            - cursor_half
        )
        band = max(0, cursor_top - 8)

        # Largest font (up to TITLE_MAX_SIZE) whose line height fits the band.
        size = TITLE_MAX_SIZE
        font = load_font(size)
        while size > 20 and font.get_height() > band:
            size -= 2
            font = load_font(size)

        top = max(4, int((band - font.get_height()) / 2))
        draw_colored_title(screen, font, top)

    def process_network(self):
        """A phone connecting (or tapping "open menu") leaves the demo."""
        if self.net is None:
            return

        self.net.publish({"phase": "idle"})

        for event in self.net.poll():
            if event[0] == "connect" or (
                    event[0] == "cmd" and event[2]["type"] == "wake"
            ):
                self.running = False  # ModeState then opens the setup menu

    def draw_phone_panel(self):
        if self.net is None:
            return

        from game.join_panel import draw_join_panel, draw_connected_badge

        screen = self.game.renderer.screen
        if self.net.connected_seats():
            draw_connected_badge(screen)
        else:
            draw_join_panel(screen, self.net, "Use your phone\nas the controller")

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            elif event.type == pygame.MOUSEBUTTONDOWN:
                # Touch/click opens the menu. The old "touch anywhere to
                # start" screen is gone, so this is the kiosk-only way in.
                self.running = False

            elif event.type == pygame.JOYBUTTONDOWN or (
                    event.type == pygame.KEYDOWN
                    and to_action(event) == "select"
            ):
                self.running = False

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
            column = ai.choose_move(self.game.board, player=player)

            if column is None:
                self.game.winner = 3
                return

            row = self.game.board.drop_piece(column, player)

            
            self.game.renderer.trigger_drop_anim(player, column, row)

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