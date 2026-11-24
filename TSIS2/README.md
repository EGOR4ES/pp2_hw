# TSIS 2 - Paint Application (Extended Drawing Tools)

Built with Pygame only.

## Run
```bash
pip install -r requirements.txt
python paint.py
```

## Features
| Feature | How |
|---------|-----|
| Pencil | drag with the mouse (`pygame.draw.line` between consecutive positions) |
| Straight line | press, drag (live preview), release |
| Rect, Square, Circle, Right triangle, Equilateral triangle, Rhombus | press, drag (live preview), release |
| Eraser | drag (4x the brush thickness) |
| Brush size | keys `1` / `2` / `3` or toolbar buttons = 2 / 5 / 10 px; applies to every tool |
| Fill | click inside a region; exact colour match, uses `get_at()` / `set_at()` |
| Colour | click a palette swatch |
| Text | click canvas, type, `Enter` confirms, `Esc` cancels (font size follows brush size) |
| Save | `Ctrl+S` -> `paint_YYYYMMDD_HHMMSS.png` |

## Files
- `paint.py` - window, toolbar, event handling
- `tools.py` - drawing functions, flood fill, text box, saving
- `assets/` - reserved for icons/fonts (none used; system font via `pygame.font.SysFont`)
