"""Persistent user configuration and Spanish/English localization for WorldTopMusic."""

from __future__ import annotations

import json
import locale
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict

CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "worldtopmusic-linux"
CONFIG_PATH = CONFIG_DIR / "config.json"


def detect_system_language() -> str:
    for var in ("LC_ALL", "LC_MESSAGES", "LANG"):
        val = os.environ.get(var, "").lower()
        if val.startswith("es"):
            return "es"
        if val.startswith("en"):
            return "en"
    try:
        loc = (locale.getlocale()[0] or "").lower()
        if loc.startswith("en"):
            return "en"
    except Exception:
        pass
    return "es"


STRINGS: Dict[str, Dict[str, str]] = {
    "es": {
        "window_title": "WorldTopMusic — Rankings Musicales Globales",
        "brand_sub": "Rankings en Vivo · v{version}",
        "search_country": "Buscar país…",
        "search_songs": "Filtrar canciones o artistas…",
        "countries_hdr": "PAÍSES ({count})",
        "btn_refresh": "Actualizar",
        "tip_refresh": "Recargar ranking en tiempo real desde Apple / iTunes RSS",
        "btn_theme_light": "Claro",
        "btn_theme_dark": "Oscuro",
        "btn_lang_switch": "EN",
        "btn_donate": "♥ Donar",
        "btn_donate_sidebar": "♥ Apoyar por PayPal",
        "loading_chart": "Cargando {chart} de {country}…",
        "songs_count": "{count} temas",
        "btn_preview": "Escuchar 30s",
        "btn_pause": "Pausar",
        "btn_no_preview": "Sin vista previa",
        "btn_platforms": "17 Plataformas",
        "now_playing": "Reproduciendo vista previa (30s)",
        "paused_preview": "Vista previa en pausa",
        "btn_stop": "Detener",
        "tier_all": "Todas (17)",
        "tier_free": "Gratis (7)",
        "tier_paid": "Pago / Premium (10)",
        "stream_dialog_title": "Reproducir en 17 Plataformas",
        "stream_dialog_sub": "Elige tu servicio de streaming favorito para abrir esta canción:",
        "btn_open": "Abrir",
        "toast_opening": "Abriendo «{title}» en {service}…",
        "toast_lang": "Idioma cambiado a Español.",
        "toast_refreshed": "Ranking actualizado.",
        "toast_audio_err": "No se pudo reproducir la vista previa: {err}",
        "toast_copied": "Copiado: {email}",
        "toast_paypal": "Abriendo PayPal en tu navegador… ¡Gracias por tu apoyo!",
        "err_network": "No se pudo cargar {chart} de {country}. Verifica tu conexión a internet.",
        "err_empty": "Esta lista no tiene resultados disponibles para {country}.",
        "btn_retry": "Reintentar",
        "btn_demo_load": "Cargar Vista Demo",
        "demo_badge": "Demo",
        "live_badge": "En Vivo",
        "donate_title": "Apoyar a WorldTopMusic",
        "donate_header": "Donar al desarrollador",
        "donate_heading": "Apoya WorldTopMusic para CachyOS",
        "donate_desc": "Si disfrutas explorando rankings musicales globales gratis y sin anuncios, puedes invitar un café al desarrollador por PayPal.",
        "donate_free": "Libre",
        "donate_account": "Cuenta PayPal",
        "donate_copy": "Copiar",
        "donate_cta": "Donar con PayPal",
    },
    "en": {
        "window_title": "WorldTopMusic — Global Music Charts",
        "brand_sub": "Live Global Charts · v{version}",
        "search_country": "Search country…",
        "search_songs": "Filter songs or artists…",
        "countries_hdr": "COUNTRIES ({count})",
        "btn_refresh": "Refresh",
        "tip_refresh": "Reload live chart from Apple / iTunes RSS",
        "btn_theme_light": "Light",
        "btn_theme_dark": "Dark",
        "btn_lang_switch": "ES",
        "btn_donate": "♥ Donate",
        "btn_donate_sidebar": "♥ Support via PayPal",
        "loading_chart": "Loading {chart} for {country}…",
        "songs_count": "{count} tracks",
        "btn_preview": "30s Preview",
        "btn_pause": "Pause",
        "btn_no_preview": "No preview",
        "btn_platforms": "17 Services",
        "now_playing": "Playing 30s preview",
        "paused_preview": "Preview paused",
        "btn_stop": "Stop",
        "tier_all": "All (17)",
        "tier_free": "Free (7)",
        "tier_paid": "Paid / Premium (10)",
        "stream_dialog_title": "Play on 17 Streaming Services",
        "stream_dialog_sub": "Choose your favorite streaming platform to open this track:",
        "btn_open": "Open",
        "toast_opening": "Opening “{title}” on {service}…",
        "toast_lang": "Language switched to English.",
        "toast_refreshed": "Chart refreshed.",
        "toast_audio_err": "Could not play audio preview: {err}",
        "toast_copied": "Copied: {email}",
        "toast_paypal": "Opening PayPal in your browser… Thank you for your support!",
        "err_network": "Could not load {chart} for {country}. Check your internet connection.",
        "err_empty": "This chart has no available results for {country}.",
        "btn_retry": "Retry",
        "btn_demo_load": "Load Demo Chart",
        "demo_badge": "Demo",
        "live_badge": "Live",
        "donate_title": "Support WorldTopMusic",
        "donate_header": "Support the Developer",
        "donate_heading": "Support WorldTopMusic for CachyOS",
        "donate_desc": "If you enjoy exploring global music charts for free with zero ads, you can buy the developer a coffee via PayPal.",
        "donate_free": "Custom",
        "donate_account": "PayPal Account",
        "donate_copy": "Copy",
        "donate_cta": "Donate with PayPal",
    },
}


def tr(lang: str, key: str, **kwargs) -> str:
    table = STRINGS["en"] if lang == "en" else STRINGS["es"]
    txt = table.get(key) or STRINGS["es"].get(key) or key
    return txt.format(**kwargs) if kwargs else txt


@dataclass
class AppConfig:
    theme: str = "dark"
    language: str = field(default_factory=detect_system_language)
    country_id: str = "us"
    chart_type_id: str = "top10Songs"
    region_id: str = "all"
    volume: float = 0.85

    def save(self, path: Path = CONFIG_PATH) -> bool:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(asdict(self), indent=2, ensure_ascii=False), encoding="utf-8")
            tmp.replace(path)
            return True
        except OSError:
            return False

    @classmethod
    def load(cls, path: Path = CONFIG_PATH) -> "AppConfig":
        if not path.exists():
            return cls()
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            valid = {f.name for f in cls.__dataclass_fields__.values()}  # type: ignore[attr-defined]
            return cls(**{k: v for k, v in raw.items() if k in valid})
        except Exception:
            return cls()
