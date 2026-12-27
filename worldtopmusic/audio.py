"""Native GStreamer 1.0 audio preview player for 30-second Apple Music previews."""

from __future__ import annotations

from typing import Callable, Optional

import gi

gi.require_version("Gst", "1.0")
from gi.repository import GLib, Gst  # noqa: E402

from worldtopmusic.models import Song  # noqa: E402

Gst.init(None)


class AudioPreviewPlayer:
    """Streams 30s audio previews smoothly over PipeWire/PulseAudio using GStreamer playbin."""

    def __init__(
        self,
        on_state_changed: Optional[Callable[[], None]] = None,
        on_progress: Optional[Callable[[float, float], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
    ) -> None:
        self._on_state_changed = on_state_changed
        self._on_progress = on_progress
        self._on_error = on_error

        self._playbin = Gst.ElementFactory.make("playbin", "worldtopmusic-preview")
        self._current_song: Optional[Song] = None
        self._is_playing: bool = False
        self._volume: float = 0.85
        self._progress_timer_id: Optional[int] = None

        if self._playbin is not None:
            self._playbin.set_property("volume", self._volume)
            bus = self._playbin.get_bus()
            bus.add_signal_watch()
            bus.connect("message::eos", self._on_eos)
            bus.connect("message::error", self._on_gst_error)

    @property
    def current_song(self) -> Optional[Song]:
        return self._current_song

    @property
    def is_playing(self) -> bool:
        return self._is_playing

    def set_volume(self, value: float) -> None:
        self._volume = max(0.0, min(1.0, float(value)))
        if self._playbin is not None:
            self._playbin.set_property("volume", self._volume)

    def toggle_song(self, song: Song) -> bool:
        if not song.preview_url or self._playbin is None:
            return False

        if self._current_song and self._current_song.id == song.id:
            if self._is_playing:
                self.pause()
            else:
                self.resume()
            return True

        self.play_song(song)
        return True

    def play_song(self, song: Song) -> None:
        if not song.preview_url or self._playbin is None:
            return
        self._playbin.set_state(Gst.State.NULL)
        self._current_song = song
        self._playbin.set_property("uri", song.preview_url)
        self._playbin.set_property("volume", self._volume)
        self._playbin.set_state(Gst.State.PLAYING)
        self._is_playing = True
        self._start_progress_timer()
        if self._on_state_changed:
            self._on_state_changed()

    def pause(self) -> None:
        if self._playbin is not None and self._is_playing:
            self._playbin.set_state(Gst.State.PAUSED)
            self._is_playing = False
            if self._on_state_changed:
                self._on_state_changed()

    def resume(self) -> None:
        if self._playbin is not None and self._current_song is not None and not self._is_playing:
            self._playbin.set_state(Gst.State.PLAYING)
            self._is_playing = True
            self._start_progress_timer()
            if self._on_state_changed:
                self._on_state_changed()

    def stop(self) -> None:
        self._stop_progress_timer()
        if self._playbin is not None:
            self._playbin.set_state(Gst.State.NULL)
        self._is_playing = False
        self._current_song = None
        if self._on_progress:
            self._on_progress(0.0, 30.0)
        if self._on_state_changed:
            self._on_state_changed()

    def _start_progress_timer(self) -> None:
        self._stop_progress_timer()
        self._progress_timer_id = GLib.timeout_add(200, self._poll_progress)

    def _stop_progress_timer(self) -> None:
        if self._progress_timer_id is not None:
            GLib.source_remove(self._progress_timer_id)
            self._progress_timer_id = None

    def _poll_progress(self) -> bool:
        if self._playbin is None or not self._is_playing:
            return self._current_song is not None
        ok_pos, pos_ns = self._playbin.query_position(Gst.Format.TIME)
        ok_dur, dur_ns = self._playbin.query_duration(Gst.Format.TIME)
        pos_s = (pos_ns / Gst.SECOND) if ok_pos and pos_ns >= 0 else 0.0
        dur_s = (dur_ns / Gst.SECOND) if ok_dur and dur_ns > 0 else 30.0
        if self._on_progress:
            self._on_progress(pos_s, dur_s)
        return True

    def _on_eos(self, _bus, _msg) -> None:
        self.stop()

    def _on_gst_error(self, _bus, msg) -> None:
        err, _debug = msg.parse_error()
        self.stop()
        if self._on_error:
            self._on_error(str(err))
