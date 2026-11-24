# Mickey's Clock

A clock that shows the system **minutes and seconds** using Mickey's hands.

- Right hand = minutes hand
- Left hand = seconds hand (mirrored image)

## Run
```bash
pip install -r ../requirements.txt
python main.py
```
Press **Q** or **Esc** to quit.

## Notes
- `images/mickey_hand.png` must point **up** with its pivot at the bottom centre.
  The included image is a simple placeholder glove-hand; replace it with your own
  Mickey hand graphic (keep the same orientation).
- Rotation is done with `pygame.transform.rotate()` around a pivot (see `blit_rotate` in `clock.py`).
- Leap seconds (`tm_sec` = 60/61) are clamped to 59.
