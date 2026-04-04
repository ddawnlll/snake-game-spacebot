import json
import math
import random
import sys
from pathlib import Path

import pygame


# Configuration
WINDOW_WIDTH = 640
WINDOW_HEIGHT = 480
CELL_SIZE = 20
GRID_WIDTH = WINDOW_WIDTH // CELL_SIZE
GRID_HEIGHT = WINDOW_HEIGHT // CELL_SIZE
FPS = 10
MAX_BONUS_FPS = 8
BONUS_FOOD_SCORE_INTERVAL = 5
BONUS_FOOD_LIFETIME = 50
BONUS_FOOD_POINTS = 3
ROCK_SCORE_INTERVAL = 4
BEST_SCORE_FILE = Path(__file__).with_name("best_score.json")

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 200, 0)
DARK_GREEN = (0, 120, 0)
RED = (220, 30, 30)
SAND = (242, 214, 168)
AMBER = (236, 174, 73)
CHARCOAL = (25, 29, 33)
SLATE = (44, 51, 59)
MOSS = (116, 153, 77)
SAGE = (165, 197, 118)
CREAM = (247, 240, 225)
SKY = (109, 168, 155)
SKY_HAZE = (214, 231, 210)
GOLD = (251, 206, 112)
BLUSH = (246, 153, 126)
BARK = (56, 40, 31)

KEY_TO_DIRECTION = {
    pygame.K_UP: (0, -1),
    pygame.K_DOWN: (0, 1),
    pygame.K_LEFT: (-1, 0),
    pygame.K_RIGHT: (1, 0),
    pygame.K_k: (0, -1),
    pygame.K_j: (0, 1),
    pygame.K_h: (-1, 0),
    pygame.K_l: (1, 0),
}

PAUSE_KEYS = {pygame.K_p, pygame.K_SPACE}
RESTART_KEYS = {pygame.K_r}
HINT_KEYS = {pygame.K_i}
GRID_KEYS = {pygame.K_g}
TURBO_KEYS = {pygame.K_f}


def random_free_position(occupied_positions):
    """Return a random grid position that is not occupied."""
    while True:
        pos = (random.randint(0, GRID_WIDTH - 1), random.randint(0, GRID_HEIGHT - 1))
        if pos not in occupied_positions:
            return pos


def random_food_position(snake):
    """Return a random grid position that is not occupied by the snake."""
    return random_free_position(snake)


def draw_text(surface, text, font, color, x, y, center=False):
    img = font.render(text, True, color)
    rect = img.get_rect()
    if center:
        rect.center = (x, y)
    else:
        rect.topleft = (x, y)
    surface.blit(img, rect)


