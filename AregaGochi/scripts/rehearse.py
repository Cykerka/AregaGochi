"""Render the repertoire against a temporary save without opening a desktop window."""

import argparse
import os
import random
import sys
import tempfile
from pathlib import Path

os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", PYGAME_HIDE_SUPPORT_PROMPT="1")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pygame
from aregagochi.core.visits import NAMES
from aregagochi.ui.desktop_scene import DesktopScene
from aregagochi.ui.visit_player import STAGED, STAGED_ALIASES, VisitPlayer

CHECK_GEOMETRY = [f"{n:03}" for n in sorted(STAGED)] + list(STAGED_ALIASES)
SIZES = [(640, 360), (1280, 720), (1920, 1080)]


def rehearse(folder, size, geometry):
    surface = pygame.display.set_mode(size)
    scene = DesktopScene(save_dir=folder)
    scene._mouse_pos = lambda: (-100, -100)
    player = VisitPlayer(scene, 14)
    d = player.director
    d.rng.seed(5)
    count = 0
    for scale in (1, 3, 8) if geometry else (3,):
        scene.set_pixel_k(scale)
        for key in CHECK_GEOMETRY if geometry else dict.fromkeys(NAMES):
            for seed in (1, 5) if geometry else (None,):
                if seed is not None:
                    d.rng.seed(seed)
                d.start(key, 14)
                player.mark = None
                player.update(0.001)
                if geometry:
                    # Choosing a script can consume a different number of random draws.
                    side = -1 if seed == 1 else 1
                    if player.side != side:
                        player.home = size[0] - player.home
                        scene.x = size[0] - scene.x
                        player.side = scene.facing = side
                for i, (phase, span) in enumerate(d.beats):
                    for step in (0.11,) * 9 if geometry else (0.01, 0.49, 0.47):
                        context = (key, size, scale, seed, i, phase, round(d.elapsed, 3))
                        if d.index != i:
                            raise RuntimeError("Lost cue", context)
                        player.update(step * span)
                        player.draw(surface)
                        count += 1
                        if surface.get_clip() != surface.get_rect():
                            raise RuntimeError("Leaked clip", context)
                        if geometry and phase not in ("enter", "exit"):
                            hit = scene.stage_rect
                            if not hit or not surface.get_rect().contains(hit):
                                raise RuntimeError("Off stage", context, hit)
                            if scene.bubble.visible and scene.bubble.rect.colliderect(hit):
                                raise RuntimeError(
                                    "Caption hides actor", context, hit, scene.bubble.rect
                                )
                    player.update(span * (0.02 if geometry else 0.04))
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--geometry",
        action="store_true",
        help="Sample both entrances and multiple sizes of staged actors.",
    )
    args = parser.parse_args()
    random.seed(9)
    pygame.init()
    try:
        sizes = (
            [(480, 320), (640, 360), (800, 480), (1366, 768), (1920, 1080)] if args.geometry else SIZES
        )
        with tempfile.TemporaryDirectory() as directory:
            for size in sizes:
                print(size, rehearse(Path(directory), size, args.geometry), flush=True)
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
