"""Apple / iTunes RSS chart fetcher, artwork disk cache, and offline demo fallback."""

from __future__ import annotations

import hashlib
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from worldtopmusic.models import ChartType, Country, Song

CACHE_DIR = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "worldtopmusic-linux" / "artwork"
USER_AGENT = "WorldTopMusic-CachyOS/1.0 (+https://github.com/ormayjcapote/WorldTopMusic)"


def parse_itunes_rss(payload: Dict, cache_key: str, lang: str = "es") -> List[Song]:
    """Parse Apple / iTunes RSS JSON feed into a ranked list of Song models."""
    feed = payload.get("feed") or {}
    entries = feed.get("entry") or []
    if isinstance(entries, dict):
        entries = [entries]

    songs: List[Song] = []
    default_genre = "Music" if lang == "en" else "Música"

    for idx, entry in enumerate(entries, start=1):
        id_obj = entry.get("id") or {}
        im_id = (id_obj.get("attributes") or {}).get("im:id") or f"{cache_key}-{idx}"

        title = (entry.get("im:name") or {}).get("label") or ""
        artist = (entry.get("im:artist") or {}).get("label") or ""
        album = ((entry.get("im:collection") or {}).get("im:name") or {}).get("label") or ""
        genre = ((entry.get("category") or {}).get("attributes") or {}).get("label") or default_genre

        images = entry.get("im:image") or []
        if isinstance(images, dict):
            images = [images]
        raw_art = images[-1].get("label", "") if images else ""
        high_res_art = raw_art.replace("170x170bb", "600x600bb") if raw_art else None

        links = entry.get("link") or []
        if isinstance(links, dict):
            links = [links]

        preview_url: Optional[str] = None
        store_url: Optional[str] = None
        for lnk in links:
            attrs = lnk.get("attributes") or {}
            ltype = attrs.get("type") or ""
            rel = attrs.get("rel") or ""
            href = attrs.get("href")
            if "audio" in ltype and href and not preview_url:
                preview_url = href
            if rel == "alternate" and href and not store_url:
                store_url = href

        songs.append(
            Song(
                id=str(im_id),
                rank=idx,
                title=title,
                artist=artist,
                album=album,
                genre=genre,
                artwork_url=high_res_art,
                preview_url=preview_url,
                apple_music_url=store_url,
            )
        )
    return songs


def demo_songs_for(country: Country, chart_type: ChartType) -> List[Song]:
    """Curated demo tracks for offline testing and visual verification (--demo)."""
    samples = [
        ("Die With A Smile", "Lady Gaga & Bruno Mars", "Mayhem", "Pop"),
        ("DtMF", "Bad Bunny", "DeBÍ TiRAR MáS FOToS", "Latin"),
        ("APT.", "ROSÉ & Bruno Mars", "rosie", "Pop"),
        ("Birds of a Feather", "Billie Eilish", "HIT ME HARD AND SOFT", "Alternative"),
        ("Not Like Us", "Kendrick Lamar", "Not Like Us - Single", "Hip-Hop/Rap"),
        ("Espresso", "Sabrina Carpenter", "Short n' Sweet", "Pop"),
        ("Si Antes Te Hubiera Conocido", "KAROL G", "Tropicoqueta", "Latin"),
        ("Timeless", "The Weeknd & Playboi Carti", "Hurry Up Tomorrow", "R&B/Soul"),
        ("Blinding Lights", "The Weeknd", "After Hours", "Pop"),
        ("Bling-Bang-Bang-Born", "Creepy Nuts", "LEGION", "Hip-Hop/Rap"),
    ]
    return [
        Song(
            id=f"demo-{country.id}-{chart_type.id}-{idx}",
            rank=idx,
            title=title,
            artist=artist,
            album=album,
            genre=genre,
            artwork_url=None,
            preview_url=None,
            apple_music_url=f"https://music.apple.com/{country.id}/search?term={title.replace(' ', '+')}",
        )
        for idx, (title, artist, album, genre) in enumerate(samples, start=1)
    ]


class ChartClient:
    """Fetches and caches live global charts and album artwork."""

    def __init__(self, timeout: float = 12.0) -> None:
        self.timeout = timeout
        self._chart_cache: Dict[str, List[Song]] = {}

    def fetch_chart(
        self,
        chart_type: ChartType,
        country: Country,
        lang: str = "es",
        force_refresh: bool = False,
    ) -> Tuple[List[Song], Optional[str]]:
        cache_key = f"{country.id}-{chart_type.id}"
        if not force_refresh and cache_key in self._chart_cache:
            return self._chart_cache[cache_key], None

        url = f"https://itunes.apple.com/{country.id}/rss/{chart_type.feed_path}/json"
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                if not (200 <= resp.status < 300):
                    return [], f"HTTP {resp.status}"
                raw = resp.read()
            payload = json.loads(raw.decode("utf-8"))
            songs = parse_itunes_rss(payload, cache_key=cache_key, lang=lang)
            self._chart_cache[cache_key] = songs
            return songs, None
        except (urllib.error.URLError, OSError, json.JSONDecodeError) as exc:
            return [], str(exc)

    def fetch_artwork_bytes(self, url: str) -> Optional[bytes]:
        if not url:
            return None
        digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
        cached_path = CACHE_DIR / f"{digest}.img"
        try:
            if cached_path.exists() and cached_path.stat().st_size > 128:
                return cached_path.read_bytes()
        except OSError:
            pass

        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=10.0) as resp:
                data = resp.read()
            if data:
                try:
                    CACHE_DIR.mkdir(parents=True, exist_ok=True)
                    cached_path.write_bytes(data)
                except OSError:
                    pass
                return data
        except (urllib.error.URLError, OSError):
            return None
        return None
