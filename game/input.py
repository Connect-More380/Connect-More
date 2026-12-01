import pygame

def to_action(event):
    """Translate raw pygame events into menu actions."""
    if event.type == pygame.KEYDOWN:
        if event.key in (pygame.K_UP, pygame.K_w):
            return "up"
        if event.key in (pygame.K_DOWN, pygame.K_s):

            return "down"
        if event.key in (pygame.K_LEFT, pygame.K_a):

            return "left"
        if event.key in (pygame.K_RIGHT, pygame.K_d):

            return "right"
        if event.key in (pygame.K_RETURN, pygame.K_SPACE):

            return "select"
        if event.key == pygame.K_ESCAPE:
            return "back"

    elif event.type == pygame.JOYHATMOTION:
        x, y = event.value
        if y == 1:
            return "up"
        if y == -1:
            return "down"
        if x == -1:
            return "left"
        if x == 1:
            return "right"

    elif event.type == pygame.JOYBUTTONDOWN:
        # Controller button numbering can vary; verify on Batocera hardware.
        if event.button == 0:
            return "select"
        if event.button == 1:
            return "back"

    return None
