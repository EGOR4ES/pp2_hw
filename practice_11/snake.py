import pygame, random, sys

pygame.init()

# ---------- Settings ----------
CELL = 25                    # size of one grid cell in pixels
COLS, ROWS = 24, 20          # grid size (including the wall cells)
WIDTH, HEIGHT = COLS * CELL, ROWS * CELL + 40   # extra 40px for the info bar
FOODS_PER_LEVEL = 4          # foods needed to reach the next level
BASE_SPEED = 6               # frames per second at level 1
FOOD_LIFETIME = 6000         # food disappears after this many milliseconds
# Food types: weight (score + growth), color, spawn probability
FOOD_TYPES = [
    {"weight": 1, "color": (255, 60, 60),  "chance": 60},   # red: common
    {"weight": 2, "color": (255, 165, 0),  "chance": 30},   # orange: medium
    {"weight": 3, "color": (180, 80, 255), "chance": 10},   # purple: rare, big
]

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Snake")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Verdana", 18)
big_font = pygame.font.SysFont("Verdana", 36)
small_font = pygame.font.SysFont("Verdana", 13, bold=True)

# Walls = all border cells of the grid
walls = {(x, y) for x in range(COLS) for y in range(ROWS)
         if x in (0, COLS - 1) or y in (0, ROWS - 1)}


def random_food(snake):
    """Pick a random free cell: not on a wall and not on the snake."""
    free = [(x, y) for x in range(COLS) for y in range(ROWS)
            if (x, y) not in walls and (x, y) not in snake]
    return random.choice(free)


def new_food(snake):
    """Create food with a random weight, random position and a spawn time (for the timer)."""
    kind = random.choices(FOOD_TYPES, weights=[t["chance"] for t in FOOD_TYPES])[0]
    return {"pos": random_food(snake), "weight": kind["weight"],
            "color": kind["color"], "born": pygame.time.get_ticks()}


def draw_cell(pos, color):
    pygame.draw.rect(screen, color, (pos[0] * CELL, pos[1] * CELL + 40, CELL - 1, CELL - 1))


def main():
    snake = [(COLS // 2, ROWS // 2), (COLS // 2 - 1, ROWS // 2), (COLS // 2 - 2, ROWS // 2)]
    direction = (1, 0)
    food = new_food(snake)
    score, level, eaten = 0, 1, 0
    grow = 0                  # extra segments still to be added after eating heavy food
    game_over = False

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if game_over and event.key == pygame.K_r:
                    return main()
                # Change direction (cannot reverse into itself)
                if event.key == pygame.K_UP and direction != (0, 1):
                    direction = (0, -1)
                elif event.key == pygame.K_DOWN and direction != (0, -1):
                    direction = (0, 1)
                elif event.key == pygame.K_LEFT and direction != (1, 0):
                    direction = (-1, 0)
                elif event.key == pygame.K_RIGHT and direction != (-1, 0):
                    direction = (1, 0)

        if not game_over:
            # Timer: if the food stayed too long, it disappears and a new one appears
            if pygame.time.get_ticks() - food["born"] > FOOD_LIFETIME:
                food = new_food(snake)

            head = (snake[0][0] + direction[0], snake[0][1] + direction[1])

            # 1. Wall collision / leaving the playing area
            if head in walls or not (0 <= head[0] < COLS and 0 <= head[1] < ROWS):
                game_over = True
            # Self collision
            elif head in snake:
                game_over = True
            else:
                snake.insert(0, head)
                if head == food["pos"]:
                    # 2. New food at a random free position
                    score += 10 * level * food["weight"]   # weight multiplies the score
                    grow += food["weight"] - 1               # heavier food = longer snake
                    eaten += 1
                    food = new_food(snake)
                    # 3. Next level every FOODS_PER_LEVEL foods
                    if eaten % FOODS_PER_LEVEL == 0:
                        level += 1
                elif grow > 0:
                    grow -= 1         # still growing: keep the tail
                else:
                    snake.pop()       # no food eaten -> move forward

        # ---------- Drawing ----------
        screen.fill((20, 20, 20))
        for w in walls:
            draw_cell(w, (120, 120, 120))
        draw_cell(food["pos"], food["color"])
        # Show the remaining seconds on the food so the player sees the timer
        left = max(0, (FOOD_LIFETIME - (pygame.time.get_ticks() - food["born"])) // 1000 + 1)
        num = small_font.render(str(left), True, (0, 0, 0))
        screen.blit(num, num.get_rect(center=(food["pos"][0] * CELL + CELL // 2,
                                              food["pos"][1] * CELL + 40 + CELL // 2)))
        for i, seg in enumerate(snake):
            draw_cell(seg, (0, 255, 120) if i == 0 else (0, 180, 80))

        # 5. Score and level counters
        screen.blit(font.render(f"Score: {score}", True, (255, 255, 255)), (10, 8))
        screen.blit(font.render(f"Level: {level}", True, (255, 255, 0)), (WIDTH - 120, 8))

        if game_over:
            msg = big_font.render("GAME OVER", True, (255, 255, 255))
            hint = font.render("Press R to restart", True, (255, 255, 255))
            screen.blit(msg, msg.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 10)))
            screen.blit(hint, hint.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 30)))

        pygame.display.flip()
        # 4. Speed increases with each level
        clock.tick(BASE_SPEED + (level - 1) * 2)


main()
