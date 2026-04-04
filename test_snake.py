import unittest
import types
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

pygame = types.SimpleNamespace(
    K_UP=273,
    K_DOWN=274,
    K_f=102,
    K_g=103,
    K_LEFT=276,
    K_RIGHT=275,
    K_SPACE=32,
    K_h=104,
    K_i=105,
    K_j=106,
    K_k=107,
    K_l=108,
    K_p=112,
    K_r=114,
)
sys.modules.setdefault("pygame", pygame)

from snake import (
    BONUS_FOOD_LIFETIME,
    BONUS_FOOD_SCORE_INTERVAL,
    GRID_HEIGHT,
    GRID_WIDTH,
    ROCK_SCORE_INTERVAL,
    advance,
    consume_queued_direction,
    current_fps,
    hits_rock,
    hits_self,
    load_best_score,
    maybe_add_rock,
    maybe_spawn_bonus_food,
    normalize_best_score,
    next_pause_state,
    next_direction,
    next_hint_visibility,
    next_grid_visibility,
    queue_direction,
    random_food_position,
    reset_game,
    save_best_score,
    next_turbo_mode,
    should_restart,
    tick_bonus_food,
    update_best_score,
)


class NextDirectionTests(unittest.TestCase):
    def test_disallows_immediate_reverse(self):
        cases = [
            ((0, -1), pygame.K_DOWN, (0, -1)),
            ((0, 1), pygame.K_UP, (0, 1)),
            ((1, 0), pygame.K_LEFT, (1, 0)),
            ((-1, 0), pygame.K_RIGHT, (-1, 0)),
        ]

        for current_direction, key, expected in cases:
            with self.subTest(current_direction=current_direction, key=key):
                self.assertEqual(next_direction(current_direction, key), expected)

    def test_allows_perpendicular_turns(self):
        cases = [
            ((1, 0), pygame.K_DOWN, (0, 1)),
            ((1, 0), pygame.K_UP, (0, -1)),
            ((0, -1), pygame.K_LEFT, (-1, 0)),
            ((0, -1), pygame.K_RIGHT, (1, 0)),
            ((1, 0), pygame.K_k, (0, -1)),
            ((0, -1), pygame.K_h, (-1, 0)),
            ((-1, 0), pygame.K_j, (0, 1)),
            ((0, 1), pygame.K_l, (1, 0)),
        ]

        for current_direction, key, expected in cases:
            with self.subTest(current_direction=current_direction, key=key):
                self.assertEqual(next_direction(current_direction, key), expected)

    def test_ignores_non_arrow_keys(self):
        self.assertEqual(next_direction((1, 0), -1), (1, 0))


class AdvanceTests(unittest.TestCase):
    def test_moves_without_wrapping_by_default(self):
        self.assertEqual(advance((GRID_WIDTH - 1, 5), (1, 0)), (GRID_WIDTH, 5))

    def test_moves_left_without_wrapping_by_default(self):
        self.assertEqual(advance((0, 5), (-1, 0)), (-1, 5))

    def test_wraps_horizontally_when_enabled(self):
        self.assertEqual(advance((GRID_WIDTH - 1, 5), (1, 0), wrap_walls=True), (0, 5))

    def test_wraps_vertically_when_enabled(self):
        self.assertEqual(advance((3, 0), (0, -1), wrap_walls=True), (3, GRID_HEIGHT - 1))


class QueueDirectionTests(unittest.TestCase):
    def test_queues_valid_turns_in_order(self):
        queued = queue_direction((1, 0), [], pygame.K_UP)
        queued = queue_direction((1, 0), queued, pygame.K_LEFT)
        self.assertEqual(queued, [(0, -1), (-1, 0)])

    def test_ignores_reverse_and_duplicate_turns(self):
        queued = queue_direction((1, 0), [], pygame.K_LEFT)
        self.assertEqual(queued, [])

        queued = queue_direction((1, 0), [], pygame.K_UP)
        self.assertEqual(queue_direction((1, 0), queued, pygame.K_UP), [(0, -1)])

    def test_limits_queue_to_latest_two_turns(self):
        queued = queue_direction((1, 0), [], pygame.K_UP)
        queued = queue_direction((1, 0), queued, pygame.K_LEFT)
        queued = queue_direction((1, 0), queued, pygame.K_DOWN)
        self.assertEqual(queued, [(-1, 0), (0, 1)])


class ConsumeQueuedDirectionTests(unittest.TestCase):
    def test_consumes_oldest_queued_turn(self):
        direction, queued = consume_queued_direction((1, 0), [(0, -1), (-1, 0)])
        self.assertEqual(direction, (0, -1))
        self.assertEqual(queued, [(-1, 0)])

    def test_keeps_direction_when_queue_is_empty(self):
        direction, queued = consume_queued_direction((1, 0), [])
        self.assertEqual(direction, (1, 0))
        self.assertEqual(queued, [])


