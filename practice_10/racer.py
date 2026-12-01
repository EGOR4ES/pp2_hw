import pygame, random, sys

pygame.init()

# ---------- Settings ----------
WIDTH, HEIGHT = 400, 600
FPS = 60
ROAD_LEFT, ROAD_RIGHT = 50, 350          # road borders (x coordinates)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Racer")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Verdana", 20)
big_font = pygame.font.SysFont("Verdana", 40)


class Player(pygame.sprite.Sprite):
    """The car controlled with the left/right arrow keys."""
    def __init__(self):
        super().__init__()
        self.image = pygame.Surface((40, 70))
        self.image.fill((30, 144, 255))
        self.rect = self.image.get_rect(center=(WIDTH // 2, HEIGHT - 60))

    def update(self):
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] and self.rect.left > ROAD_LEFT:
            self.rect.x -= 6
        if keys[pygame.K_RIGHT] and self.rect.right < ROAD_RIGHT:
            self.rect.x += 6


class Enemy(pygame.sprite.Sprite):
    """An enemy car that falls down the road at a random x position."""
    def __init__(self, speed):
        super().__init__()
        self.image = pygame.Surface((40, 70))
        self.image.fill((220, 20, 60))
        self.speed = speed
        self.reset()

    def reset(self):
        # Respawn above the screen at a random lane position
        self.rect = self.image.get_rect(
            center=(random.randint(ROAD_LEFT + 25, ROAD_RIGHT - 25), -50))

    def update(self):
        self.rect.y += self.speed
        if self.rect.top > HEIGHT:        # left the screen -> respawn
            self.reset()


class Coin(pygame.sprite.Sprite):
    """A coin that appears at a random place on the road and moves down."""
    def __init__(self):
        super().__init__()
        self.image = pygame.Surface((24, 24), pygame.SRCALPHA)
        pygame.draw.circle(self.image, (255, 215, 0), (12, 12), 12)
        pygame.draw.circle(self.image, (200, 160, 0), (12, 12), 12, 2)
        self.rect = self.image.get_rect(
            center=(random.randint(ROAD_LEFT + 20, ROAD_RIGHT - 20), -20))

    def update(self):
        self.rect.y += 5
        if self.rect.top > HEIGHT:        # missed coin disappears
            self.kill()


def draw_road(offset):
    """Draw grass, road and moving dashed center line."""
    screen.fill((34, 139, 34))
    pygame.draw.rect(screen, (60, 60, 60), (ROAD_LEFT, 0, ROAD_RIGHT - ROAD_LEFT, HEIGHT))
    for y in range(-40, HEIGHT, 80):
        pygame.draw.rect(screen, (255, 255, 255), (WIDTH // 2 - 3, y + offset, 6, 40))


def main():
    player = Player()
    enemy = Enemy(speed=5)
    coins = pygame.sprite.Group()
    all_sprites = pygame.sprite.Group(player, enemy)

    SPAWN_COIN = pygame.USEREVENT + 1
    pygame.time.set_timer(SPAWN_COIN, 1500)   # new coin every 1.5 s

    collected = 0
    score = 0
    offset = 0
    game_over = False

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == SPAWN_COIN and not game_over:
                coin = Coin()
                coins.add(coin)
                all_sprites.add(coin)
            if event.type == pygame.KEYDOWN and game_over and event.key == pygame.K_r:
                return main()             # restart

        if not game_over:
            all_sprites.update()
            offset = (offset + enemy.speed) % 80   # animate road line
            score += 1

            # Collect coins
            for c in pygame.sprite.spritecollide(player, coins, True):
                collected += 1
                if collected % 5 == 0:    # difficulty grows with coins
                    enemy.speed += 1

            # Crash with enemy
            if pygame.sprite.collide_rect(player, enemy):
                game_over = True

        # ---------- Drawing ----------
        draw_road(offset)
        all_sprites.draw(screen)
        screen.blit(font.render(f"Score: {score // 10}", True, (255, 255, 255)), (10, 10))
        # Coin counter in the TOP RIGHT corner
        text = font.render(f"Coins: {collected}", True, (255, 215, 0))
        screen.blit(text, (WIDTH - text.get_width() - 10, 10))

        if game_over:
            msg = big_font.render("GAME OVER", True, (255, 255, 255))
            hint = font.render("Press R to restart", True, (255, 255, 255))
            screen.blit(msg, msg.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 20)))
            screen.blit(hint, hint.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 30)))

        pygame.display.flip()
        clock.tick(FPS)


main()
