from game.states import TitleScreenState
from game.setup_state import SetupState
from game.attract_mode import AttractMode
from game.classic import classicMode
from game.powerup_mode import powerupMode


class ModeState:
    """Adapter for a game mode that owns its own run loop."""

    def __init__(self, app, mode_name):
        self.app = app
        self.mode_name = mode_name
        self.game = None

    def enter(self, **kwargs):
        settings = self.app.game_settings
        # Which seats are controlled by phones (decided by the setup menu).
        seats = settings.get("seats") or {1: "kiosk", 2: "kiosk"}

        if self.mode_name == "attract":
            # Attract mode controls its own AI-vs-AI gameplay.
            self.game = AttractMode(
                self.app.width,
                self.app.height,
                net=self.app.net,
            )

        elif self.mode_name == "classic":
            self.game = classicMode(
                self.app.width,
                self.app.height,
                multiplayer=settings.get("mode") == "local",
                difficulty=settings.get("difficulty", "normal"),
                net=self.app.net if "phone" in seats.values() else None,
                seats=seats,
            )

        elif self.mode_name == "powerup":
            self.game = powerupMode(
                self.app.width,
                self.app.height,
                multiplayer=settings.get("mode") == "local",
                difficulty=settings.get("difficulty", "normal"),
                powerup_count=settings.get("slider", 30),
                net=self.app.net if "phone" in seats.values() else None,
                seats=seats,
            )

    def handle_event(self, event):
        # Existing game modes handle their own events in run().
        pass

    def update(self, dt):
        pass

    def draw(self, screen):
        pass

    def run(self):
        if self.game is None:
            return

        try:
            self.game.run()
        finally:
            # Tell phones the game is over and clear the seat assignment.
            if self.app.net is not None:
                self.app.net.publish({"phase": "idle"})
            self.app.game_settings.pop("seats", None)

            # Return to the appropriate screen when the mode exits. A phone
            # player pressing MENU after game over goes straight to setup.
            if self.app.running:
                if self.mode_name == "attract":
                    self.app.gameStateManager.set_state("setup")
                else:
                    self.app.gameStateManager.set_state(
                        getattr(self.game, "exit_to", "attract")
                    )


class GameStateManager:
    """Manages the title, attract demo, setup menu, and game modes."""

    def __init__(self, app, initial_state="attract"):
        self.app = app

        self.states = {
            "title": TitleScreenState(app),
            "attract": ModeState(app, "attract"),
            "setup": SetupState(app),
            "classic": ModeState(app, "classic"),
            "powerup": ModeState(app, "powerup"),
        }

        self.current_state_name = initial_state
        self.current_state = self.states[initial_state]
        self.current_state.enter()

    def get_state(self):
        return self.current_state_name

    def set_state(self, state_name, **kwargs):
        if state_name not in self.states:
            raise ValueError(f"Unknown game state: {state_name}")

        if state_name == self.current_state_name:
            return

        self.current_state_name = state_name
        self.current_state = self.states[state_name]
        self.current_state.enter(**kwargs)

    def handle_event(self, event):
        self.current_state.handle_event(event)

    def update(self, dt):
        self.current_state.update(dt)

    def draw(self, screen):
        self.current_state.draw(screen)

    def run_current_mode(self):
        if self.current_state_name in (
                "attract",
                "classic",
                "powerup",
        ):
            self.current_state.run()