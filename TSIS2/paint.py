"""paint.py - Paint application (TSIS 2: Extended Drawing Tools).

Tools      : Pencil, Line, Rect, Square, Circle, R-Tri, Eq-Tri, Rhombus,
             Eraser, Fill, Text
Brush size : keys 1 / 2 / 3 (2 px, 5 px, 10 px) or the size buttons
Colour     : click a swatch in the palette
Save       : Ctrl+S  -> paint_<timestamp>.png next to this file
Text       : click the canvas, type, Enter = confirm, Esc = cancel
"""
import os

import pygame

import tools
from tools import (BRUSH_SIZES, ERASER, ERASER_FACTOR, FILL, PENCIL, SHAPE_TOOLS,
                   TEXT, TOOL_ORDER)

WIDTH, HEIGHT = 1100, 720
TOOLBAR_H = 96
CANVAS_SIZE = (WIDTH, HEIGHT - TOOLBAR_H)
SAVE_DIR = os.path.dirname(os.path.abspath(__file__))

WHITE, BLACK = (255, 255, 255), (0, 0, 0)
BAR_BG, BTN_BG, BTN_ACTIVE, TEXT_COL = (45, 48, 56), (70, 74, 86), (60, 150, 230), (235, 235, 240)

PALETTE = [
    (0, 0, 0), (110, 110, 110), (255, 255, 255), (220, 30, 30),
    (255, 140, 0), (250, 220, 20), (40, 170, 60), (140, 220, 40),
    (0, 190, 200), (30, 90, 220), (20, 30, 120), (140, 50, 190),
    (230, 60, 170), (255, 170, 190), (130, 80, 40), (0, 120, 110),
]
TEXT_SIZES = {2: 20, 5: 30, 10: 44}   # font height follows the brush size


