"""Pygame screens (no external UI libraries): menu, name entry, settings,
leaderboard, game over."""
import sys
import pygame
import persistence as P

W, H = 480, 720
WHITE = (240, 240, 240)
GRAY = (150, 150, 160)
BG = (18, 22, 36)
GOLD = (255, 205, 60)

COLORS = {"Red": (220, 50, 50), "Blue": (60, 120, 230),
          "Green": (60, 190, 90), "Yellow": (240, 200, 50)}
DIFFICULTIES = ["Easy", "Normal", "Hard"]

_fonts = {}


def font(size):
    if size not in _fonts:
        _fonts[size] = pygame.font.SysFont("arial", size, bold=True)
    return _fonts[size]


def draw_text(surf, text, size, color, pos, center=True):
    img = font(size).render(str(text), True, color)
    r = img.get_rect()
    if center:
        r.center = pos
    else:
        r.topleft = pos
    surf.blit(img, r)


class Button:
    def __init__(self, text, rect):
        self.text = text
        self.rect = pygame.Rect(rect)

    def draw(self, surf, selected=False):
        hover = self.rect.collidepoint(pygame.mouse.get_pos())
        col = (80, 130, 220) if (hover or selected) else (45, 60, 100)
        pygame.draw.rect(surf, col, self.rect, border_radius=10)
        pygame.draw.rect(surf, WHITE if selected else GRAY, self.rect, 2, border_radius=10)
        draw_text(surf, self.text, 22, WHITE, self.rect.center)

    def clicked(self, ev):
        return ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.rect.collidepoint(ev.pos)


def _quit():
    pygame.quit()
    sys.exit()


def _loop(screen, clock, draw, handle):
    """Generic screen loop. handle(ev) returns a value to leave the screen."""
    while True:
        clock.tick(60)
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                _quit()
            res = handle(ev)
            if res is not None:
                return res
        screen.fill(BG)
        draw()
        pygame.display.flip()


