# Music Player with Keyboard Controller

| Key | Action |
|-----|--------|
| P | Play (or resume) |
| S | Stop |
| N | Next track |
| B | Previous track (Back) |
| Space | Pause / resume |
| Up / Down | Volume |
| Q | Quit |

Shows the current track name, its position in the playlist, and a progress bar
with elapsed / total time. The playlist is every `.wav`, `.mp3` or `.ogg` file
found in `music/` (subfolders included); it wraps around and auto-advances when a
track ends.

## Run
```bash
pip install -r ../requirements.txt
python main.py
```
`music/track1.wav` and `track2.wav` are generated sample tones - drop in your own files.
