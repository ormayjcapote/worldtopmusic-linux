"""GTK4 / Libadwaita application entrypoint for WorldTopMusic on CachyOS."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, Gtk  # noqa: E402

from worldtopmusic import __app_id__  # noqa: E402
from worldtopmusic.config import AppConfig  # noqa: E402
from worldtopmusic.window import WorldTopMusicWindow  # noqa: E402

ICONS_DIR = Path(__file__).resolve().parent.parent / "assets" / "icons"


class WorldTopMusicApplication(Adw.Application):
    def __init__(self, demo: bool = False, lang: str | None = None) -> None:
        super().__init__(application_id=__app_id__, flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.demo = demo
        self.lang = lang
        self._window: WorldTopMusicWindow | None = None

    def do_activate(self) -> None:
        if self._window is None:
            display = Gdk.Display.get_default()
            if display is not None:
                Gtk.IconTheme.get_for_display(display).add_search_path(str(ICONS_DIR))

            cfg = AppConfig.load()
            if self.lang in ("es", "en"):
                cfg.language = self.lang
            self._window = WorldTopMusicWindow(self, cfg, demo_mode=self.demo)
            self._window.set_icon_name(__app_id__)
        self._window.present()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="worldtopmusic-linux",
        description="WorldTopMusic — Live Global Music Charts for CachyOS Linux (GTK4 + GStreamer).",
    )
    parser.add_argument("--demo", action="store_true", help="Run with offline sample chart data.")
    parser.add_argument("--lang", choices=("es", "en"), default=None, help="Interface language (es/en).")
    args, remaining = parser.parse_known_args(argv)

    app = WorldTopMusicApplication(demo=args.demo, lang=args.lang)
    return app.run([sys.argv[0], *remaining])
