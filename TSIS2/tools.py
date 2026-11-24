"""tools.py - drawing helpers for the Paint application.

Contains everything that touches pixels and has no UI state:
  * draw_stroke  - one segment of a freehand stroke (pencil / eraser)
  * draw_shape   - line, rectangle, square, circle, triangles, rhombus
  * flood_fill   - flood-fill using Surface.get_at() / set_at()
  * TextBox      - the text-tool editing state
  * save_canvas  - timestamped PNG saving
"""
import math
import os
from datetime import datetime

import pygame

# Tool identifiers (also the toolbar labels)
PENCIL, LINE, RECT, SQUARE, CIRCLE = "Pencil", "Line", "Rect", "Square", "Circle"
RTRI, ETRI, RHOMBUS = "R-Tri", "Eq-Tri", "Rhombus"
ERASER, FILL, TEXT = "Eraser", "Fill", "Text"

TOOL_ORDER = [PENCIL, LINE, RECT, SQUARE, CIRCLE, RTRI, ETRI, RHOMBUS, ERASER, FILL, TEXT]
SHAPE_TOOLS = {LINE, RECT, SQUARE, CIRCLE, RTRI, ETRI, RHOMBUS}   # drag-to-draw tools

BRUSH_SIZES = {1: 2, 2: 5, 3: 10}    # key / level -> thickness in px
ERASER_FACTOR = 4                    # eraser is a bit fatter than the pen


# ---------------------------------------------------------------- strokes
def draw_stroke(surface, color, p1, p2, size):
    """Draw a thick line from p1 to p2 with round ends (no gaps between segments)."""
    pygame.draw.line(surface, color, p1, p2, size)
    if size > 2:  # round caps hide the gaps pygame leaves at thick-line joins
        pygame.draw.circle(surface, color, p1, size // 2)
        pygame.draw.circle(surface, color, p2, size // 2)


# ----------------------------------------------------------------- shapes
def shape_points(tool, start, end):
    """Return the polygon vertices for a polygon tool dragged from start to end."""
    (x1, y1), (x2, y2) = start, end
    if tool == RTRI:       # right angle sits at the start-x / end-y corner
        return [(x1, y1), (x1, y2), (x2, y2)]
    if tool == ETRI:       # horizontal base at the start y, apex toward the mouse y
        base = abs(x2 - x1)
        height = base * math.sqrt(3) / 2
        direction = 1 if y2 > y1 else -1
        return [(x1, y1), (x2, y1), ((x1 + x2) / 2, y1 + direction * height)]
    if tool == RHOMBUS:    # diamond inscribed in the dragged bounding box
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        return [(cx, y1), (x2, cy), (cx, y2), (x1, cy)]
    raise ValueError(tool)


def draw_shape(surface, tool, color, start, end, size):
    """Draw `tool` between start and end. `size` is the outline thickness."""
    if start == end:
        return
    (x1, y1), (x2, y2) = start, end

    if tool == LINE:
        draw_stroke(surface, color, start, end, size)

    elif tool == RECT:
        rect = pygame.Rect(min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1))
        pygame.draw.rect(surface, color, rect, size)

    elif tool == SQUARE:
        side = min(abs(x2 - x1), abs(y2 - y1))
        sx = 1 if x2 >= x1 else -1
        sy = 1 if y2 >= y1 else -1
        ex, ey = x1 + sx * side, y1 + sy * side
        rect = pygame.Rect(min(x1, ex), min(y1, ey), side, side)
        pygame.draw.rect(surface, color, rect, size)

    elif tool == CIRCLE:           # centre = start, radius = distance to mouse
        radius = int(math.hypot(x2 - x1, y2 - y1))
        if radius >= 1:
            pygame.draw.circle(surface, color, start, radius, size)

    elif tool in (RTRI, ETRI, RHOMBUS):
        pygame.draw.polygon(surface, color, shape_points(tool, start, end), size)
        # polygon() leaves notches at the corners for thick lines: round them off
        if size > 2:
            for p in shape_points(tool, start, end):
                pygame.draw.circle(surface, color, (round(p[0]), round(p[1])), size // 2)


# -------------------------------------------------------------- flood fill
def flood_fill(surface, pos, new_color):
    """Fill the region containing `pos` with `new_color`.

    Uses Surface.get_at() / set_at() and an exact colour match, so the fill
    stops at any pixel of a different colour. Scanline version: fills a whole
    horizontal run at a time and only queues the rows above/below, which is
    much faster than a naive pixel-by-pixel stack.
    """
    w, h = surface.get_size()
    x, y = pos
    if not (0 <= x < w and 0 <= y < h):
        return
    target = tuple(surface.get_at((x, y)))[:3]
    new = tuple(new_color)[:3]
    if target == new:               # nothing to do (and avoids an infinite loop)
        return

    stack = [(x, y)]
    surface.lock()                  # locking makes get_at/set_at much faster
    try:
        while stack:
            x, y = stack.pop()
            while x > 0 and tuple(surface.get_at((x - 1, y)))[:3] == target:
                x -= 1              # slide to the left end of the run
            above = below = False
            while x < w and tuple(surface.get_at((x, y)))[:3] == target:
                surface.set_at((x, y), new)
                if y > 0:           # queue one seed per run in the row above
                    match = tuple(surface.get_at((x, y - 1)))[:3] == target
                    if match and not above:
                        stack.append((x, y - 1))
                    above = match
                if y < h - 1:       # ...and in the row below
                    match = tuple(surface.get_at((x, y + 1)))[:3] == target
                    if match and not below:
                        stack.append((x, y + 1))
                    below = match
                x += 1
    finally:
        surface.unlock()


# ---------------------------------------------------------------- text tool
class TextBox:
    """Editing state for the text tool: a position, the typed text, a font."""

    def __init__(self, pos, color, font_size):
        self.pos = pos
        self.color = color
        self.text = ""
        self.font = pygame.font.SysFont("arial", font_size)

    def handle_key(self, event):
        """Process a KEYDOWN. Returns 'commit', 'cancel' or None."""
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            return "commit"
        if event.key == pygame.K_ESCAPE:
            return "cancel"
        if event.key == pygame.K_BACKSPACE:
            self.text = self.text[:-1]
        elif event.unicode and event.unicode.isprintable():
            self.text += event.unicode
        return None

    def render(self, surface, show_cursor=False):
        """Draw the text (and optionally the blinking cursor) onto `surface`."""
        img = self.font.render(self.text, True, self.color)
        surface.blit(img, self.pos)
        if show_cursor:
            x = self.pos[0] + img.get_width() + 1
            pygame.draw.line(surface, self.color, (x, self.pos[1]),
                             (x, self.pos[1] + self.font.get_height()), 2)


# ------------------------------------------------------------------- saving
def save_canvas(surface, folder="."):
    """Save the canvas as paint_YYYYMMDD_HHMMSS.png and return the file path."""
    name = datetime.now().strftime("paint_%Y%m%d_%H%M%S.png")
    path = os.path.join(folder, name)
    pygame.image.save(surface, path)
    return path