class PaintApp:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Paint")
        self.canvas = pygame.Surface(CANVAS_SIZE)
        self.canvas.fill(WHITE)

        self.font = pygame.font.SysFont("arial", 16)
        self.small = pygame.font.SysFont("arial", 14)

        self.tool = PENCIL
        self.color = BLACK
        self.size = BRUSH_SIZES[2]

        self.drawing = False       # mouse button currently held on the canvas
        self.start = (0, 0)        # drag start (canvas coordinates)
        self.last = (0, 0)         # previous mouse position (for pencil/eraser)
        self.current = (0, 0)      # current mouse position (canvas coordinates)
        self.text_box = None

        self.status, self.status_until = "", 0
        self._build_toolbar()

    # ------------------------------------------------------------ toolbar
    def _build_toolbar(self):
        self.tool_buttons = []
        for i, name in enumerate(TOOL_ORDER):
            self.tool_buttons.append((pygame.Rect(10 + i * 98, 8, 92, 34), name))
        self.size_buttons = [(pygame.Rect(10 + i * 56, 52, 50, 34), level)
                             for i, level in enumerate(BRUSH_SIZES)]
        self.swatches = [(pygame.Rect(200 + i * 30, 56, 26, 26), c)
                         for i, c in enumerate(PALETTE)]

    def _say(self, message):
        self.status, self.status_until = message, pygame.time.get_ticks() + 3000

    # ------------------------------------------------------------- events
    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            self._on_key(event)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._on_press(event.pos)
        elif event.type == pygame.MOUSEMOTION:
            self._on_motion(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._on_release(event.pos)

    @staticmethod
    def _to_canvas(pos):
        return pos[0], pos[1] - TOOLBAR_H

    def _on_key(self, event):
        ctrl = event.mod & (pygame.KMOD_CTRL | pygame.KMOD_META)
        if ctrl and event.key == pygame.K_s:                 # Ctrl+S always saves
            self.save()
            return
        if self.text_box:                                    # typing: keys go to the text
            result = self.text_box.handle_key(event)
            if result == "commit":
                self._commit_text()
            elif result == "cancel":
                self.text_box = None
            return
        if event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
            self.size = BRUSH_SIZES[int(event.unicode)]

    def _on_press(self, pos):
        if pos[1] < TOOLBAR_H:
            self._click_toolbar(pos)
            return
        p = self._to_canvas(pos)

        if self.tool == TEXT:
            self._commit_text()                              # finish any previous text first
            self.text_box = tools.TextBox(p, self.color, TEXT_SIZES[self.size])
        elif self.tool == FILL:
            tools.flood_fill(self.canvas, p, self.color)
        else:
            self.drawing = True
            self.start = self.last = self.current = p
            if self.tool in (PENCIL, ERASER):                # make a single click leave a dot
                colour, width = self._stroke_style()
                tools.draw_stroke(self.canvas, colour, p, p, width)

    def _on_motion(self, pos):
        if not self.drawing:
            return
        p = self._to_canvas(pos)
        self.current = p
        if self.tool in (PENCIL, ERASER):                    # draw between consecutive positions
            colour, width = self._stroke_style()
            tools.draw_stroke(self.canvas, colour, self.last, p, width)
            self.last = p

    def _on_release(self, pos):
        if not self.drawing:
            return
        self.drawing = False
        if self.tool in SHAPE_TOOLS:
            tools.draw_shape(self.canvas, self.tool, self.color,
                             self.start, self._to_canvas(pos), self.size)

    def _stroke_style(self):
        if self.tool == ERASER:
            return WHITE, self.size * ERASER_FACTOR
        return self.color, self.size

    def _click_toolbar(self, pos):
        self._commit_text()                                  # changing anything confirms the text
        for rect, name in self.tool_buttons:
            if rect.collidepoint(pos):
                self.tool = name
                return
        for rect, level in self.size_buttons:
            if rect.collidepoint(pos):
                self.size = BRUSH_SIZES[level]
                return
        for rect, colour in self.swatches:
            if rect.collidepoint(pos):
                self.color = colour
                return

    def _commit_text(self):
        """Render the pending text permanently onto the canvas."""
        if self.text_box and self.text_box.text:
            self.text_box.render(self.canvas)
        self.text_box = None

    def save(self):
        path = tools.save_canvas(self.canvas, SAVE_DIR)
        self._say(f"Saved {os.path.basename(path)}")

    # ------------------------------------------------------------ drawing
    def draw(self):
        self.screen.fill(BAR_BG)

        # Canvas, with a live preview of a shape that is being dragged
        view = self.canvas
        if self.drawing and self.tool in SHAPE_TOOLS:
            view = self.canvas.copy()
            tools.draw_shape(view, self.tool, self.color, self.start, self.current, self.size)
        elif self.text_box:
            view = self.canvas.copy()
            self.text_box.render(view, show_cursor=(pygame.time.get_ticks() // 500) % 2 == 0)
        self.screen.blit(view, (0, TOOLBAR_H))

        self._draw_toolbar()
        pygame.display.flip()

    def _draw_toolbar(self):
        pygame.draw.rect(self.screen, BAR_BG, (0, 0, WIDTH, TOOLBAR_H))
        for rect, name in self.tool_buttons:
            pygame.draw.rect(self.screen, BTN_ACTIVE if name == self.tool else BTN_BG, rect, border_radius=6)
            label = self.font.render(name, True, TEXT_COL)
            self.screen.blit(label, label.get_rect(center=rect.center))

        for rect, level in self.size_buttons:
            px = BRUSH_SIZES[level]
            pygame.draw.rect(self.screen, BTN_ACTIVE if px == self.size else BTN_BG, rect, border_radius=6)
            pygame.draw.circle(self.screen, TEXT_COL, rect.center, max(1, px // 2))
            num = self.small.render(str(level), True, TEXT_COL)
            self.screen.blit(num, (rect.x + 4, rect.y + 2))

        for rect, colour in self.swatches:
            pygame.draw.rect(self.screen, colour, rect)
            border = (255, 255, 255) if colour == self.color else (20, 20, 20)
            pygame.draw.rect(self.screen, border, rect, 3 if colour == self.color else 1)

        pygame.draw.rect(self.screen, self.color, (700, 52, 40, 34))          # current colour
        pygame.draw.rect(self.screen, TEXT_COL, (700, 52, 40, 34), 2)

        hint = "1/2/3 size   Ctrl+S save   Text: Enter ok / Esc cancel"
        self.screen.blit(self.small.render(hint, True, (150, 155, 170)), (755, 52))
        if pygame.time.get_ticks() < self.status_until:
            self.screen.blit(self.font.render(self.status, True, (120, 220, 140)), (755, 70))


def main():
    pygame.init()
    app = PaintApp()
    clock = pygame.time.Clock()
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            else:
                app.handle_event(event)
        app.draw()
        clock.tick(60)
    pygame.quit()


if __name__ == "__main__":
    main()
