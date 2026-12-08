"""Racer gameplay: lane hazards, road events, traffic, power-ups, scoring."""
import array
import math
import random
import sys
import pygame
from ui import W, H, WHITE, GOLD, GRAY, COLORS, draw_text

ROAD_X, LANES, LANE_W = 60, 4, 90
ROAD_W = LANES * LANE_W
LANE_X = [ROAD_X + LANE_W * i + LANE_W // 2 for i in range(LANES)]
PLAYER_Y = H - 130
CAR_W, CAR_H = 44, 76
FINISH = 2500          # metres to the finish line
PX_PER_M = 20          # road pixels per metre
MAX_HP = 3
NITRO_TIME = 4.0
POWERUP_LIFETIME = 8.0

DIFF = {
    "Easy":   {"speed": 260, "spawn": 1.5, "traffic": 0.35},
    "Normal": {"speed": 320, "spawn": 1.2, "traffic": 0.45},
    "Hard":   {"speed": 380, "spawn": 0.9, "traffic": 0.55},
}
HAZARDS = {"traffic", "barrier", "mbarrier", "pothole"}
POWERUPS = {"nitro", "shield", "repair"}
SIZES = {"traffic": (CAR_W, CAR_H), "barrier": (70, 22), "mbarrier": (56, 22),
         "pothole": (48, 32), "oil": (70, 50), "bump": (ROAD_W, 16),
         "strip": (60, 100), "coin": (28, 28), "nitro": (34, 34),
         "shield": (34, 34), "repair": (34, 34)}
TRAFFIC_COLORS = [(200, 200, 210), (240, 140, 40), (150, 90, 200), (60, 180, 180)]


class Sfx:
    """Tiny generated beeps (no asset files needed)."""
    def __init__(self, settings):
        self.settings = settings
        self.sounds = {}
        try:
            for name, freq, ms in [("coin", 880, 90), ("power", 1200, 160),
                                   ("crash", 110, 250), ("bump", 220, 80)]:
                self.sounds[name] = self._beep(freq, ms)
        except Exception:
            self.sounds = {}

    @staticmethod
    def _beep(freq, ms, rate=22050):
        n = int(rate * ms / 1000)
        buf = array.array("h", (6000 if (i * freq * 2 // rate) % 2 else -6000
                                for i in range(n)))
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def play(self, name):
        if self.settings.get("sound") and name in self.sounds:
            self.sounds[name].play()


class Ent:
    def __init__(self, kind, lane, y, **kw):
        self.kind, self.lane, self.y = kind, lane, y
        self.w, self.h = SIZES[kind]
        self.x = LANE_X[lane] if lane >= 0 else ROAD_X + ROAD_W // 2
        self.age, self.dead, self.used = 0.0, False, False
        self.own = random.randint(40, 120)     # traffic's own extra speed
        self.value = kw.get("value", 1)
        self.color = kw.get("color", WHITE)
        self.cx = self.x                        # centre for moving barriers

    def rect(self):
        return pygame.Rect(self.x - self.w / 2, self.y - self.h / 2, self.w, self.h)


def draw_car(surf, x, y, color, flip=False, nitro=False):
    body = pygame.Rect(0, 0, CAR_W, CAR_H)
    body.center = (x, y)
    pygame.draw.rect(surf, color, body, border_radius=10)
    win_y = body.top + (42 if flip else 12)
    pygame.draw.rect(surf, (30, 40, 60), (body.left + 6, win_y, CAR_W - 12, 22), border_radius=4)
    for dx in (-CAR_W // 2 - 3, CAR_W // 2 - 3):
        for dy in (-24, 14):
            pygame.draw.rect(surf, (15, 15, 15), (x + dx, y + dy, 6, 16), border_radius=2)
    if nitro:
        pygame.draw.polygon(surf, (255, 150, 30), [(x - 10, body.bottom), (x + 10, body.bottom),
                                                   (x, body.bottom + random.randint(18, 34))])


class Game:
    def __init__(self, screen, clock, settings, sfx):
        self.screen, self.clock, self.settings, self.sfx = screen, clock, settings, sfx
        self.d = DIFF.get(settings["difficulty"], DIFF["Normal"])
        self.color = COLORS.get(settings["car_color"], COLORS["Red"])
        self.px = LANE_X[1]
        self.ents = []
        self.coins = self.coin_value = 0
        self.distance = self.bonus = 0.0
        self.hp = MAX_HP
        self.active, self.active_t = None, 0.0
        self.oil_t = self.bump_t = self.strip_t = self.invuln = 0.0
        self.spawn_t, self.event_t = 1.0, 6.0
        self.coin_t, self.power_t = 0.8, 8.0
        self.road_off, self.world, self.toast, self.toast_t = 0.0, self.d["speed"], "", 0.0
        self.paused = self.over = self.finished = False
        self.reason = ""

    # ---------- spawning (safe-spawn logic) ----------
    def _blocked(self):
        return {e.lane for e in self.ents if e.kind in HAZARDS and e.y < 300}

    def _lane_clear(self, lane, gap=220):
        return all(not (e.lane in (lane, -1) and e.y < -120 + gap) for e in self.ents)

    def _free_lanes(self, gap=220):
        return [l for l in range(LANES) if l not in self._blocked() and self._lane_clear(l, gap)]

    def _spawn(self, kind, lane, **kw):
        e = Ent(kind, lane, -120, **kw)
        self.ents.append(e)
        return e

    def spawn_hazard(self, progress):
        if len(self._blocked()) >= 2:          # always leave a safe path
            return
        lanes = self._free_lanes()
        if not lanes:
            return
        lane = random.choice(lanes)
        if random.random() < self.d["traffic"] + 0.2 * progress:
            self._spawn("traffic", lane, color=random.choice(TRAFFIC_COLORS))
        else:
            kind = random.choices(["barrier", "pothole", "oil"], [3, 2.5, 2.5])[0]
            self._spawn(kind, lane)

    def spawn_event(self):
        kind = random.choice(["mbarrier", "bump", "strip"])
        if kind == "bump":
            if all(e.y > 40 for e in self.ents if e.lane != -2):
                self._spawn("bump", -1)
            return
        lanes = [l for l in self._free_lanes(260) if l < LANES - 1] if kind == "mbarrier" \
            else self._free_lanes(260)
        if not lanes or (kind == "mbarrier" and len(self._blocked()) >= 1):
            return
        lane = random.choice(lanes)
        e = self._spawn(kind, lane)
        if kind == "mbarrier":
            e.cx = (LANE_X[lane] + LANE_X[lane + 1]) / 2

    def spawn_coin(self):
        lanes = self._free_lanes(160)
        if lanes:
            self._spawn("coin", random.choice(lanes),
                        value=random.choices([1, 2, 5], [70, 25, 5])[0])

    def spawn_powerup(self):
        lanes = self._free_lanes(200)
        if lanes:
            self._spawn(random.choice(sorted(POWERUPS)), random.choice(lanes))

    # ---------- game logic ----------
    def say(self, text):
        self.toast, self.toast_t = text, 1.6

    def activate(self, kind):
        self.sfx.play("power")
        self.bonus += 25
        if kind == "repair":
            if self.hp < MAX_HP:
                self.hp += 1
                self.say("Repair: +1 life")
            else:
                ahead = [e for e in self.ents if e.kind in HAZARDS and e.y < PLAYER_Y]
                if ahead:
                    max(ahead, key=lambda e: e.y).dead = True
                    self.say("Repair: obstacle cleared")
                else:
                    self.say("Repair")
            return
        self.active = kind                      # only one active power-up at a time
        self.active_t = NITRO_TIME if kind == "nitro" else 0.0
        self.say(kind.capitalize() + "!")

    def hit(self, e):
        k = e.kind
        if k in HAZARDS:
            if self.invuln > 0:
                return
            e.dead = True
            if self.active == "shield":
                self.active = None
                self.say("Shield absorbed the hit!")
                self.sfx.play("bump")
                return
            self.sfx.play("crash")
            if k == "traffic":
                self.over, self.reason = True, "You hit a traffic car"
            else:
                self.hp -= 1
                self.invuln = 1.2
                if self.hp <= 0:
                    self.over, self.reason = True, "Your car is wrecked"
        elif k == "oil" and not e.used:
            e.used, self.oil_t = True, 2.0
            self.say("Oil! Slippery")
        elif k == "bump" and not e.used:
            e.used, self.bump_t = True, 0.6
            self.sfx.play("bump")
        elif k == "strip" and not e.used:
            e.used, self.strip_t = True, 2.0
            self.say("Boost strip!")
        elif k == "coin":
            e.dead = True
            self.coins += 1
            self.coin_value += e.value
            self.sfx.play("coin")
        elif k in POWERUPS:
            e.dead = True
            self.activate(k)

    def update(self, dt):
        keys = pygame.key.get_pressed()
        dx = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])
        self.px += dx * 300 * dt
        if self.oil_t > 0:
            self.px += math.sin(pygame.time.get_ticks() / 110) * 90 * dt
        self.px = max(ROAD_X + CAR_W / 2 + 4, min(ROAD_X + ROAD_W - CAR_W / 2 - 4, self.px))

        for name in ("oil_t", "bump_t", "strip_t", "invuln", "toast_t"):
            setattr(self, name, max(0.0, getattr(self, name) - dt))
        if self.active == "nitro":
            self.active_t -= dt
            self.bonus += 15 * dt
            if self.active_t <= 0:
                self.active = None

        progress = min(1.0, self.distance / FINISH)
        base = self.d["speed"] + 10 * self.coins + 100 * progress   # faster after coins
        mult = 1.0
        if self.active == "nitro":
            mult = 1.6
        if self.strip_t > 0:
            mult = max(mult, 1.5)
        if self.oil_t > 0:
            mult *= 0.55
        if self.bump_t > 0:
            mult *= 0.6
        self.world = base * mult
        self.distance += self.world * dt / PX_PER_M
        self.road_off = (self.road_off + self.world * dt) % 80

        # spawning with difficulty scaling
        self.spawn_t -= dt
        if self.spawn_t <= 0:
            self.spawn_hazard(progress)
            self.spawn_t = max(0.35, self.d["spawn"] * (1 - 0.55 * progress)) * random.uniform(0.8, 1.2)
        self.event_t -= dt
        if self.event_t <= 0:
            self.spawn_event()
            self.event_t = random.uniform(7, 12) * (1 - 0.3 * progress)
        self.coin_t -= dt
        if self.coin_t <= 0:
            self.spawn_coin()
            self.coin_t = random.uniform(0.7, 1.4)
        self.power_t -= dt
        if self.power_t <= 0:
            self.spawn_powerup()
            self.power_t = random.uniform(9, 14)

        prect = pygame.Rect(self.px - CAR_W / 2 + 4, PLAYER_Y - CAR_H / 2 + 6, CAR_W - 8, CAR_H - 12)
        for e in self.ents:
            e.age += dt
            if e.kind == "traffic":
                e.y += (self.world * 0.6 + e.own) * dt
            else:
                e.y += self.world * dt
            if e.kind == "mbarrier":
                e.x = e.cx + (LANE_W / 2 - 8) * math.sin(e.age * 2)
            if e.kind in POWERUPS and e.age > POWERUP_LIFETIME:
                e.dead = True                    # power-up timed out
            if not e.dead and e.rect().colliderect(prect):
                self.hit(e)
        self.ents = [e for e in self.ents if not e.dead and e.y < H + 150]

        if not self.over and self.distance >= FINISH:
            self.over = self.finished = True
            self.reason = "You reached the finish line!"

    def score(self):
        return int(self.coin_value * 10 + self.distance + self.bonus)

    # ---------- drawing ----------
    def draw_ent(self, e):
        s, x, y, r = self.screen, int(e.x), int(e.y), e.rect()
        k = e.kind
        if k == "traffic":
            draw_car(s, x, y, e.color, flip=True)
        elif k in ("barrier", "mbarrier"):
            c = (220, 60, 60) if k == "barrier" else (240, 150, 30)
            pygame.draw.rect(s, c, r, border_radius=4)
            for i in range(r.left, r.right, 14):
                pygame.draw.line(s, WHITE, (i, r.bottom), (i + 10, r.top), 4)
        elif k == "pothole":
            pygame.draw.ellipse(s, (25, 25, 25), r)
            pygame.draw.ellipse(s, (60, 60, 60), r, 3)
        elif k == "oil":
            pygame.draw.ellipse(s, (15, 10, 30), r)
            pygame.draw.ellipse(s, (90, 60, 150), r.inflate(-30, -20), 2)
        elif k == "bump":
            pygame.draw.rect(s, (240, 200, 40), r)
            for i in range(r.left, r.right, 24):
                pygame.draw.rect(s, (20, 20, 20), (i, r.top, 12, r.height))
        elif k == "strip":
            pygame.draw.rect(s, (30, 140, 190), r, border_radius=6)
            for dy in (-25, 0, 25):
                pygame.draw.lines(s, (200, 250, 255), False,
                                  [(x - 14, y + dy + 10), (x, y + dy - 6), (x + 14, y + dy + 10)], 4)
        elif k == "coin":
            col = {1: (205, 140, 60), 2: (200, 200, 215), 5: GOLD}[e.value]
            pygame.draw.circle(s, col, (x, y), 14)
            pygame.draw.circle(s, (90, 70, 20), (x, y), 14, 2)
            draw_text(s, e.value, 16, (60, 40, 0), (x, y))
        elif k in POWERUPS:
            if e.age > POWERUP_LIFETIME - 2 and int(e.age * 6) % 2:
                return                           # blink before disappearing
            col, letter = {"nitro": ((40, 120, 240), "N"), "shield": ((40, 190, 90), "S"),
                           "repair": ((230, 60, 60), "R")}[k]
            pygame.draw.rect(s, col, r, border_radius=8)
            pygame.draw.rect(s, WHITE, r, 2, border_radius=8)
            draw_text(s, letter, 22, WHITE, (x, y))

    def draw(self):
        s = self.screen
        s.fill((30, 110, 50))
        pygame.draw.rect(s, (55, 55, 62), (ROAD_X, 0, ROAD_W, H))
        pygame.draw.rect(s, WHITE, (ROAD_X - 4, 0, 4, H))
        pygame.draw.rect(s, WHITE, (ROAD_X + ROAD_W, 0, 4, H))
        for i in range(1, LANES):
            for y in range(-80, H, 80):
                pygame.draw.rect(s, (200, 200, 120), (ROAD_X + i * LANE_W - 2, y + self.road_off, 4, 40))
        remaining = FINISH - self.distance
        fy = PLAYER_Y - CAR_H / 2 - remaining * PX_PER_M
        if -20 < fy < H:                          # checkered finish line
            for i in range(0, ROAD_W, 20):
                for j in range(2):
                    c = WHITE if (i // 20 + j) % 2 == 0 else (10, 10, 10)
                    pygame.draw.rect(s, c, (ROAD_X + i, fy + j * 20, 20, 20))
        for e in self.ents:
            self.draw_ent(e)
        if not (self.invuln > 0 and int(self.invuln * 10) % 2):
            draw_car(s, int(self.px), PLAYER_Y, self.color, nitro=self.active == "nitro" or self.strip_t > 0)
        if self.active == "shield":
            pygame.draw.circle(s, (90, 255, 160), (int(self.px), PLAYER_Y), 54, 3)
        self.draw_hud()
        if self.paused:
            veil = pygame.Surface((W, H), pygame.SRCALPHA)
            veil.fill((0, 0, 0, 150))
            s.blit(veil, (0, 0))
            draw_text(s, "PAUSED", 48, WHITE, (W // 2, H // 2 - 20))
            draw_text(s, "P = resume   Esc = menu", 20, GRAY, (W // 2, H // 2 + 30))
        pygame.display.flip()

    def draw_hud(self):
        s = self.screen
        band = pygame.Surface((W, 84), pygame.SRCALPHA)
        band.fill((0, 0, 0, 170))
        s.blit(band, (0, 0))
        draw_text(s, f"Score {self.score()}", 22, WHITE, (12, 8), center=False)
        draw_text(s, f"Coins {self.coins}", 22, GOLD, (200, 8), center=False)
        for i in range(MAX_HP):
            col = (230, 60, 60) if i < self.hp else (80, 80, 80)
            pygame.draw.circle(s, col, (W - 90 + i * 28, 20), 9)
        remaining = max(0, FINISH - self.distance)
        draw_text(s, f"{int(self.distance)} m   |   {int(remaining)} m left", 18, WHITE, (12, 42), center=False)
        pygame.draw.rect(s, (70, 70, 80), (12, 66, W - 24, 10), border_radius=5)
        pygame.draw.rect(s, GOLD, (12, 66, (W - 24) * min(1, self.distance / FINISH), 10), border_radius=5)
        if self.active:
            txt = f"NITRO {self.active_t:.1f}s" if self.active == "nitro" else "SHIELD (until hit)"
            draw_text(s, txt, 22, (120, 220, 255), (W // 2, H - 24))
        if self.toast_t > 0:
            draw_text(s, self.toast, 26, WHITE, (W // 2, 130))

    def run(self):
        """Returns a result dict, or None if the player quit to the menu."""
        while True:
            dt = min(self.clock.tick(60) / 1000, 0.05)
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_ESCAPE:
                        return None
                    if ev.key == pygame.K_p:
                        self.paused = not self.paused
            if not self.paused:
                self.update(dt)
            self.draw()
            if self.over:
                pygame.time.wait(500)
                return {"score": self.score(), "distance": int(self.distance),
                        "coins": self.coins, "finished": self.finished, "reason": self.reason}
