import random
import pygame

from config import (
    WIDTH, HEIGHT, CELL_SIZE, GRID_WIDTH, GRID_HEIGHT, FPS,
    BACKGROUND, PANEL, WHITE, MUTED, GREEN, RED, GOLD, BLUE, PURPLE
)
from db import Database
from settings import load_settings, save_settings


class SnakeGame:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("arial", 22)
        self.small = pygame.font.SysFont("arial", 16)
        self.large = pygame.font.SysFont("arial", 42, bold=True)
        self.db = Database()
        self.settings = load_settings()
        self.username = ""
        self.name_active = True
        self.screen_name = "menu"
        self.reset_game()

    def reset_game(self):
        cx, cy = GRID_WIDTH // 2, GRID_HEIGHT // 2
        self.snake = [(cx, cy), (cx - 1, cy), (cx - 2, cy)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.level = 1
        self.foods_eaten = 0
        self.move_timer = 0
        self.move_delay = 145
        self.personal_best = self.db.personal_best(self.username) if self.username else 0
        self.obstacles = []
        self.food = None
        self.bonus_food = None
        self.poison_food = None
        self.powerup = None
        self.powerup_spawned_at = 0
        self.powerup_effect = None
        self.powerup_until = 0
        self.shield = False
        self.message = ""
        self.message_until = 0
        self.spawn_food()
        self.spawn_poison()

    def random_cell(self, extra_blocked=None):
        blocked = set(self.snake) | set(self.obstacles)
        for item in (self.food, self.bonus_food, self.poison_food, self.powerup):
            if item:
                blocked.add(item[0] if isinstance(item, tuple) and len(item) == 2
                            and isinstance(item[0], tuple) else item)
        if extra_blocked:
            blocked |= set(extra_blocked)
        available = [
            (x, y) for x in range(1, GRID_WIDTH - 1)
            for y in range(1, GRID_HEIGHT - 1) if (x, y) not in blocked
        ]
        return random.choice(available) if available else None

    def spawn_food(self):
        self.food = self.random_cell()

    def spawn_poison(self):
        self.poison_food = self.random_cell()

    def spawn_bonus(self):
        pos = self.random_cell()
        if pos:
            self.bonus_food = (pos, pygame.time.get_ticks() + 5500)

    def spawn_powerup(self):
        pos = self.random_cell()
        if pos:
            kinds = ["speed", "slow", "shield"]
            self.powerup = (pos, random.choice(kinds))
            self.powerup_spawned_at = pygame.time.get_ticks()

    def add_obstacles(self):
        self.obstacles = []
        count = min(5 + self.level, 18)
        safe = set(self.snake[:]) | {
            (GRID_WIDTH // 2 + dx, GRID_HEIGHT // 2 + dy)
            for dx in range(-3, 4) for dy in range(-3, 4)
        }
        for _ in range(count * 4):
            if len(self.obstacles) >= count:
                break
            pos = self.random_cell(safe)
            if pos and pos not in self.obstacles:
                self.obstacles.append(pos)

    def start_game(self):
        if not self.username.strip():
            self.message = "Enter a username first"
            self.message_until = pygame.time.get_ticks() + 1800
            return
        self.username = self.username.strip()[:50]
        self.reset_game()
        self.screen_name = "game"

    def game_over(self):
        self.screen_name = "gameover"
        self.db.save_result(self.username, self.score, self.level)
        self.personal_best = max(self.personal_best, self.score)

    def advance_level(self):
        self.level = self.foods_eaten // 5 + 1
        self.move_delay = max(65, 145 - (self.level - 1) * 10)
        if self.level >= 3 and self.foods_eaten % 5 == 0:
            self.add_obstacles()

    def eat_food(self):
        self.score += 10
        self.foods_eaten += 1
        self.snake.insert(0, self.snake[0])
        self.spawn_food()
        if self.foods_eaten % 5 == 0:
            self.advance_level()
        if random.random() < 0.32:
            self.spawn_bonus()
        if self.powerup is None and random.random() < 0.20:
            self.spawn_powerup()
        if self.poison_food is None:
            self.spawn_poison()

    def handle_poison(self):
        self.snake = self.snake[:-2]
        self.poison_food = None
        if len(self.snake) <= 1:
            self.game_over()
        else:
            self.message = "Poison! Snake shortened"
            self.message_until = pygame.time.get_ticks() + 1300
            self.spawn_poison()

    def collect_powerup(self, kind):
        now = pygame.time.get_ticks()
        self.powerup = None
        if kind == "shield":
            self.shield = True
            self.powerup_effect = "SHIELD READY"
            self.powerup_until = 0
        else:
            self.powerup_effect = kind
            self.powerup_until = now + 5000
        self.message = {
            "speed": "Speed boost!",
            "slow": "Slow motion!",
            "shield": "Shield ready!"
        }[kind]
        self.message_until = now + 1300

    def collision(self, head):
        hit = (
            head[0] < 0 or head[0] >= GRID_WIDTH or
            head[1] < 0 or head[1] >= GRID_HEIGHT or
            head in self.obstacles or head in self.snake[:-1]
        )
        if hit and self.shield:
            self.shield = False
            self.message = "Shield absorbed a collision"
            self.message_until = pygame.time.get_ticks() + 1200
            return False
        return hit

    def move_snake(self):
        self.direction = self.next_direction
        hx, hy = self.snake[0]
        dx, dy = self.direction
        head = (hx + dx, hy + dy)
        if self.collision(head):
            self.game_over()
            return

        self.snake.insert(0, head)
        if head == self.food:
            self.eat_food()
        elif self.bonus_food and head == self.bonus_food[0]:
            self.score += 30
            self.foods_eaten += 1
            self.bonus_food = None
            if self.foods_eaten % 5 == 0:
                self.advance_level()
        elif head == self.poison_food:
            self.snake.pop()
            self.handle_poison()
            return
        elif self.powerup and head == self.powerup[0]:
            self.collect_powerup(self.powerup[1])
            self.snake.pop()
            return
        else:
            self.snake.pop()

    def update(self, dt):
        now = pygame.time.get_ticks()
        if self.bonus_food and now > self.bonus_food[1]:
            self.bonus_food = None
        if self.powerup and now - self.powerup_spawned_at >= 8000:
            self.powerup = None
        if self.powerup_effect in ("speed", "slow") and now >= self.powerup_until:
            self.powerup_effect = None
        if self.powerup_effect == "speed":
            delay = max(45, self.move_delay * 0.62)
        elif self.powerup_effect == "slow":
            delay = min(280, self.move_delay * 1.65)
        else:
            delay = self.move_delay
        self.move_timer += dt
        if self.move_timer >= delay:
            self.move_timer = 0
            self.move_snake()

    def draw_text(self, text, x, y, color=WHITE, font=None, center=False):
        surf = (font or self.font).render(str(text), True, color)
        rect = surf.get_rect()
        if center:
            rect.center = (x, y)
        else:
            rect.topleft = (x, y)
        self.screen.blit(surf, rect)

    def draw_button(self, text, y, selected=False):
        rect = pygame.Rect(WIDTH // 2 - 125, y, 250, 42)
        pygame.draw.rect(self.screen, (55, 75, 98) if selected else PANEL, rect, border_radius=8)
        pygame.draw.rect(self.screen, BLUE if selected else (65, 78, 96), rect, 2, border_radius=8)
        self.draw_text(text, rect.centerx, rect.centery, WHITE, center=True)
        return rect

    def draw_menu(self):
        self.screen.fill(BACKGROUND)
        self.draw_text("SNAKE GAME", WIDTH // 2, 75, GREEN, self.large, True)
        self.draw_text("Username:", WIDTH // 2 - 125, 145, MUTED)
        name_rect = pygame.Rect(WIDTH // 2 - 25, 138, 250, 36)
        pygame.draw.rect(self.screen, PANEL, name_rect, border_radius=5)
        pygame.draw.rect(self.screen, BLUE if self.name_active else MUTED, name_rect, 1, border_radius=5)
        self.draw_text(self.username or "Type your name...", name_rect.x + 9, name_rect.y + 7,
                       WHITE if self.username else MUTED, self.small)
        self.draw_button("PLAY", 215)
        self.draw_button("LEADERBOARD", 267)
        self.draw_button("SETTINGS", 319)
        self.draw_button("QUIT", 371)
        status = "Database connected" if self.db.connection else "Database offline — scores won't persist"
        self.draw_text(status, WIDTH // 2, 455, GREEN if self.db.connection else GOLD,
                       self.small, True)
        self.draw_text("Type username, then click PLAY or press Enter", WIDTH // 2, 495,
                       MUTED, self.small, True)
        if self.message and pygame.time.get_ticks() < self.message_until:
            self.draw_text(self.message, WIDTH // 2, 535, RED, self.small, True)

    def draw_game(self):
        self.screen.fill(BACKGROUND)
        if self.settings["grid"]:
            for x in range(0, WIDTH, CELL_SIZE):
                pygame.draw.line(self.screen, (30, 37, 49), (x, 0), (x, HEIGHT))
            for y in range(0, HEIGHT, CELL_SIZE):
                pygame.draw.line(self.screen, (30, 37, 49), (0, y), (WIDTH, y))
        for block in self.obstacles:
            self.draw_cell(block, (105, 112, 126))
        for part in self.snake:
            self.draw_cell(part, tuple(self.settings["snake_color"]))
        if self.food:
            self.draw_cell(self.food, RED, inset=3)
        if self.bonus_food:
            self.draw_cell(self.bonus_food[0], GOLD, inset=3)
        if self.poison_food:
            self.draw_cell(self.poison_food, (155, 35, 55), inset=3)
        if self.powerup:
            color = {"speed": BLUE, "slow": PURPLE, "shield": GOLD}[self.powerup[1]]
            self.draw_cell(self.powerup[0], color, inset=2)
        self.draw_text(f"Player: {self.username}", 12, 8, WHITE, self.small)
        self.draw_text(f"Score: {self.score}", 12, 29, WHITE, self.small)
        self.draw_text(f"Level: {self.level}", 165, 8, WHITE, self.small)
        self.draw_text(f"Personal best: {self.personal_best}", 165, 29, GOLD, self.small)
        status = self.powerup_effect.upper() if self.powerup_effect else ("SHIELD READY" if self.shield else "")
        if status:
            self.draw_text(status, WIDTH - 150, 10, GOLD, self.small)
        if self.message and pygame.time.get_ticks() < self.message_until:
            self.draw_text(self.message, WIDTH // 2, 52, GOLD, self.small, True)
        self.draw_text("Arrows/WASD: move   Space: pause   Esc: menu", WIDTH // 2, HEIGHT - 18,
                       MUTED, self.small, True)

    def draw_cell(self, cell, color, inset=1):
        x, y = cell
        rect = pygame.Rect(x * CELL_SIZE + inset, y * CELL_SIZE + inset,
                           CELL_SIZE - inset * 2, CELL_SIZE - inset * 2)
        pygame.draw.rect(self.screen, color, rect, border_radius=4)

    def draw_gameover(self):
        self.screen.fill(BACKGROUND)
        self.draw_text("GAME OVER", WIDTH // 2, 110, RED, self.large, True)
        self.draw_text(f"Player: {self.username}", WIDTH // 2, 190, WHITE, center=True)
        self.draw_text(f"Final score: {self.score}", WIDTH // 2, 230, WHITE, center=True)
        self.draw_text(f"Level reached: {self.level}", WIDTH // 2, 265, WHITE, center=True)
        self.draw_text(f"Personal best: {self.personal_best}", WIDTH // 2, 300, GOLD, center=True)
        self.draw_button("RETRY", 365)
        self.draw_button("MAIN MENU", 417)

    def draw_leaderboard(self):
        self.screen.fill(BACKGROUND)
        self.draw_text("TOP 10 LEADERBOARD", WIDTH // 2, 55, GOLD, self.large, True)
        self.draw_text("RANK   USERNAME                 SCORE   LEVEL   DATE", 90, 125, MUTED, self.small)
        rows = self.db.leaderboard(10)
        if not rows:
            self.draw_text("No database records available.", WIDTH // 2, 200, MUTED, center=True)
        for i, row in enumerate(rows):
            played = row["played_at"].strftime("%Y-%m-%d") if row["played_at"] else "-"
            line = f"{i+1:>2}.    {row['username'][:18]:<18}   {row['score']:>5}     {row['level_reached']:>2}    {played}"
            self.draw_text(line, 90, 165 + i * 32, WHITE, self.small)
        self.draw_button("BACK", 520)

    def draw_settings(self):
        self.screen.fill(BACKGROUND)
        self.draw_text("SETTINGS", WIDTH // 2, 90, BLUE, self.large, True)
        color = tuple(self.settings["snake_color"])
        pygame.draw.rect(self.screen, color, (WIDTH // 2 + 110, 180, 44, 28), border_radius=5)
        self.draw_text("Snake color:  LEFT / RIGHT", WIDTH // 2 - 175, 180, WHITE, self.small)
        self.draw_text(f"RGB {color}", WIDTH // 2 + 170, 186, MUTED, self.small)
        self.draw_text(f"Grid overlay: {'ON' if self.settings['grid'] else 'OFF'}  (G)",
                       WIDTH // 2, 250, WHITE, center=True)
        self.draw_text(f"Sound preference: {'ON' if self.settings['sound'] else 'OFF'}  (S)",
                       WIDTH // 2, 300, WHITE, center=True)
        self.draw_button("SAVE & BACK", 390)
        self.draw_text("Use Left/Right to cycle colors, G and S to toggle", WIDTH // 2, 470,
                       MUTED, self.small, True)

    def menu_click(self, pos):
        x, y = pos
        if 138 <= y <= 174 and WIDTH // 2 - 25 <= x <= WIDTH // 2 + 225:
            self.name_active = True
        elif 215 <= y <= 257:
            self.start_game()
        elif 267 <= y <= 309:
            self.screen_name = "leaderboard"
        elif 319 <= y <= 361:
            self.screen_name = "settings"
        elif 371 <= y <= 413:
            self.screen_name = "quit"

    def handle_key(self, event):
        if self.screen_name == "menu":
            if self.name_active and event.type == pygame.KEYDOWN:
                if event.key == pygame.K_BACKSPACE:
                    self.username = self.username[:-1]
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self.name_active = False
                    self.start_game()
                elif event.unicode.isprintable() and len(self.username) < 50:
                    self.username += event.unicode
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.screen_name = "quit"
        elif self.screen_name == "game":
            if event.key == pygame.K_ESCAPE:
                self.screen_name = "menu"
            elif event.key == pygame.K_SPACE:
                self.screen_name = "paused" if self.screen_name == "game" else "game"
            else:
                mapping = {
                    pygame.K_UP: (0, -1), pygame.K_w: (0, -1),
                    pygame.K_DOWN: (0, 1), pygame.K_s: (0, 1),
                    pygame.K_LEFT: (-1, 0), pygame.K_a: (-1, 0),
                    pygame.K_RIGHT: (1, 0), pygame.K_d: (1, 0)
                }
                if event.key in mapping:
                    direction = mapping[event.key]
                    if direction != (-self.direction[0], -self.direction[1]):
                        self.next_direction = direction
        elif self.screen_name == "gameover":
            if event.key == pygame.K_RETURN:
                self.start_game()
            elif event.key == pygame.K_ESCAPE:
                self.screen_name = "menu"
        elif self.screen_name == "leaderboard" and event.key == pygame.K_ESCAPE:
            self.screen_name = "menu"
        elif self.screen_name == "settings":
            if event.key == pygame.K_g:
                self.settings["grid"] = not self.settings["grid"]
            elif event.key == pygame.K_s:
                self.settings["sound"] = not self.settings["sound"]
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                palette = [[75, 210, 130], [80, 160, 245], [245, 190, 70],
                           [220, 70, 80], [170, 115, 235], [235, 235, 235]]
                current = self.settings["snake_color"]
                idx = palette.index(current) if current in palette else 0
                idx = (idx + (1 if event.key == pygame.K_RIGHT else -1)) % len(palette)
                self.settings["snake_color"] = palette[idx]
            elif event.key in (pygame.K_RETURN, pygame.K_ESCAPE):
                save_settings(self.settings)
                self.screen_name = "menu"

    def run(self):
        running = True
        paused = False
        while running:
            dt = self.clock.tick(FPS)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.screen_name == "menu":
                        self.menu_click(event.pos)
                    elif self.screen_name == "gameover":
                        if 365 <= event.pos[1] <= 407:
                            self.start_game()
                        elif 417 <= event.pos[1] <= 459:
                            self.screen_name = "menu"
                    elif self.screen_name == "leaderboard" and event.pos[1] >= 520:
                        self.screen_name = "menu"
                    elif self.screen_name == "settings" and 390 <= event.pos[1] <= 432:
                        save_settings(self.settings)
                        self.screen_name = "menu"
                elif event.type == pygame.KEYDOWN:
                    if self.screen_name == "paused":
                        if event.key == pygame.K_SPACE:
                            self.screen_name = "game"
                        elif event.key == pygame.K_ESCAPE:
                            self.screen_name = "menu"
                    else:
                        self.handle_key(event)

            if self.screen_name == "quit":
                running = False
            elif self.screen_name == "game":
                self.update(dt)
                self.draw_game()
            elif self.screen_name == "menu":
                self.draw_menu()
            elif self.screen_name == "gameover":
                self.draw_gameover()
            elif self.screen_name == "leaderboard":
                self.draw_leaderboard()
            elif self.screen_name == "settings":
                self.draw_settings()
            elif self.screen_name == "paused":
                self.draw_game()
                overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                overlay.fill((0, 0, 0, 150))
                self.screen.blit(overlay, (0, 0))
                self.draw_text("PAUSED — press Space", WIDTH // 2, HEIGHT // 2,
                               WHITE, self.large, True)
            pygame.display.flip()

        save_settings(self.settings)
        self.db.close()
