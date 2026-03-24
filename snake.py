import random
import sys

import pygame


# Configuration
WINDOW_WIDTH = 640
WINDOW_HEIGHT = 480
CELL_SIZE = 20
GRID_WIDTH = WINDOW_WIDTH // CELL_SIZE
GRID_HEIGHT = WINDOW_HEIGHT // CELL_SIZE
FPS = 10

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 200, 0)
DARK_GREEN = (0, 120, 0)
RED = (220, 30, 30)


def random_food_position(snake):
    """Return a random grid position that is not occupied by the snake."""
    while True:
        pos = (random.randint(0, GRID_WIDTH - 1), random.randint(0, GRID_HEIGHT - 1))
        if pos not in snake:
            return pos


def draw_text(surface, text, font, color, x, y, center=False):
    img = font.render(text, True, color)
    rect = img.get_rect()
    if center:
        rect.center = (x, y)
    else:
        rect.topleft = (x, y)
    surface.blit(img, rect)


def reset_game():
    snake = [(GRID_WIDTH // 2, GRID_HEIGHT // 2)]
    direction = (1, 0)  # moving right
    pending_direction = direction
    food = random_food_position(snake)
    score = 0
    game_over = False
    return snake, direction, pending_direction, food, score, game_over


def main():
    pygame.init()
    pygame.display.set_caption("Snake")
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    clock = pygame.time.Clock()

    font = pygame.font.SysFont(None, 32)
    small_font = pygame.font.SysFont(None, 24)

    snake, direction, pending_direction, food, score, game_over = reset_game()

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_q, pygame.K_ESCAPE):
                    running = False

                if game_over:
                    if event.key == pygame.K_r:
                        snake, direction, pending_direction, food, score, game_over = reset_game()
                else:
                    # Prevent reversing directly into itself
                    if event.key == pygame.K_UP and direction != (0, 1):
                        pending_direction = (0, -1)
                    elif event.key == pygame.K_DOWN and direction != (0, -1):
                        pending_direction = (0, 1)
                    elif event.key == pygame.K_LEFT and direction != (1, 0):
                        pending_direction = (-1, 0)
                    elif event.key == pygame.K_RIGHT and direction != (-1, 0):
                        pending_direction = (1, 0)

        if not game_over:
            direction = pending_direction
            head_x, head_y = snake[0]
            dx, dy = direction
            new_head = (head_x + dx, head_y + dy)

            # Collision with walls
            if not (0 <= new_head[0] < GRID_WIDTH and 0 <= new_head[1] < GRID_HEIGHT):
                game_over = True
            # Collision with self
            elif new_head in snake:
                game_over = True
            else:
                snake.insert(0, new_head)
                if new_head == food:
                    score += 1
                    food = random_food_position(snake)
                else:
                    snake.pop()

        # Drawing
        screen.fill(BLACK)

        # Draw food
        fx, fy = food
        food_rect = pygame.Rect(fx * CELL_SIZE, fy * CELL_SIZE, CELL_SIZE, CELL_SIZE)
        pygame.draw.rect(screen, RED, food_rect)

        # Draw snake
        for i, (sx, sy) in enumerate(snake):
            rect = pygame.Rect(sx * CELL_SIZE, sy * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            color = DARK_GREEN if i == 0 else GREEN
            pygame.draw.rect(screen, color, rect)

        # Draw score
        draw_text(screen, f"Score: {score}", font, WHITE, 10, 10)

        if game_over:
            draw_text(screen, "Game Over", font, WHITE, WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 30, center=True)
            draw_text(
                screen,
                "Press R to restart or Esc/Q to quit",
                small_font,
                WHITE,
                WINDOW_WIDTH // 2,
                WINDOW_HEIGHT // 2 + 5,
                center=True,
            )

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
