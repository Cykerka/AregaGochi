"""Crop a software overlay without scanning every pixel in Python."""


def visible_bounds(surface):
    import numpy as np
    import pygame

    # pixels2d is a zero-copy view; exclude the unused/opaque alpha channel.
    channels = surface.get_masks()
    rgb_mask = channels[0] | channels[1] | channels[2]
    pixels = pygame.surfarray.pixels2d(surface)
    # Reduce contiguous rows first. Mask the small reductions, never duplicate
    # a whole 4K framebuffer just to decide which pixels to upload.
    ys = np.flatnonzero(np.bitwise_or.reduce(pixels, axis=0) & rgb_mask)
    if not len(ys):
        return pygame.Rect(0, 0, 0, 0)
    occupied = pixels[:, ys[0]:ys[-1]+1]
    xs = np.flatnonzero(np.bitwise_or.reduce(occupied, axis=1) & rgb_mask)
    del occupied, pixels
    return pygame.Rect(int(xs[0]), int(ys[0]),
                       int(xs[-1] - xs[0] + 1), int(ys[-1] - ys[0] + 1))
