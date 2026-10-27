import pygame
import pygame_gui

pygame.init()

# Create the game window
window_size = (800, 600)
screen = pygame.display.set_mode(window_size)
pygame.display.set_caption("Connect More")

# Create the GUI manager
manager = pygame_gui.UIManager(window_size)

# Create the Play button
button = pygame_gui.elements.UIButton(
    relative_rect=pygame.Rect(300, 200, 200, 60),
    text="PLAY",
    manager=manager
)

clock = pygame.time.Clock()
running = True

while running:
    time_delta = clock.tick(60) / 1000.0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        # Send events to pygame_gui
        manager.process_events(event)

        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == button:
                print("Play button pressed!")

        # Update the GUI after processing events
    manager.update(time_delta)

    screen.fill((30, 40, 60))
    manager.draw_ui(screen)
    pygame.display.flip()

pygame.quit()