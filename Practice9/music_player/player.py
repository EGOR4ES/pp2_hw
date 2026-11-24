"""player.py - playlist logic on top of pygame.mixer.music."""
import os

import pygame

SUPPORTED = (".wav", ".mp3", ".ogg")


class MusicPlayer:
    def __init__(self, music_dir):
        pygame.mixer.init()
        self.playlist = self._load_playlist(music_dir)
        self.index = 0
        self.playing = False
        self.paused = False
        self.volume = 0.7
        pygame.mixer.music.set_volume(self.volume)
        self.lengths = {}   # cache of track durations in seconds

    @staticmethod
    def _load_playlist(music_dir):
        """Collect every supported audio file in music_dir (and subfolders)."""
        tracks = []
        for root, _dirs, files in os.walk(music_dir):
            for name in files:
                if name.lower().endswith(SUPPORTED):
                    tracks.append(os.path.join(root, name))
        return sorted(tracks)

    # ---- track info -------------------------------------------------
    @property
    def current_track(self):
        return self.playlist[self.index] if self.playlist else None

    @property
    def current_name(self):
        return os.path.basename(self.current_track) if self.current_track else "No tracks found"

    def track_length(self):
        """Duration of the current track in seconds (None if unknown)."""
        path = self.current_track
        if path is None:
            return None
        if path not in self.lengths:
            try:
                self.lengths[path] = pygame.mixer.Sound(path).get_length()
            except pygame.error:
                self.lengths[path] = None
        return self.lengths[path]

    def position(self):
        """Seconds played so far in the current track."""
        if not self.playing:
            return 0.0
        return max(0, pygame.mixer.music.get_pos()) / 1000.0

    # ---- controls ---------------------------------------------------
    def play(self):
        if not self.playlist:
            return
        if self.paused:                       # resume
            pygame.mixer.music.unpause()
            self.paused = False
            return
        if self.playing:
            return
        try:
            pygame.mixer.music.load(self.current_track)
            pygame.mixer.music.play()
            self.playing = True
        except pygame.error as err:
            print(f"Cannot play {self.current_track}: {err}")

    def stop(self):
        pygame.mixer.music.stop()
        self.playing = False
        self.paused = False

    def toggle_pause(self):
        if self.playing and not self.paused:
            pygame.mixer.music.pause()
            self.paused = True
        elif self.paused:
            self.play()

    def _switch(self, step):
        """Move through the playlist (wraps around); keep playing if we were."""
        if not self.playlist:
            return
        was_playing = self.playing
        self.stop()
        self.index = (self.index + step) % len(self.playlist)
        if was_playing:
            self.play()

    def next(self):
        self._switch(+1)

    def previous(self):
        self._switch(-1)

    def change_volume(self, delta):
        self.volume = min(1.0, max(0.0, self.volume + delta))
        pygame.mixer.music.set_volume(self.volume)

    def update(self):
        """Call every frame: auto-advance when a track finishes."""
        if self.playing and not self.paused and not pygame.mixer.music.get_busy():
            self.next() if len(self.playlist) > 1 else self.stop()
            if len(self.playlist) > 1:
                self.play()
