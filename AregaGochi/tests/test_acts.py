import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

import pygame
from aregagochi.ui.desktop_scene import DesktopScene, STATE_DRAG
from aregagochi.ui.visit_player import VisitPlayer
from aregagochi.core.catalog import WARDROBE
from aregagochi.ui.actor import gear


class StageTests(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        self.screen = pygame.display.set_mode((800, 480))
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.scene = DesktopScene(save_dir=Path(tmp.name))
        self.scene._mouse_pos = lambda: (-1000, -1000)
        self.player = VisitPlayer(self.scene, 14)
        self.d = self.player.director
        self.d.rng.seed(1)

    def pose(self, kind, beat, frac):
        self.d.start(kind, 14)
        self.player.update(0.01)
        for i in range(beat):
            self.player.update(self.d.beats[i][1])
        self.player.update(self.d.beats[beat][1] * frac)
        self.player.draw(self.screen)

    def test_files_keep_captions_separate_on_small_displays(self):
        for size in ((480, 320), (640, 360), (1280, 720)):
            self.screen = pygame.display.set_mode(size)
            for scale in (1, 3, 8):
                self.scene.set_pixel_k(scale)
                for side in (-1, 1):
                    self.pose("files", 1, .14)
                    self.scene.x = size[0] * (.23 if side > 0 else .77)
                    self.player.draw(self.screen)
                    rects = self.scene.mischief_stage.file_rects
                    self.assertEqual(len(rects), 4)
                    self.assertTrue(self.scene.bubble.visible)
                    for i, rect in enumerate(rects):
                        self.assertTrue(self.screen.get_rect().contains(rect))
                        self.assertFalse(rect.colliderect(self.scene.bubble.rect))
                        self.assertFalse(rect.colliderect(self.scene.stage_rect))
                        self.assertEqual(rect.collidelist(rects[:i]), -1)

    def test_job_roles_have_three_scripts_and_respect_the_cast_limit(self):
        from unittest.mock import patch
        from aregagochi.ui import jobs
        for n in range(121, 141):
            choices = set()
            for _ in range(3):
                self.d.start(str(n), 14)
                choices.add(self.d.script)
            self.assertEqual(len(choices), 3, n)
        for n, cap in ((122, 1), (125, 2), (128, 2)):
            for limit in (0, 1, 4):
                self.d.settings["clones"] = limit
                with patch.object(jobs, "draw_actor", wraps=jobs.draw_actor) as actor:
                    self.pose(str(n), 3, .67)
                    self.assertEqual(actor.call_count, 1 + min(cap, limit))

    def test_skateboard_drag_follows_picture(self):
        self.pose("045", 1, 0.7)
        hit = self.scene.stage_rect
        self.assertGreater(abs(hit.centerx - self.scene.x), 200)
        self.assertFalse(self.scene._on_mouse_down(self.scene._pet_rect().center))
        self.assertTrue(self.scene._on_mouse_down(hit.center))
        self.assertEqual(self.scene.state, STATE_DRAG)
        self.assertEqual(self.scene.x, hit.centerx)
        self.player.draw(self.screen)
        self.assertIsNone(self.scene.stage_rect)

    def test_helmet_stays_on_during_press_drag_and_drop(self):
        self.pose("helmet", 1, .3)
        s = self.scene
        hit = s.stage_rect.center
        self.assertEqual(s.stage_pose[0], "helmet")
        s._on_mouse_down(hit)
        with patch("aregagochi.ui.actor.gear", wraps=gear) as draw_gear:
            self.player.draw(self.screen)
            draw_gear.assert_called_with("helmet", 0)
            draw_gear.reset_mock()
            drop = hit[0]+25, hit[1]-30
            s._drag_move(drop)
            self.player.draw(self.screen)
            draw_gear.assert_called_with("helmet", 0)
            draw_gear.reset_mock()
            s._on_mouse_up(drop)
            self.player.draw(self.screen)
            draw_gear.assert_called_with("helmet", 0)
            self.assertIsNone(s.pending_pet)

    def test_watch_is_silent_at_edge(self):
        self.pose("watch", 1, 0.6)
        self.assertFalse(self.scene.bubble.visible)
        hit = self.scene.stage_rect
        self.assertTrue(hit.left < 0 or hit.right > 800)

    def test_wardrobe_and_instruments_have_pixels(self):
        for key in (set(WARDROBE) | {"game", "sax", "detective"}) - {"auto"}:
            self.assertTrue(gear(key, 0).get_bounding_rect().width, key)

    def test_crowd_catches_hero(self):
        self.pose("mob", 3, 0.6)
        self.assertEqual(self.scene.stage_rect.width, 0)
        self.assertTrue(pygame.surfarray.array2d(self.screen).any())

    def test_timing_not_padded_to_a_minute(self):
        self.d.start("045", 14)
        self.assertLess(sum(t for _, t in self.d.beats), 30)

    def test_airborne_actor_is_draggable_and_clear_of_caption(self):
        for kind in ("022", "023", "028"):
            with self.subTest(kind=kind):
                self.pose(kind, 1, 0.26)
                hit = self.scene.stage_rect
                self.assertTrue(self.screen.get_rect().contains(hit))
                self.assertFalse(self.scene.bubble.rect.colliderect(hit))
                if kind != "028":
                    self.assertLess(hit.bottom, self.scene.floor_y())
        self.pose("023", 1, 0.25)
        hit = self.scene.stage_rect
        self.assertTrue(self.scene._on_mouse_down(hit.center))
        self.assertEqual(self.scene.state, STATE_DRAG)
        self.assertEqual(self.scene.x, hit.centerx)

    def test_portal_halves_are_separate_drag_targets(self):
        self.pose("027", 1, 0.8)
        a, b = self.scene.stage_rect, self.scene.other_half
        self.assertFalse(a.colliderect(b))
        self.assertFalse(self.scene._on_mouse_down(((a.centerx + b.centerx) // 2, a.centery)))
        self.assertTrue(self.scene._on_mouse_down(b.center))
        self.assertEqual(self.scene.x, b.centerx)
        self.assertIsNone(self.scene.other_half)

    def test_portal_crossing_keeps_clip_and_clears_second_target(self):
        clip = self.screen.get_rect().inflate(-8, -8)
        self.screen.set_clip(clip)
        self.pose("027", 1, 0.8)
        self.assertEqual(self.screen.get_clip(), clip)
        self.assertIsNotNone(self.scene.other_half)
        self.player.update(self.d.beats[1][1])
        self.player.update(self.d.beats[2][1])
        self.player.draw(self.screen)
        self.assertIsNone(self.scene.other_half)
        self.assertGreater(abs(self.scene.stage_rect.centerx - self.player.home), 300)
        self.pose("025", 3, 0.55)
        self.assertEqual(self.screen.get_clip(), clip)
        self.assertTrue(clip.colliderect(self.scene.stage_rect))

    def test_vehicle_driver_travels_and_returns_without_phase_jump(self):
        for n in range(45, 49):
            self.pose(f"{n:03}", 1, 0.98)
            hit = self.scene.stage_rect
            self.assertGreater(abs(hit.centerx - self.player.home), 365)
            self.assertFalse(hit.colliderect(self.scene.bubble.rect))
            self.player.update(self.d.beats[1][1])
            self.player.draw(self.screen)
            self.assertLess(abs(hit.centerx - self.scene.stage_rect.centerx), 3)
            self.player.update(self.d.beats[2][1])
            self.player.update(self.d.beats[3][1] * 0.96)
            self.player.draw(self.screen)
            self.assertLess(abs(self.scene.stage_rect.centerx - self.player.home), 3)
            self.assertEqual(self.screen.get_clip(), self.screen.get_rect())

    def test_acrobat_contacts_floor_and_can_be_caught(self):
        for kind in ("041", "042", "043", "049"):
            self.pose(kind, 3, 0.14)
            hit = self.scene.stage_rect
            self.assertEqual(hit.bottom, self.scene.floor_y())
            self.assertFalse(hit.colliderect(self.scene.bubble.rect))
            if kind in ("042", "043"):
                self.assertGreater(hit.width, hit.height)
        self.pose("041", 1, 0.60)
        hit = self.scene.stage_rect
        self.assertLess(hit.bottom, self.scene.floor_y() - 90)
        self.assertTrue(self.scene._on_mouse_down(hit.center))
        self.assertEqual(self.scene.x, hit.centerx)

    def test_trampoline_jumps_grow(self):
        levels = []
        for t in (0.27, 0.77):
            self.pose("044", 1, t)
            levels.append(self.scene.stage_rect.bottom)
        self.assertGreater(levels[0] - levels[1], 35)

    def test_fast_silhouette_matches_pygame_even_with_faint_pixels(self):
        from aregagochi.ui.actor import silhouette
        from unittest.mock import patch

        img = pygame.Surface((113, 91), pygame.SRCALPHA)
        self.assertEqual(silhouette(img), img.get_bounding_rect())
        img.set_at((0, 60), (10, 22, 41, 1))
        img.set_at((65, 12), (30, 80, 210, 255))
        for angle in range(-180, 181, 13):
            pose = pygame.transform.rotate(img, angle)
            self.assertEqual(silhouette(pose), pose.get_bounding_rect())
            self.assertFalse(pose.get_locked())
        with patch.object(pygame.surfarray, "pixels_alpha", side_effect=ValueError):
            self.assertEqual(silhouette(img), img.get_bounding_rect())

    def test_ceiling_caption_and_recovery(self):
        self.pose("052", 1, 0.57)
        s = self.scene
        self.assertLess(s.stage_rect.bottom, s.bubble.rect.top)
        self.assertTrue(self.screen.get_rect().contains(s.bubble.rect))
        self.player.update(self.d.beats[1][1])
        self.player.update(self.d.beats[2][1])
        self.player.update(0.31)
        self.player.draw(self.screen)
        self.assertLess(s.bubble.rect.bottom, s.stage_rect.top)
        self.assertEqual(s.stage_rect.bottom, s.floor_y())

    def test_gravity_effects_stay_inside_stage(self):
        for key in ("050", "051", "052", "053"):
            self.pose(key, 1, 0.01)
            for index in (1, 2, 3):
                for _ in range(20):
                    self.player.draw(self.screen)
                    self.assertTrue(self.screen.get_rect().contains(self.scene.stage_rect), key)
                    if self.scene.bubble.visible:
                        self.assertFalse(self.scene.bubble.rect.colliderect(self.scene.stage_rect), key)
                    self.player.update(self.d.beats[index][1] / 20)

    def test_shy_peek_retreats_only_with_cursor_enabled(self):
        self.pose("watch", 1, 0.21)
        self.player.shy = True
        side = self.player.side
        initial = self.scene.stage_rect.centerx
        self.scene._mouse_pos = lambda: (4 if side > 0 else 795, 270)
        self.player.update(0.3)
        self.player.draw(self.screen)
        self.assertGreater((initial - self.scene.stage_rect.centerx) * side, 22)
        self.assertFalse(self.scene.bubble.visible)
        self.d.settings["cursor"] = False
        self.player.update(0.01)
        self.assertEqual(self.player.glance, 0)

    def test_jury_respects_clone_limit(self):
        from unittest.mock import patch
        from aregagochi.ui import audience

        for count in range(3):
            self.d.settings["clones"] = count
            with patch.object(audience, "draw_actor", wraps=audience.draw_actor) as actor:
                self.pose("159", 3, 0.48)
                self.assertEqual(sum(bool(c.kwargs.get("clone")) for c in actor.call_args_list), count)
                self.assertTrue(self.screen.get_rect().contains(self.scene.stage_rect))

    def test_gym_and_disasters_keep_actor_and_text_separate(self):
        for kind in map(str, range(54, 61)):
            key = kind.zfill(3)
            self.pose(key, 1, 0.02)
            for index in (1, 2, 3):
                for _ in range(12):
                    self.player.draw(self.screen)
                    hit = self.scene.stage_rect
                    self.assertTrue(self.screen.get_rect().contains(hit), (key, index, hit))
                    if self.scene.bubble.visible:
                        self.assertFalse(self.scene.bubble.rect.colliderect(hit), key)
                    self.player.update(self.d.beats[index][1] / 12)

    def test_shrinking_actor_has_matching_drag_target(self):
        self.pose("060", 3, 0.28)
        hit = self.scene.stage_rect
        self.assertLess(hit.height, self.scene.current_height() / 2)
        self.assertTrue(self.scene._on_mouse_down(hit.center))

    def test_shadow_is_an_effect_and_not_an_extra_hit_target(self):
        self.pose("054", 1, 0.1)
        hit = self.scene.stage_rect
        partner = (hit.centerx + self.player.side * 210, hit.centery)
        self.assertFalse(self.scene._on_mouse_down(partner))

    def test_ensemble_respects_cast_limit_and_has_only_one_lead(self):
        from unittest.mock import patch
        from aregagochi.ui import company

        for n in range(78, 84):
            for limit in (0, 1, 4):
                self.d.settings["clones"] = limit
                with patch.object(company, "draw_actor", wraps=company.draw_actor) as actor:
                    self.pose(f"{n:03}", 3, 0.41)
                    roles = [c.kwargs.get("clone", False) for c in actor.call_args_list]
                    self.assertEqual(roles.count(True), limit)
                    self.assertEqual(roles.count(False), 1)
                    self.assertFalse(self.scene.bubble.rect.colliderect(self.scene.stage_rect))

    def test_all_company_shows_respect_disabled_or_small_cast(self):
        from unittest.mock import patch
        from aregagochi.ui import ensemble, pageants

        for n in (*range(67, 78), *range(84, 91)):
            module = ensemble if n < 78 else pageants
            for limit in (0, 1, 3):
                self.d.settings["clones"] = limit
                with patch.object(module, "draw_actor", wraps=module.draw_actor) as actor:
                    self.pose(f"{n:03}", 3, 0.18)
                    roles = [c.kwargs.get("clone", False) for c in actor.call_args_list]
                    self.assertLessEqual(roles.count(True), limit, n)
                    self.assertEqual(roles.count(False), 1, n)

    def test_sofa_supports_reclining_actor_and_drag_tracks_new_pose(self):
        self.pose("093", 3, 0.55)
        hit = self.scene.stage_rect
        h = min(self.scene.current_height(), 800 * 0.21, 480 * 0.37)
        self.assertEqual(hit.bottom, round(self.scene.floor_y() - h * 14 / 52))
        self.assertGreater(hit.width, hit.height)
        self.assertTrue(self.scene._on_mouse_down(hit.center))
        self.assertEqual(self.scene.state, STATE_DRAG)

    def test_television_keeps_hit_on_viewer(self):
        self.pose("092", 3, 0.52)
        self.assertAlmostEqual(self.scene.stage_rect.centerx, self.scene.x, delta=1)
        self.assertEqual(self.scene.stage_rect.bottom, self.scene.floor_y())

    def test_prop_acts_obey_cast_limit(self):
        from unittest.mock import patch
        from aregagochi.ui import errands, stagecraft

        for key, module, maximum in [("105", stagecraft, 1), ("109", stagecraft, 3),
                                      ("114", errands, 1)]:
            for limit in (0, 1, 4):
                self.d.settings["clones"] = limit
                with patch.object(module, "draw_actor", wraps=module.draw_actor) as actor:
                    self.pose(key, 3, 0.24)
                    roles = [call.kwargs.get("clone", False) for call in actor.call_args_list]
                    self.assertEqual(roles.count(True), min(limit, maximum), key)
                    self.assertEqual(roles.count(False), 1, key)

    def test_lens_handle_reaches_hand_on_both_sides(self):
        from aregagochi.ui.props import Prop
        from aregagochi.ui.stagecraft import measure

        for side in (-1, 1):
            for pause in (0, 0.5, 1):
                self.screen.fill("black")
                p = Prop(self.screen, 400, 400, side, 156)
                measure(p, 110, 1, pause, 0)
                # The shortest shaft meets the rim at 0.29 * 29 = 8.41 units.
                for offset in range(5, 9):
                    point = p.point(13 + offset, 17 + offset)
                    self.assertNotEqual(self.screen.get_at(point)[:3], (0, 0, 0))

    def test_every_dedicated_number_is_present_and_draggable(self):
        from aregagochi.ui.visit_player import STAGED
        from aregagochi.core.catalog import EVENTS

        for n in STAGED:
            key = f"{n:03}"
            self.assertIn(key, EVENTS)
            self.pose(key, 1, 0.57)
            self.assertTrue(self.scene.stage_rect, key)
            self.assertTrue(self.screen.get_rect().colliderect(self.scene.stage_rect), key)

    def test_tap_midair_does_not_drop_the_acrobat_or_leave_hearts(self):
        self.pose("041", 1, 0.58)
        s = self.scene
        hit = s.stage_rect.copy()
        self.assertTrue(s._on_mouse_down(hit.center))
        self.assertTrue(s._on_mouse_up(hit.center))
        with patch("time.monotonic", return_value=s.pending_pet[0]):
            s.resolve_tap()
        self.assertEqual(s.pet_streak, 1)
        self.assertTrue(s.particles)
        self.assertTrue(all(abs(p[1] - hit.top) <= 21 for p in s.particles))
        elapsed = self.d.elapsed
        self.player.update(0.04)
        self.assertGreater(self.d.elapsed, elapsed)
        self.player.draw(self.screen)
        self.assertIsNotNone(s.stage_rect)
        self.player.update(1.5)
        self.assertFalse(s.particles)

    def test_tapping_watcher_keeps_silence(self):
        self.pose("watch", 1, 0.4)
        hit = self.scene.stage_rect.clip(self.screen.get_rect())
        self.scene._on_mouse_down(hit.center)
        self.scene._on_mouse_up(hit.center)
        with patch("time.monotonic", return_value=self.scene.pending_pet[0]):
            self.scene.resolve_tap()
        self.assertFalse(self.scene.bubble.visible)

    def test_action_between_lines_uses_full_frame_rate(self):
        self.pose("052", 2, 0.5)
        self.assertFalse(self.player.low_motion())
        self.pose("joke", 1, 0.3)
        self.assertTrue(self.player.low_motion())
        self.scene.state = STATE_DRAG
        self.assertFalse(self.player.low_motion())