def draw_playfield(surface, tick, show_grid=False):
    stripe_height = 6
    for top in range(0, WINDOW_HEIGHT, stripe_height):
        blend = top / WINDOW_HEIGHT
        color = (
            int(SKY[0] * (1 - blend) + CHARCOAL[0] * blend),
            int(SKY[1] * (1 - blend) + SLATE[1] * blend),
            int(SKY[2] * (1 - blend) + CHARCOAL[2] * blend),
        )
        pygame.draw.rect(surface, color, (0, top, WINDOW_WIDTH, stripe_height))

    pulse = 8 * math.sin(tick / 18)
    pygame.draw.circle(surface, GOLD, (WINDOW_WIDTH - 84, 76), 44 + int(pulse))
    pygame.draw.circle(surface, SKY_HAZE, (90, 86), 30)
    pygame.draw.circle(surface, SKY_HAZE, (118, 74), 22)
    pygame.draw.circle(surface, SKY_HAZE, (144, 88), 28)

    for y in range(GRID_HEIGHT):
        for x in range(GRID_WIDTH):
            tile_color = CHARCOAL if (x + y) % 2 == 0 else SLATE
            rect = pygame.Rect(x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            pygame.draw.rect(surface, tile_color, rect)

            glow = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
            glow.fill((255, 255, 255, 6 if (x + y) % 2 == 0 else 2))
            surface.blit(glow, rect.topleft)

    if show_grid:
        grid_overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        for x in range(0, WINDOW_WIDTH, CELL_SIZE):
            pygame.draw.line(grid_overlay, (247, 240, 225, 32), (x, 0), (x, WINDOW_HEIGHT), width=1)
        for y in range(0, WINDOW_HEIGHT, CELL_SIZE):
            pygame.draw.line(grid_overlay, (247, 240, 225, 32), (0, y), (WINDOW_WIDTH, y), width=1)
        surface.blit(grid_overlay, (0, 0))

    vignette = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    pygame.draw.rect(vignette, (18, 20, 22, 60), vignette.get_rect(), width=18, border_radius=24)
    surface.blit(vignette, (0, 0))


def draw_panel(surface, rect, color, border_color):
    pygame.draw.rect(surface, color, rect, border_radius=12)
    pygame.draw.rect(surface, border_color, rect, width=2, border_radius=12)


def draw_badge(surface, rect, label, value, small_font, value_font, border_color):
    draw_panel(surface, rect, (30, 35, 36), border_color)
    draw_text(surface, label, small_font, SAND, rect.x + 12, rect.y + 8)
    draw_text(surface, value, value_font, CREAM, rect.x + 12, rect.y + 24)


def draw_food(surface, food, tick):
    fx, fy = food
    pulse = 1 + 0.12 * math.sin(tick / 10)
    inset = max(1, int(2 - pulse))
    size = CELL_SIZE - inset * 2
    base_rect = pygame.Rect(fx * CELL_SIZE + inset, fy * CELL_SIZE + inset, size, size)
    pygame.draw.ellipse(surface, RED, base_rect)
    shadow_rect = base_rect.move(1, 2)
    pygame.draw.ellipse(surface, BARK, shadow_rect, width=1)
    shine_rect = pygame.Rect(base_rect.x + 4, base_rect.y + 3, 5, 5)
    pygame.draw.ellipse(surface, SAND, shine_rect)
    leaf = [(base_rect.centerx, base_rect.y), (base_rect.centerx + 5, base_rect.y - 3), (base_rect.centerx + 2, base_rect.y + 4)]
    pygame.draw.polygon(surface, SAGE, leaf)


def draw_bonus_food(surface, food, tick):
    fx, fy = food
    pulse = 1 + 0.18 * math.sin(tick / 6)
    inset = max(1, int(3 - pulse))
    size = CELL_SIZE - inset * 2
    base_rect = pygame.Rect(fx * CELL_SIZE + inset, fy * CELL_SIZE + inset, size, size)
    pygame.draw.ellipse(surface, GOLD, base_rect)
    pygame.draw.ellipse(surface, AMBER, base_rect, width=2)
    shine_rect = pygame.Rect(base_rect.x + 3, base_rect.y + 3, 6, 6)
    pygame.draw.ellipse(surface, CREAM, shine_rect)


def draw_rock(surface, rock, tick):
    rx, ry = rock
    wobble = int(2 * math.sin((tick + rx * 5 + ry * 3) / 16))
    base_rect = pygame.Rect(rx * CELL_SIZE + 3, ry * CELL_SIZE + 4 + wobble, CELL_SIZE - 6, CELL_SIZE - 8)
    pygame.draw.ellipse(surface, BARK, base_rect)
    pygame.draw.ellipse(surface, SAND, base_rect.inflate(-8, -8))
    pygame.draw.ellipse(surface, CREAM, pygame.Rect(base_rect.x + 4, base_rect.y + 3, 5, 4))


def draw_snake(surface, snake, direction, tick):
    for i, (sx, sy) in enumerate(snake):
        rect = pygame.Rect(sx * CELL_SIZE + 1, sy * CELL_SIZE + 1, CELL_SIZE - 2, CELL_SIZE - 2)
        color = MOSS if i == 0 else SAGE
        pygame.draw.rect(surface, color, rect, border_radius=6)

        inset_amount = -10 if i == 0 and tick % 24 < 12 else -8
        inset = rect.inflate(inset_amount, inset_amount)
        pygame.draw.rect(surface, CREAM if i == 0 else SAND, inset, border_radius=4)

        if i == 0:
            if direction in ((1, 0), (-1, 0)):
                eye_y = rect.y + 5
                offsets = (5, rect.width - 9)
                pupils = [(rect.x + offset, eye_y) for offset in offsets]
            else:
                eye_x = rect.x + 5
                offsets = (5, rect.height - 9)
                pupils = [(eye_x, rect.y + offset) for offset in offsets]

            for eye_x, eye_y in pupils:
                pygame.draw.circle(surface, WHITE, (eye_x, eye_y), 2)
                pygame.draw.circle(surface, BLACK, (eye_x, eye_y), 1)

            tongue_tip = (rect.centerx + direction[0] * 8, rect.centery + direction[1] * 8)
            tongue_left = (tongue_tip[0] + direction[1] * 2, tongue_tip[1] + direction[0] * 2)
            tongue_right = (tongue_tip[0] - direction[1] * 2, tongue_tip[1] - direction[0] * 2)
            pygame.draw.line(surface, BLUSH, rect.center, tongue_tip, width=1)
            pygame.draw.line(surface, BLUSH, tongue_tip, tongue_left, width=1)
            pygame.draw.line(surface, BLUSH, tongue_tip, tongue_right, width=1)


def draw_hud(surface, font, small_font, score, best_score, wrap_walls, show_hints, show_grid, turbo_mode, bonus_timer, rock_count):
    title_rect = pygame.Rect(12, 12, 210, 52)
    score_rect = pygame.Rect(236, 12, 120, 52)
    best_rect = pygame.Rect(368, 12, 120, 52)
    speed_rect = pygame.Rect(500, 12, 128, 52)
    wrap_rect = pygame.Rect(12, WINDOW_HEIGHT - 92, 152, 34)
    hint_toggle_rect = pygame.Rect(176, WINDOW_HEIGHT - 92, 136, 34)
    grid_rect = pygame.Rect(324, WINDOW_HEIGHT - 92, 136, 34)
    bonus_rect = pygame.Rect(472, WINDOW_HEIGHT - 92, 156, 34)
    hint_rect = pygame.Rect(12, WINDOW_HEIGHT - 46, 390, 34)

    draw_panel(surface, title_rect, (30, 35, 36), AMBER)
    draw_badge(surface, score_rect, "Harvest", str(score), small_font, font, AMBER)
    draw_badge(surface, best_rect, "Best", str(best_score), small_font, font, SAND)
    draw_badge(surface, speed_rect, "Pace", f"{current_fps(score, turbo_mode=turbo_mode)} fps", small_font, small_font, SAND)
    draw_panel(surface, wrap_rect, (30, 35, 36), SAND)
    draw_panel(surface, hint_toggle_rect, (30, 35, 36), SAND)
    draw_panel(surface, grid_rect, (30, 35, 36), SAND)
    draw_panel(surface, bonus_rect, (30, 35, 36), GOLD if bonus_timer else SAND)

    draw_text(surface, "Garden Snake", small_font, CREAM, title_rect.x + 12, title_rect.y + 9)
    turbo_label = "On" if turbo_mode else "Off"
    draw_text(surface, f"Harvest run  |  Stones {rock_count}  |  Turbo {turbo_label}", small_font, SAND, title_rect.x + 12, title_rect.y + 28)

    wrap_label = "Walls: Wrap" if wrap_walls else "Walls: Solid"
    draw_text(surface, wrap_label, small_font, CREAM, wrap_rect.x + 14, wrap_rect.y + 8)

    hint_label = "Hints: On" if show_hints else "Hints: Off"
    draw_text(surface, hint_label, small_font, CREAM, hint_toggle_rect.x + 14, hint_toggle_rect.y + 8)

    grid_label = "Grid: On" if show_grid else "Grid: Off"
    draw_text(surface, grid_label, small_font, CREAM, grid_rect.x + 14, grid_rect.y + 8)

    bonus_label = f"Bonus: {bonus_timer}" if bonus_timer else "Bonus: --"
    draw_text(surface, bonus_label, small_font, CREAM, bonus_rect.x + 14, bonus_rect.y + 8)

    if show_hints:
        draw_panel(surface, hint_rect, (30, 35, 36), SAND)
        draw_text(surface, "R restart  |  W wall mode  |  G grid  |  F turbo  |  P pause  |  I tips", small_font, CREAM, hint_rect.x + 12, hint_rect.y + 8)


def draw_game_over(surface, font, small_font, score, best_score):
    overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    overlay.fill((10, 12, 14, 170))
    surface.blit(overlay, (0, 0))

    card = pygame.Rect(WINDOW_WIDTH // 2 - 170, WINDOW_HEIGHT // 2 - 80, 340, 160)
    draw_panel(surface, card, (31, 36, 38), AMBER)
    draw_text(surface, "Round Over", font, CREAM, WINDOW_WIDTH // 2, card.y + 36, center=True)
    draw_text(surface, f"Final harvest: {score}", small_font, SAND, WINDOW_WIDTH // 2, card.y + 70, center=True)
    draw_text(surface, f"Best this session: {best_score}", small_font, CREAM, WINDOW_WIDTH // 2, card.y + 94, center=True)
    draw_text(surface, "Press R to restart or Esc/Q to quit", small_font, CREAM, WINDOW_WIDTH // 2, card.y + 122, center=True)


def draw_pause_overlay(surface, font, small_font):
    overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    overlay.fill((10, 12, 14, 145))
    surface.blit(overlay, (0, 0))

    card = pygame.Rect(WINDOW_WIDTH // 2 - 150, WINDOW_HEIGHT // 2 - 58, 300, 116)
    draw_panel(surface, card, (31, 36, 38), SAND)
    draw_text(surface, "Paused", font, CREAM, WINDOW_WIDTH // 2, card.y + 34, center=True)
    draw_text(surface, "Press P or Space to continue", small_font, SAND, WINDOW_WIDTH // 2, card.y + 76, center=True)


def normalize_best_score(best_score):
    """Return a sanitized persisted best score value."""
    if type(best_score) is int and best_score >= 0:
        return best_score
    return 0


def load_best_score(score_file=BEST_SCORE_FILE):
    """Return the saved best score for this machine."""
    try:
        data = json.loads(score_file.read_text())
    except (FileNotFoundError, OSError, json.JSONDecodeError):
        return 0

    return normalize_best_score(data.get("best_score", 0))


def save_best_score(best_score, score_file=BEST_SCORE_FILE):
    """Persist the best score for future rounds."""
    try:
        score_file.write_text(json.dumps({"best_score": best_score}))
    except OSError:
        pass


def reset_game():
    center_x = GRID_WIDTH // 2
    center_y = GRID_HEIGHT // 2
    snake = [
        (center_x, center_y),
        (center_x - 1, center_y),
        (center_x - 2, center_y),
    ]
    direction = (1, 0)  # moving right
    queued_directions = []
    food = random_food_position(snake)
    bonus_food = None
    bonus_timer = 0
    next_bonus_score = BONUS_FOOD_SCORE_INTERVAL
    rocks = []
    next_rock_score = ROCK_SCORE_INTERVAL
    score = 0
    game_over = False
    return (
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
    )


def next_direction(current_direction, key):
    """Return the next direction for a movement key without allowing reversal."""
    next_move = KEY_TO_DIRECTION.get(key)
    if next_move is None:
        return current_direction

    opposite_direction = (-current_direction[0], -current_direction[1])
    if next_move == opposite_direction:
        return current_direction
    return next_move


def queue_direction(current_direction, queued_directions, key, max_queue_size=2):
    """Return an updated turn queue for a movement key."""
    next_move = KEY_TO_DIRECTION.get(key)
    if next_move is None:
        return queued_directions

    reference_direction = queued_directions[-1] if queued_directions else current_direction
    opposite_direction = (-reference_direction[0], -reference_direction[1])
    if next_move in (reference_direction, opposite_direction):
        return queued_directions

    if max_queue_size <= 0:
        return queued_directions

    return [*queued_directions[-(max_queue_size - 1) :], next_move]


def consume_queued_direction(current_direction, queued_directions):
    """Return the next active direction and the remaining turn queue."""
    if not queued_directions:
        return current_direction, queued_directions

    next_move = queued_directions[0]
    return next_move, queued_directions[1:]


def next_pause_state(paused, key, game_over=False):
    """Return the next pause state for a key press."""
    if game_over:
        return paused
    if key in PAUSE_KEYS:
        return not paused
    return paused


def should_restart(key):
    """Return whether the current round should restart."""
    return key in RESTART_KEYS


def next_hint_visibility(show_hints, key):
    """Return the next hint visibility state for a key press."""
    if key in HINT_KEYS:
        return not show_hints
    return show_hints


def next_grid_visibility(show_grid, key):
    """Return the next grid visibility state for a key press."""
    if key in GRID_KEYS:
        return not show_grid
    return show_grid


def next_turbo_mode(turbo_mode, key):
    if key in TURBO_KEYS:
        return not turbo_mode
    return turbo_mode


def advance(position, direction, wrap_walls=False):
    """Return the next grid position for a move."""
    x, y = position
    dx, dy = direction
    next_x = x + dx
    next_y = y + dy

    if wrap_walls:
        return next_x % GRID_WIDTH, next_y % GRID_HEIGHT

    return next_x, next_y


def current_fps(score, turbo_mode=False):
    """Return the current game speed based on score."""
    speed = FPS + min(score // 5, MAX_BONUS_FPS)
    if turbo_mode:
        speed += 3
    return speed


def maybe_spawn_bonus_food(score, snake, food, bonus_food, next_bonus_score, rocks=None):
    """Return bonus state after checking whether a milestone was reached."""
    if bonus_food is not None or score < next_bonus_score:
        return bonus_food, 0, next_bonus_score

    occupied = [*snake, *(rocks or []), food]
    return random_free_position(occupied), BONUS_FOOD_LIFETIME, next_bonus_score + BONUS_FOOD_SCORE_INTERVAL


def tick_bonus_food(bonus_food, bonus_timer):
    """Return bonus state after one frame passes."""
    if bonus_food is None:
        return None, 0

    next_timer = max(0, bonus_timer - 1)
    if next_timer == 0:
        return None, 0
    return bonus_food, next_timer


def hits_self(snake, new_head, grows=False):
    """Return whether the next move collides with the snake body."""
    body = snake if grows else snake[:-1]
    return new_head in body


def maybe_add_rock(score, snake, food, bonus_food, rocks, next_rock_score):
    """Return obstacle state after checking whether a rock milestone was reached."""
    if score < next_rock_score:
        return rocks, next_rock_score

    occupied = [*snake, *rocks, food]
    if bonus_food is not None:
        occupied.append(bonus_food)

    return [*rocks, random_free_position(occupied)], next_rock_score + ROCK_SCORE_INTERVAL


def hits_rock(rocks, new_head):
    """Return whether the next move collides with a rock."""
    return new_head in rocks


def update_best_score(best_score, score, score_file=BEST_SCORE_FILE):
    """Return the higher score and persist it when improved."""
    next_best_score = max(best_score, score)
    if next_best_score > best_score:
        save_best_score(next_best_score, score_file)
    return next_best_score


def main():
    pygame.init()
    pygame.display.set_caption("Snake")
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    clock = pygame.time.Clock()

    font = pygame.font.SysFont("georgia", 32, bold=True)
    small_font = pygame.font.SysFont("georgia", 21)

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
    wrap_walls = False
    paused = False
    best_score = load_best_score()
    show_hints = True
    show_grid = False
    turbo_mode = False
    tick = 0

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_q, pygame.K_ESCAPE):
                    running = False
                elif should_restart(event.key):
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
                    paused = False
                elif event.key == pygame.K_w:
                    wrap_walls = not wrap_walls
                else:
                    show_hints = next_hint_visibility(show_hints, event.key)
                    show_grid = next_grid_visibility(show_grid, event.key)
                    turbo_mode = next_turbo_mode(turbo_mode, event.key)
                    paused = next_pause_state(paused, event.key, game_over=game_over)

                if game_over:
                    if should_restart(event.key):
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
                        paused = False
                elif paused:
                    continue
                else:
                    queued_directions = queue_direction(direction, queued_directions, event.key)

        if not game_over and not paused:
            bonus_food, bonus_timer = tick_bonus_food(bonus_food, bonus_timer)
            direction, queued_directions = consume_queued_direction(direction, queued_directions)
            new_head = advance(snake[0], direction, wrap_walls=wrap_walls)
            grows = new_head == food or (bonus_food is not None and new_head == bonus_food)

            # Collision with walls
            if not wrap_walls and not (0 <= new_head[0] < GRID_WIDTH and 0 <= new_head[1] < GRID_HEIGHT):
                game_over = True
            elif hits_rock(rocks, new_head):
                game_over = True
            # Collision with self
            elif hits_self(snake, new_head, grows=grows):
                game_over = True
            else:
                snake.insert(0, new_head)
                if new_head == food:
                    score += 1
                    best_score = update_best_score(best_score, score)
                    food = random_free_position([*snake, *rocks])
                    bonus_food, bonus_timer, next_bonus_score = maybe_spawn_bonus_food(
                        score, snake, food, bonus_food, next_bonus_score, rocks=rocks
                    )
                    rocks, next_rock_score = maybe_add_rock(score, snake, food, bonus_food, rocks, next_rock_score)
                elif bonus_food is not None and new_head == bonus_food:
                    score += BONUS_FOOD_POINTS
                    best_score = update_best_score(best_score, score)
                    bonus_food = None
                    bonus_timer = 0
                    rocks, next_rock_score = maybe_add_rock(score, snake, food, bonus_food, rocks, next_rock_score)
                else:
                    snake.pop()

        # Drawing
        draw_playfield(screen, tick, show_grid=show_grid)
        draw_food(screen, food, tick)
        for rock in rocks:
            draw_rock(screen, rock, tick)
        if bonus_food is not None:
            draw_bonus_food(screen, bonus_food, tick)
        draw_snake(screen, snake, direction, tick)
        draw_hud(
            screen,
            font,
            small_font,
            score,
            best_score,
            wrap_walls,
            show_hints,
            show_grid,
            turbo_mode,
            bonus_timer,
            len(rocks),
        )

        if game_over:
            draw_game_over(screen, font, small_font, score, best_score)
        elif paused:
            draw_pause_overlay(screen, font, small_font)

        pygame.display.flip()
        clock.tick(current_fps(score, turbo_mode=turbo_mode))
        tick += 1

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