class PauseStateTests(unittest.TestCase):
    def test_toggles_pause_for_pause_keys(self):
        self.assertTrue(next_pause_state(False, pygame.K_p))
        self.assertFalse(next_pause_state(True, pygame.K_SPACE))

    def test_ignores_non_pause_keys(self):
        self.assertFalse(next_pause_state(False, pygame.K_RIGHT))

    def test_does_not_toggle_while_game_over(self):
        self.assertFalse(next_pause_state(False, pygame.K_p, game_over=True))


class RestartTests(unittest.TestCase):
    def test_only_restart_key_triggers_restart(self):
        self.assertTrue(should_restart(pygame.K_r))
        self.assertFalse(should_restart(pygame.K_p))


class HintVisibilityTests(unittest.TestCase):
    def test_toggles_hint_visibility_for_i_key(self):
        self.assertFalse(next_hint_visibility(True, pygame.K_i))
        self.assertTrue(next_hint_visibility(False, pygame.K_i))

    def test_ignores_other_keys(self):
        self.assertTrue(next_hint_visibility(True, pygame.K_p))


class GridVisibilityTests(unittest.TestCase):
    def test_toggles_grid_visibility_for_g_key(self):
        self.assertTrue(next_grid_visibility(False, pygame.K_g))
        self.assertFalse(next_grid_visibility(True, pygame.K_g))

    def test_ignores_other_keys(self):
        self.assertFalse(next_grid_visibility(False, pygame.K_p))


class TurboModeTests(unittest.TestCase):
    def test_toggles_turbo_mode_for_f_key(self):
        self.assertTrue(next_turbo_mode(False, pygame.K_f))
        self.assertFalse(next_turbo_mode(True, pygame.K_f))

    def test_ignores_other_keys(self):
        self.assertTrue(next_turbo_mode(True, pygame.K_p))


class CurrentFpsTests(unittest.TestCase):
    def test_keeps_base_speed_before_threshold(self):
        self.assertEqual(current_fps(0), 10)
        self.assertEqual(current_fps(4), 10)

    def test_increases_every_five_points(self):
        self.assertEqual(current_fps(5), 11)
        self.assertEqual(current_fps(14), 12)

    def test_caps_bonus_speed(self):
        self.assertEqual(current_fps(99), 18)

    def test_adds_turbo_speed_bonus(self):
        self.assertEqual(current_fps(0, turbo_mode=True), 13)
        self.assertEqual(current_fps(20, turbo_mode=True), 17)


class RandomFoodPositionTests(unittest.TestCase):
    def test_retries_until_position_is_not_on_snake(self):
        snake = [(1, 1), (2, 1)]

        with mock.patch("snake.random.randint", side_effect=[1, 1, 4, 3]):
            self.assertEqual(random_food_position(snake), (4, 3))


