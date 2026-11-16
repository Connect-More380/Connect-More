import random
import pygame
import array

pygame.mixer.init()

def create_pitch_variation(sound, pitch):
    samples = array.array("h", sound.get_raw())

    new_length = int(len(samples) / pitch)
    new_samples = array.array("h")

    for i in range(new_length):
        new_samples.append(samples[int(i * pitch)])

    return pygame.mixer.Sound(buffer=new_samples)


def get_sound(sound_name, randomize_pitch=False):
    sound = pygame.mixer.Sound(f"assets/sounds/{sound_name}")

    sound.set_volume(0.5)

    if randomize_pitch:
        pitch = random.choice((0.90, 0.95, 1.0, 1.05, 1.10))
        sound = create_pitch_variation(sound, pitch)

    return sound
