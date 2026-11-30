"""Crop a software overlay without scanning every pixel in Python."""


def visible_bounds(surface):
    import numpy as np
    import pygame

    # pixels2d is a zero-copy view; exclude the unused/opaque alpha channel.
    channels = surface.get_masks()
    rgb_mask = channels[0] | channels[1] | channels[2]
    pixels = pygame.surfarray.pixels2d(surface)
    colored = pixels & rgb_mask
    del pixels  # unlock the surface before creating a subsurface
    xs = np.flatnonzero(colored.any(axis=1))
    if not len(xs):
        return pygame.Rect(0, 0, 0, 0)
    ys = np.flatnonzero(colored.any(axis=0))
    return pygame.Rect(int(xs[0]), int(ys[0]),
                       int(xs[-1] - xs[0] + 1), int(ys[-1] - ys[0] + 1))