class ResetGameTests(unittest.TestCase):
    def test_returns_starting_state(self):
        with mock.patch("snake.random_food_position", return_value=(4, 3)):
            (
                snake,
                direction,
                queued_directions,
                food,
                bonus_food,
                bonus_timer,
                next_bonus_score,
                rocks,
                next_rock_score,
                score,
                game_over,
            ) = reset_game()

        self.assertEqual(
            snake,
            [
                (GRID_WIDTH // 2, GRID_HEIGHT // 2),
                (GRID_WIDTH // 2 - 1, GRID_HEIGHT // 2),
                (GRID_WIDTH // 2 - 2, GRID_HEIGHT // 2),
            ],
        )
        self.assertEqual(direction, (1, 0))
        self.assertEqual(queued_directions, [])
        self.assertEqual(food, (4, 3))
        self.assertIsNone(bonus_food)
        self.assertEqual(bonus_timer, 0)
        self.assertEqual(next_bonus_score, BONUS_FOOD_SCORE_INTERVAL)
        self.assertEqual(rocks, [])
        self.assertEqual(next_rock_score, ROCK_SCORE_INTERVAL)
        self.assertEqual(score, 0)
        self.assertFalse(game_over)


class BonusFoodTests(unittest.TestCase):
    def test_spawns_bonus_food_at_score_milestone(self):
        snake = [(5, 5), (4, 5)]

        with mock.patch("snake.random_free_position", return_value=(8, 3)):
            bonus_food, bonus_timer, next_bonus_score = maybe_spawn_bonus_food(
                BONUS_FOOD_SCORE_INTERVAL,
                snake,
                (1, 1),
                None,
                BONUS_FOOD_SCORE_INTERVAL,
                rocks=[(7, 7)],
            )

        self.assertEqual(bonus_food, (8, 3))
        self.assertEqual(bonus_timer, BONUS_FOOD_LIFETIME)
        self.assertEqual(next_bonus_score, BONUS_FOOD_SCORE_INTERVAL * 2)

    def test_does_not_spawn_bonus_before_milestone(self):
        bonus_food, bonus_timer, next_bonus_score = maybe_spawn_bonus_food(
            BONUS_FOOD_SCORE_INTERVAL - 1,
            [(5, 5)],
            (1, 1),
            None,
            BONUS_FOOD_SCORE_INTERVAL,
        )

        self.assertIsNone(bonus_food)
        self.assertEqual(bonus_timer, 0)
        self.assertEqual(next_bonus_score, BONUS_FOOD_SCORE_INTERVAL)

    def test_bonus_timer_counts_down_and_expires(self):
        self.assertEqual(tick_bonus_food((3, 4), 2), ((3, 4), 1))
        self.assertEqual(tick_bonus_food((3, 4), 1), (None, 0))
        self.assertEqual(tick_bonus_food(None, 0), (None, 0))


class SelfCollisionTests(unittest.TestCase):
    def test_allows_moving_into_tail_when_not_growing(self):
        snake = [(3, 2), (3, 3), (2, 3), (2, 2)]
        self.assertFalse(hits_self(snake, (2, 2), grows=False))

    def test_blocks_moving_into_tail_when_growing(self):
        snake = [(3, 2), (3, 3), (2, 3), (2, 2)]
        self.assertTrue(hits_self(snake, (2, 2), grows=True))


class RockTests(unittest.TestCase):
    def test_adds_rock_at_score_milestone(self):
        snake = [(5, 5), (4, 5)]

        with mock.patch("snake.random_free_position", return_value=(9, 4)):
            rocks, next_rock_score = maybe_add_rock(
                ROCK_SCORE_INTERVAL,
                snake,
                (1, 1),
                None,
                [],
                ROCK_SCORE_INTERVAL,
            )

        self.assertEqual(rocks, [(9, 4)])
        self.assertEqual(next_rock_score, ROCK_SCORE_INTERVAL * 2)

    def test_does_not_add_rock_before_milestone(self):
        rocks, next_rock_score = maybe_add_rock(
            ROCK_SCORE_INTERVAL - 1,
            [(5, 5)],
            (1, 1),
            None,
            [],
            ROCK_SCORE_INTERVAL,
        )

        self.assertEqual(rocks, [])
        self.assertEqual(next_rock_score, ROCK_SCORE_INTERVAL)

    def test_detects_rock_collision(self):
        self.assertTrue(hits_rock([(3, 4), (5, 5)], (3, 4)))
        self.assertFalse(hits_rock([(3, 4), (5, 5)], (4, 4)))


class BestScorePersistenceTests(unittest.TestCase):
    def test_normalize_best_score_keeps_non_negative_integers(self):
        self.assertEqual(normalize_best_score(0), 0)
        self.assertEqual(normalize_best_score(12), 12)

    def test_normalize_best_score_rejects_invalid_values(self):
        for value in (-1, None, "7", 2.5, True, False):
            with self.subTest(value=value):
                self.assertEqual(normalize_best_score(value), 0)

    def test_load_best_score_defaults_to_zero_when_missing(self):
        with TemporaryDirectory() as tmpdir:
            score_file = Path(tmpdir) / "best_score.json"
            self.assertEqual(load_best_score(score_file), 0)

    def test_load_best_score_defaults_to_zero_for_invalid_payload_value(self):
        with TemporaryDirectory() as tmpdir:
            score_file = Path(tmpdir) / "best_score.json"
            score_file.write_text('{"best_score": true}')
            self.assertEqual(load_best_score(score_file), 0)

    def test_save_and_load_best_score_round_trip(self):
        with TemporaryDirectory() as tmpdir:
            score_file = Path(tmpdir) / "best_score.json"
            save_best_score(12, score_file)
            self.assertEqual(load_best_score(score_file), 12)

    def test_update_best_score_only_persists_improvements(self):
        with TemporaryDirectory() as tmpdir:
            score_file = Path(tmpdir) / "best_score.json"
            save_best_score(9, score_file)

            self.assertEqual(update_best_score(9, 6, score_file), 9)
            self.assertEqual(load_best_score(score_file), 9)

            self.assertEqual(update_best_score(9, 14, score_file), 14)
            self.assertEqual(load_best_score(score_file), 14)


if __name__ == "__main__":
    unittest.main()