def main_menu(screen, clock):
    names = ["Play", "Leaderboard", "Settings", "Quit"]
    buttons = [Button(n, (140, 250 + i * 80, 200, 56)) for i, n in enumerate(names)]

    def draw():
        draw_text(screen, "RACER", 64, GOLD, (W // 2, 120))
        draw_text(screen, "Advanced Driving", 22, GRAY, (W // 2, 175))
        for b in buttons:
            b.draw(screen)

    def handle(ev):
        for b in buttons:
            if b.clicked(ev):
                return b.text.lower()
    return _loop(screen, clock, draw, handle)


def name_screen(screen, clock, prefill=""):
    """Returns the entered name, or None if cancelled."""
    state = {"name": prefill}
    start = Button("Start", (140, 400, 200, 56))
    back = Button("Back", (140, 480, 200, 56))

    def draw():
        draw_text(screen, "Enter your name", 36, WHITE, (W // 2, 200))
        box = pygame.Rect(90, 290, 300, 54)
        pygame.draw.rect(screen, (30, 38, 62), box, border_radius=8)
        pygame.draw.rect(screen, GOLD, box, 2, border_radius=8)
        cursor = "|" if pygame.time.get_ticks() // 500 % 2 == 0 else ""
        draw_text(screen, state["name"] + cursor, 28, WHITE, box.center)
        start.draw(screen)
        back.draw(screen)

    def handle(ev):
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                return "__cancel__"
            if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and state["name"].strip():
                return state["name"].strip()
            if ev.key == pygame.K_BACKSPACE:
                state["name"] = state["name"][:-1]
            elif ev.unicode and ev.unicode.isprintable() and len(state["name"]) < 12:
                state["name"] += ev.unicode
        if start.clicked(ev) and state["name"].strip():
            return state["name"].strip()
        if back.clicked(ev):
            return "__cancel__"
    res = _loop(screen, clock, draw, handle)
    return None if res == "__cancel__" else res


def settings_screen(screen, clock, settings):
    sound_btn = Button("", (140, 130, 200, 50))
    swatches = {n: pygame.Rect(60 + i * 90, 250, 60, 60) for i, n in enumerate(COLORS)}
    diff_btns = [Button(d, (50 + i * 130, 400, 120, 50)) for i, d in enumerate(DIFFICULTIES)]
    back = Button("Back", (140, 600, 200, 56))

    def draw():
        draw_text(screen, "Settings", 44, GOLD, (W // 2, 60))
        sound_btn.text = "Sound: " + ("ON" if settings["sound"] else "OFF")
        sound_btn.draw(screen, settings["sound"])
        draw_text(screen, "Car color", 24, WHITE, (W // 2, 220))
        for n, r in swatches.items():
            pygame.draw.rect(screen, COLORS[n], r, border_radius=8)
            if settings["car_color"] == n:
                pygame.draw.rect(screen, WHITE, r.inflate(10, 10), 3, border_radius=10)
        draw_text(screen, "Difficulty", 24, WHITE, (W // 2, 370))
        for b in diff_btns:
            b.draw(screen, settings["difficulty"] == b.text)
        back.draw(screen)

    def handle(ev):
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            return "back"
        if sound_btn.clicked(ev):
            settings["sound"] = not settings["sound"]
            P.save_settings(settings)
        for n, r in swatches.items():
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and r.collidepoint(ev.pos):
                settings["car_color"] = n
                P.save_settings(settings)
        for b in diff_btns:
            if b.clicked(ev):
                settings["difficulty"] = b.text
                P.save_settings(settings)
        if back.clicked(ev):
            return "back"
    _loop(screen, clock, draw, handle)


def leaderboard_screen(screen, clock):
    scores = P.load_scores()
    back = Button("Back", (140, 630, 200, 56))

    def draw():
        draw_text(screen, "Top 10", 44, GOLD, (W // 2, 50))
        heads = [("#", 30), ("Name", 80), ("Score", 270), ("Dist", 380)]
        for t, x in heads:
            draw_text(screen, t, 20, GRAY, (x, 110), center=False)
        if not scores:
            draw_text(screen, "No scores yet - go race!", 24, WHITE, (W // 2, 300))
        for i, s in enumerate(scores[:10]):
            y = 148 + i * 46
            col = GOLD if i == 0 else WHITE
            draw_text(screen, i + 1, 22, col, (30, y), center=False)
            draw_text(screen, s.get("name", "?"), 22, col, (80, y), center=False)
            draw_text(screen, s.get("score", 0), 22, col, (270, y), center=False)
            draw_text(screen, f'{s.get("distance", 0)} m', 22, col, (380, y), center=False)
        back.draw(screen)

    def handle(ev):
        if back.clicked(ev) or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
            return "back"
    _loop(screen, clock, draw, handle)


def game_over_screen(screen, clock, result, rank):
    retry = Button("Retry", (140, 450, 200, 56))
    menu = Button("Main Menu", (140, 530, 200, 56))

    def draw():
        title = "FINISH!" if result["finished"] else "GAME OVER"
        draw_text(screen, title, 56, GOLD if result["finished"] else (230, 70, 70), (W // 2, 120))
        draw_text(screen, result["reason"], 20, GRAY, (W // 2, 175))
        draw_text(screen, f'Score: {result["score"]}', 32, WHITE, (W // 2, 240))
        draw_text(screen, f'Distance: {result["distance"]} m', 26, WHITE, (W // 2, 290))
        draw_text(screen, f'Coins: {result["coins"]}', 26, WHITE, (W // 2, 335))
        if rank:
            draw_text(screen, f"Leaderboard rank: #{rank}", 24, GOLD, (W // 2, 390))
        retry.draw(screen)
        menu.draw(screen)

    def handle(ev):
        if retry.clicked(ev):
            return "retry"
        if menu.clicked(ev) or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
            return "menu"
    return _loop(screen, clock, draw, handle)
