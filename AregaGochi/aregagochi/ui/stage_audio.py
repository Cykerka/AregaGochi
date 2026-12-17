"""A short offline stage cue, generated once per mixer format."""
from array import array
import math
from functools import lru_cache
import pygame

@lru_cache(maxsize=3)
def tone(spec):
    rate,fmt,channels=spec
    if fmt!=-16:return None
    samples=array("h")
    length=int(rate*.14)
    for i in range(length):
        value=round(4500*(1-i/length)**2*math.sin(2*math.pi*520*i/rate))
        samples.extend([value]*channels)
    return pygame.mixer.Sound(buffer=samples)


def cue(volume):
    if not volume or not pygame.mixer:
        return
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        spec = pygame.mixer.get_init()
        if spec:
            sound = tone(spec)
            if sound:
                sound.set_volume(volume)
                sound.play()
    except (NotImplementedError, pygame.error):
        # Optional SDL_mixer may be missing or the device may have gone away.
        return
