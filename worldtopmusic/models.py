"""Core domain models for WorldTopMusic: 29 countries, 6 regions, 10 charts, 17 streaming services."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from urllib.parse import quote


@dataclass(frozen=True)
class Region:
    id: str
    name_es: str
    name_en: str

    def title(self, lang: str) -> str:
        return self.name_en if lang == "en" else self.name_es


REGIONS: Tuple[Region, ...] = (
    Region("all", "Todos", "All"),
    Region("americas", "América", "Americas"),
    Region("europe", "Europa", "Europe"),
    Region("asia", "Asia", "Asia"),
    Region("oceania", "Oceanía", "Oceania"),
    Region("africa", "África", "Africa"),
)


@dataclass(frozen=True)
class Country:
    id: str  # ISO 3166-1 alpha-2 lowercase
    name_es: str
    name_en: str
    flag: str
    region: str

    def name(self, lang: str) -> str:
        return self.name_en if lang == "en" else self.name_es


COUNTRIES: Tuple[Country, ...] = (
    # Americas (10)
    Country("us", "Estados Unidos", "United States", "🇺🇸", "americas"),
    Country("mx", "México", "Mexico", "🇲🇽", "americas"),
    Country("co", "Colombia", "Colombia", "🇨🇴", "americas"),
    Country("ar", "Argentina", "Argentina", "🇦🇷", "americas"),
    Country("br", "Brasil", "Brazil", "🇧🇷", "americas"),
    Country("cl", "Chile", "Chile", "🇨🇱", "americas"),
    Country("pe", "Perú", "Peru", "🇵🇪", "americas"),
    Country("ca", "Canadá", "Canada", "🇨🇦", "americas"),
    Country("do", "República Dominicana", "Dominican Republic", "🇩🇴", "americas"),
    Country("ec", "Ecuador", "Ecuador", "🇪🇨", "americas"),
    # Europe (8)
    Country("es", "España", "Spain", "🇪🇸", "europe"),
    Country("gb", "Reino Unido", "United Kingdom", "🇬🇧", "europe"),
    Country("fr", "Francia", "France", "🇫🇷", "europe"),
    Country("de", "Alemania", "Germany", "🇩🇪", "europe"),
    Country("it", "Italia", "Italy", "🇮🇹", "europe"),
    Country("pt", "Portugal", "Portugal", "🇵🇹", "europe"),
    Country("nl", "Países Bajos", "Netherlands", "🇳🇱", "europe"),
    Country("se", "Suecia", "Sweden", "🇸🇪", "europe"),
    # Asia (6)
    Country("jp", "Japón", "Japan", "🇯🇵", "asia"),
    Country("kr", "Corea del Sur", "South Korea", "🇰🇷", "asia"),
    Country("in", "India", "India", "🇮🇳", "asia"),
    Country("ph", "Filipinas", "Philippines", "🇵🇭", "asia"),
    Country("id", "Indonesia", "Indonesia", "🇮🇩", "asia"),
    Country("th", "Tailandia", "Thailand", "🇹🇭", "asia"),
    # Oceania (2)
    Country("au", "Australia", "Australia", "🇦🇺", "oceania"),
    Country("nz", "Nueva Zelanda", "New Zealand", "🇳🇿", "oceania"),
    # Africa (3)
    Country("za", "Sudáfrica", "South Africa", "🇿🇦", "africa"),
    Country("ng", "Nigeria", "Nigeria", "🇳🇬", "africa"),
    Country("eg", "Egipto", "Egypt", "🇪🇬", "africa"),
)

COUNTRY_BY_ID: Dict[str, Country] = {c.id: c for c in COUNTRIES}


@dataclass(frozen=True)
class ChartType:
    id: str
    feed_path: str
    title_es: str
    title_en: str

    def title(self, lang: str) -> str:
        return self.title_en if lang == "en" else self.title_es


CHART_TYPES: Tuple[ChartType, ...] = (
    ChartType("top10Songs", "topsongs/limit=10", "Top 10 Canciones", "Top 10 Songs"),
    ChartType("top25Songs", "topsongs/limit=25", "Top 25 Canciones", "Top 25 Songs"),
    ChartType("top50Songs", "topsongs/limit=50", "Top 50 Canciones", "Top 50 Songs"),
    ChartType("top10Albums", "topalbums/limit=10", "Top 10 Álbumes", "Top 10 Albums"),
    ChartType("top10MusicVideos", "topmusicvideos/limit=10", "Top 10 Videos", "Top 10 Videos"),
    ChartType("top10Pop", "topsongs/limit=10/genre=14", "Top 10 Pop", "Top 10 Pop"),
    ChartType("top10Latin", "topsongs/limit=10/genre=12", "Top 10 Latino", "Top 10 Latin"),
    ChartType("top10HipHop", "topsongs/limit=10/genre=18", "Top 10 Hip-Hop", "Top 10 Hip-Hop"),
    ChartType("top10Rock", "topsongs/limit=10/genre=21", "Top 10 Rock", "Top 10 Rock"),
    ChartType("top10Electronic", "topsongs/limit=10/genre=7", "Top 10 Electrónica", "Top 10 Electronic"),
)

CHART_BY_ID: Dict[str, ChartType] = {ct.id: ct for ct in CHART_TYPES}


@dataclass(frozen=True)
class Song:
    id: str
    rank: int
    title: str
    artist: str
    album: str
    genre: str
    artwork_url: Optional[str] = None
    preview_url: Optional[str] = None
    apple_music_url: Optional[str] = None

    @property
    def search_query(self) -> str:
        return f"{self.title} {self.artist}".strip()


@dataclass(frozen=True)
class StreamingService:
    id: str
    name: str
    tier: str  # "free" | "paid"
    badge_es: str
    badge_en: str
    color_hex: str
    url_template: str

    def badge(self, lang: str) -> str:
        return self.badge_en if lang == "en" else self.badge_es

    def url_for(self, song: Song) -> str:
        if self.id == "apple_music" and song.apple_music_url:
            return song.apple_music_url
        encoded = quote(song.search_query)
        return self.url_template.format(q=encoded)


STREAMING_SERVICES: Tuple[StreamingService, ...] = (
    # Free tier / free access without subscription (7)
    StreamingService("youtube", "YouTube", "free", "Gratis", "Free", "#FF2A2A", "https://www.youtube.com/results?search_query={q}"),
    StreamingService("youtube_music", "YouTube Music", "free", "Gratis / Premium", "Free / Premium", "#F22640", "https://music.youtube.com/search?q={q}"),
    StreamingService("soundcloud", "SoundCloud", "free", "Gratis", "Free", "#FF6B00", "https://soundcloud.com/search?q={q}"),
    StreamingService("audiomack", "Audiomack", "free", "Gratis", "Free", "#FFA600", "https://audiomack.com/search?q={q}"),
    StreamingService("bandcamp", "Bandcamp", "free", "Gratis", "Free", "#1F9EC2", "https://bandcamp.com/search?q={q}"),
    StreamingService("mixcloud", "Mixcloud", "free", "Gratis", "Free", "#523DC7", "https://www.mixcloud.com/search/?q={q}"),
    StreamingService("shazam", "Shazam", "free", "Gratis", "Free", "#0088FF", "https://www.shazam.com/search?q={q}"),
    # Paid / Freemium streaming platforms (10)
    StreamingService("spotify", "Spotify", "paid", "Pago / Gratis", "Paid / Free", "#1DB954", "https://open.spotify.com/search/{q}"),
    StreamingService("apple_music", "Apple Music", "paid", "Pago", "Paid", "#FA2D48", "https://music.apple.com/search?term={q}"),
    StreamingService("amazon_music", "Amazon Music", "paid", "Pago", "Paid", "#00A8E1", "https://music.amazon.com/search/{q}"),
    StreamingService("tidal", "TIDAL", "paid", "Pago", "Paid", "#00FFFF", "https://listen.tidal.com/search?q={q}"),
    StreamingService("deezer", "Deezer", "paid", "Pago / Gratis", "Paid / Free", "#A238FF", "https://www.deezer.com/search/{q}"),
    StreamingService("qobuz", "Qobuz", "paid", "Pago", "Paid", "#2673D9", "https://play.qobuz.com/search/tracks/{q}"),
    StreamingService("pandora", "Pandora", "paid", "Pago / Gratis", "Paid / Free", "#2461F2", "https://www.pandora.com/search/{q}/all"),
    StreamingService("napster", "Napster", "paid", "Pago", "Paid", "#3340BF", "https://web.napster.com/search?query={q}"),
    StreamingService("anghami", "Anghami", "paid", "Pago / Gratis", "Paid / Free", "#9433E0", "https://play.anghami.com/search/{q}"),
    StreamingService("jiosaavn", "JioSaavn", "paid", "Pago / Gratis", "Paid / Free", "#29B8A6", "https://www.jiosaavn.com/search/song/{q}"),
)

SERVICE_BY_ID: Dict[str, StreamingService] = {s.id: s for s in STREAMING_SERVICES}


def filter_countries(region_id: str, query: str, lang: str) -> List[Country]:
    q = query.strip().lower()
    result = []
    for c in COUNTRIES:
        if region_id != "all" and c.region != region_id:
            continue
        if q and q not in c.name_es.lower() and q not in c.name_en.lower() and q not in c.id:
            continue
        result.append(c)
    return result
