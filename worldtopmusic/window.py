"""Main Apple Music-inspired GTK4 / Libadwaita window for WorldTopMusic on CachyOS."""

from __future__ import annotations

import math
import threading
import webbrowser
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cairo
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Adw, Gdk, GdkPixbuf, GLib, Gtk  # noqa: E402

from worldtopmusic import (  # noqa: E402
    DEVELOPER_PAYPAL_EMAIL,
    __app_name__,
    __version__,
    build_paypal_donate_url,
)
from worldtopmusic.audio import AudioPreviewPlayer  # noqa: E402
from worldtopmusic.charts import ChartClient, demo_songs_for  # noqa: E402
from worldtopmusic.config import AppConfig, tr  # noqa: E402
from worldtopmusic.models import (  # noqa: E402
    CHART_BY_ID,
    CHART_TYPES,
    COUNTRY_BY_ID,
    REGIONS,
    SERVICE_BY_ID,
    STREAMING_SERVICES,
    ChartType,
    Country,
    Song,
    StreamingService,
    filter_countries,
)
from worldtopmusic.styles import DARK_CSS, LIGHT_CSS  # noqa: E402

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets" / "icons"

ACCENT_GRADIENTS: List[Tuple[Tuple[float, float, float], Tuple[float, float, float]]] = [
    ((0.98, 0.18, 0.28), (1.0, 0.45, 0.35)),
    ((0.04, 0.52, 1.0), (0.35, 0.78, 0.98)),
    ((0.55, 0.28, 0.95), (0.92, 0.30, 0.65)),
    ((0.18, 0.80, 0.44), (0.10, 0.65, 0.78)),
    ((1.0, 0.58, 0.04), (1.0, 0.30, 0.40)),
]


def _round_rect(cr: cairo.Context, x: float, y: float, w: float, h: float, r: float) -> None:
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


class RoundedArtworkWidget(Gtk.DrawingArea):
    """Crisp rounded Apple Music-style album artwork thumbnail with gradient placeholder."""

    def __init__(self, rank: int, size: int = 56) -> None:
        super().__init__()
        self._size = size
        self._rank = rank
        self._pixbuf: Optional[GdkPixbuf.Pixbuf] = None
        self.set_content_width(size)
        self.set_content_height(size)
        self.set_draw_func(self._on_draw)

    def set_pixbuf(self, pixbuf: Optional[GdkPixbuf.Pixbuf]) -> None:
        self._pixbuf = pixbuf
        self.queue_draw()

    def _on_draw(self, _area: Gtk.DrawingArea, cr: cairo.Context, width: int, height: int) -> None:
        cr.set_antialias(cairo.ANTIALIAS_BEST)
        _round_rect(cr, 0, 0, width, height, 11.0)
        cr.clip()

        if self._pixbuf is not None:
            Gdk.cairo_set_source_pixbuf(cr, self._pixbuf, 0, 0)
            cr.paint()
        else:
            c1, c2 = ACCENT_GRADIENTS[(self._rank - 1) % len(ACCENT_GRADIENTS)]
            grad = cairo.LinearGradient(0, 0, width, height)
            grad.add_color_stop_rgb(0.0, *c1)
            grad.add_color_stop_rgb(1.0, *c2)
            cr.set_source(grad)
            cr.paint()

            # Pure vector Apple Music beamed eighth-note glyph (zero missing-font risk)
            cr.set_source_rgba(1.0, 1.0, 1.0, 0.90)
            s = width / 56.0
            # Two stems + slanted top beam
            cr.set_line_width(3.2 * s)
            cr.set_line_cap(cairo.LINE_CAP_ROUND)
            cr.move_to(22.5 * s, 36.0 * s)
            cr.line_to(22.5 * s, 18.5 * s)
            cr.move_to(37.5 * s, 33.0 * s)
            cr.line_to(37.5 * s, 15.5 * s)
            cr.stroke()
            cr.move_to(21.5 * s, 18.5 * s)
            cr.line_to(38.5 * s, 15.0 * s)
            cr.line_to(38.5 * s, 19.5 * s)
            cr.line_to(21.5 * s, 23.0 * s)
            cr.close_path()
            cr.fill()
            # Two tilted note heads
            for nx, ny in ((18.5 * s, 36.5 * s), (33.5 * s, 33.5 * s)):
                cr.save()
                cr.translate(nx, ny)
                cr.rotate(-0.32)
                cr.scale(1.0, 0.76)
                cr.arc(0, 0, 5.2 * s, 0, 2 * math.pi)
                cr.fill()
                cr.restore()

        _round_rect(cr, 0.5, 0.5, width - 1.0, height - 1.0, 11.0)
        cr.set_source_rgba(1.0, 1.0, 1.0, 0.14)
        cr.set_line_width(1.0)
        cr.stroke()


class WorldTopMusicWindow(Adw.ApplicationWindow):
    """Native Apple Music-inspired global chart explorer for CachyOS Linux."""

    def __init__(self, app: Adw.Application, config: AppConfig, demo_mode: bool = False) -> None:
        super().__init__(application=app, title=tr(config.language, "window_title"))
        self.set_default_size(1180, 780)
        self.set_size_request(900, 620)
        self.add_css_class("wtm-window")

        self.config = config
        self.demo_mode = demo_mode
        self.chart_client = ChartClient()
        self.player = AudioPreviewPlayer(
            on_state_changed=self._on_audio_state_changed,
            on_progress=self._on_audio_progress,
            on_error=self._on_audio_error,
        )
        self.player.set_volume(self.config.volume)

        self._css_provider = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(),
            self._css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

        self._songs: List[Song] = []
        self._fetch_seq = 0
        self._region_buttons: Dict[str, Gtk.Button] = {}
        self._chart_buttons: Dict[str, Gtk.Button] = {}
        self._song_row_cards: Dict[str, Tuple[Gtk.Box, Gtk.Button]] = {}
        self._pixbuf_cache: Dict[str, GdkPixbuf.Pixbuf] = {}

        self._build_ui()
        self._apply_theme(self.config.theme == "dark")
        self._apply_language_texts()
        self._rebuild_countries()
        self._load_current_chart(force_refresh=False)

        self.connect("close-request", self._on_close_request)

    @property
    def lang(self) -> str:
        return self.config.language

    def t(self, key: str, **kwargs) -> str:
        return tr(self.lang, key, **kwargs)

    @property
    def current_country(self) -> Country:
        return COUNTRY_BY_ID.get(self.config.country_id) or COUNTRY_BY_ID["us"]

    @property
    def current_chart(self) -> ChartType:
        return CHART_BY_ID.get(self.config.chart_type_id) or CHART_TYPES[0]

    def _build_ui(self) -> None:
        self.toast_overlay = Adw.ToastOverlay()
        self.set_content(self.toast_overlay)

        root_vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.toast_overlay.set_child(root_vbox)

        # --- Unified Apple HeaderBar ---
        header = Adw.HeaderBar()
        header.add_css_class("wtm-header")
        header.set_show_end_title_buttons(True)
        header.set_show_start_title_buttons(True)

        title_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        t_lbl = Gtk.Label(label=__app_name__)
        t_lbl.add_css_class("wtm-brand-title")
        self.mode_pill = Gtk.Label()
        self.mode_pill.add_css_class("wtm-pill")
        self.mode_pill.add_css_class("wtm-pill-pink")
        title_box.append(t_lbl)
        title_box.append(self.mode_pill)
        header.set_title_widget(title_box)

        self.refresh_btn = Gtk.Button()
        self.refresh_btn.add_css_class("wtm-header-btn")
        self.refresh_btn.connect("clicked", lambda _b: self._load_current_chart(force_refresh=True))
        header.pack_start(self.refresh_btn)

        self.theme_btn = Gtk.Button()
        self.theme_btn.add_css_class("wtm-header-btn")
        self.theme_btn.connect("clicked", self._on_toggle_theme)
        header.pack_end(self.theme_btn)

        self.lang_btn = Gtk.Button()
        self.lang_btn.add_css_class("wtm-header-btn")
        self.lang_btn.connect("clicked", self._on_toggle_language)
        header.pack_end(self.lang_btn)

        self.donate_btn = Gtk.Button()
        self.donate_btn.add_css_class("wtm-donate-btn")
        self.donate_btn.connect("clicked", lambda _b: self.show_donate_dialog())
        header.pack_end(self.donate_btn)

        root_vbox.append(header)

        # --- Two-Column Split (Countries Sidebar + Charts Workspace) ---
        split = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        split.set_vexpand(True)
        split.set_hexpand(True)
        root_vbox.append(split)

        # Left Frosted Sidebar
        sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        sidebar.add_css_class("wtm-sidebar")
        sidebar.set_size_request(280, -1)
        split.append(sidebar)

        sb_inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        sb_inner.set_margin_top(16)
        sb_inner.set_margin_bottom(14)
        sb_inner.set_margin_start(14)
        sb_inner.set_margin_end(14)
        sb_inner.set_vexpand(True)
        sidebar.append(sb_inner)

        # Brand identity with official WorldTopMusic icon
        brand_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=11)
        icon_file = ASSETS_DIR / "org.cachyos.worldtopmusic-64.png"
        if not icon_file.exists():
            icon_file = ASSETS_DIR / "org.cachyos.worldtopmusic.png"
        if icon_file.exists():
            b_img = Gtk.Image.new_from_file(str(icon_file))
            b_img.set_pixel_size(42)
            brand_row.append(b_img)

        b_txt = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        b_txt.set_valign(Gtk.Align.CENTER)
        b_name = Gtk.Label(label=__app_name__, xalign=0.0)
        b_name.add_css_class("wtm-brand-title")
        self.brand_sub_lbl = Gtk.Label(xalign=0.0)
        self.brand_sub_lbl.add_css_class("wtm-brand-sub")
        b_txt.append(b_name)
        b_txt.append(self.brand_sub_lbl)
        brand_row.append(b_txt)
        sb_inner.append(brand_row)

        # Country search input
        self.country_search = Gtk.SearchEntry()
        self.country_search.connect("search-changed", lambda _e: self._rebuild_countries())
        sb_inner.append(self.country_search)

        # Region filter wrap box (FlowBox)
        reg_flow = Gtk.FlowBox()
        reg_flow.set_selection_mode(Gtk.SelectionMode.NONE)
        reg_flow.set_max_children_per_line(3)
        reg_flow.set_column_spacing(5)
        reg_flow.set_row_spacing(5)
        for reg in REGIONS:
            btn = Gtk.Button()
            btn.add_css_class("wtm-chip")
            if reg.id == self.config.region_id:
                btn.add_css_class("active")
            btn.connect("clicked", lambda _b, rid=reg.id: self._select_region(rid))
            reg_flow.append(btn)
            self._region_buttons[reg.id] = btn
        sb_inner.append(reg_flow)

        self.countries_hdr_lbl = Gtk.Label(xalign=0.0)
        self.countries_hdr_lbl.add_css_class("wtm-section-label")
        sb_inner.append(self.countries_hdr_lbl)

        # Scrollable countries list
        c_scroll = Gtk.ScrolledWindow()
        c_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        c_scroll.set_vexpand(True)
        self.countries_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        c_scroll.set_child(self.countries_box)
        sb_inner.append(c_scroll)

        # Sidebar footer card
        sb_footer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        sb_footer.add_css_class("wtm-sidebar-footer")
        cachy_lbl = Gtk.Label(label="CachyOS Linux · Native GTK4 + GStreamer", xalign=0.0)
        cachy_lbl.add_css_class("wtm-brand-sub")
        sb_footer.append(cachy_lbl)

        self.sidebar_donate_btn = Gtk.Button()
        self.sidebar_donate_btn.add_css_class("wtm-donate-btn")
        self.sidebar_donate_btn.connect("clicked", lambda _b: self.show_donate_dialog())
        sb_footer.append(self.sidebar_donate_btn)
        sb_inner.append(sb_footer)

        # --- Right Main Content Column ---
        main_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        main_col.add_css_class("wtm-main-bg")
        main_col.set_hexpand(True)
        main_col.set_vexpand(True)
        main_col.set_margin_top(18)
        main_col.set_margin_bottom(14)
        main_col.set_margin_start(22)
        main_col.set_margin_end(22)
        split.append(main_col)

        # Top Hero Bar: Flag + Country + Chart Title + Song Filter
        hero_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        hero_left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        hero_left.set_hexpand(True)
        self.hero_title_lbl = Gtk.Label(xalign=0.0)
        self.hero_title_lbl.add_css_class("wtm-hero-title")
        self.hero_sub_lbl = Gtk.Label(xalign=0.0)
        self.hero_sub_lbl.add_css_class("wtm-subtitle")
        hero_left.append(self.hero_title_lbl)
        hero_left.append(self.hero_sub_lbl)
        hero_row.append(hero_left)

        self.song_search = Gtk.SearchEntry()
        self.song_search.set_size_request(240, -1)
        self.song_search.set_valign(Gtk.Align.CENTER)
        self.song_search.connect("search-changed", lambda _e: self._render_songs())
        hero_row.append(self.song_search)
        main_col.append(hero_row)

        # Horizontal scrollable 10 Chart Types pill bar
        chart_scroll = Gtk.ScrolledWindow()
        chart_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.NEVER)
        chart_scroll.set_min_content_height(40)
        chart_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        for ct in CHART_TYPES:
            cbtn = Gtk.Button()
            cbtn.add_css_class("wtm-chip")
            if ct.id == self.config.chart_type_id:
                cbtn.add_css_class("active")
            cbtn.connect("clicked", lambda _b, cid=ct.id: self._select_chart(cid))
            chart_row.append(cbtn)
            self._chart_buttons[ct.id] = cbtn
        chart_scroll.set_child(chart_row)
        main_col.append(chart_scroll)

        # Content stack (loading / songs list / error)
        self.content_stack = Gtk.Stack()
        self.content_stack.set_vexpand(True)
        self.content_stack.set_hexpand(True)
        main_col.append(self.content_stack)

        # Loading page
        load_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        load_box.set_valign(Gtk.Align.CENTER)
        load_box.set_halign(Gtk.Align.CENTER)
        self.spinner = Gtk.Spinner()
        self.spinner.set_size_request(36, 36)
        self.loading_lbl = Gtk.Label()
        self.loading_lbl.add_css_class("wtm-subtitle")
        load_box.append(self.spinner)
        load_box.append(self.loading_lbl)
        self.content_stack.add_named(load_box, "loading")

        # Songs list page
        songs_scroll = Gtk.ScrolledWindow()
        songs_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        songs_scroll.set_vexpand(True)
        self.songs_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        songs_scroll.set_child(self.songs_box)
        self.content_stack.add_named(songs_scroll, "songs")

        # Error / Offline page
        err_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        err_box.set_valign(Gtk.Align.CENTER)
        err_box.set_halign(Gtk.Align.CENTER)
        self.err_lbl = Gtk.Label(wrap=True, justify=Gtk.Justification.CENTER)
        self.err_lbl.add_css_class("wtm-subtitle")
        err_btns = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        err_btns.set_halign(Gtk.Align.CENTER)
        self.retry_btn = Gtk.Button()
        self.retry_btn.add_css_class("wtm-play-btn")
        self.retry_btn.connect("clicked", lambda _b: self._load_current_chart(force_refresh=True))
        self.demo_fallback_btn = Gtk.Button()
        self.demo_fallback_btn.add_css_class("wtm-header-btn")
        self.demo_fallback_btn.connect("clicked", self._on_load_demo_fallback)
        err_btns.append(self.retry_btn)
        err_btns.append(self.demo_fallback_btn)
        err_box.append(self.err_lbl)
        err_box.append(err_btns)
        self.content_stack.add_named(err_box, "error")

        # --- Bottom Frosted Now Playing Bar ---
        self.now_playing_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        self.now_playing_bar.add_css_class("wtm-now-playing")
        self.now_playing_bar.set_visible(False)

        self.np_art = RoundedArtworkWidget(rank=1, size=44)
        self.now_playing_bar.append(self.np_art)

        np_info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        np_info.set_size_request(240, -1)
        self.np_title = Gtk.Label(xalign=0.0, ellipsize=3)
        self.np_title.add_css_class("wtm-song-title")
        self.np_artist = Gtk.Label(xalign=0.0, ellipsize=3)
        self.np_artist.add_css_class("wtm-song-artist")
        np_info.append(self.np_title)
        np_info.append(self.np_artist)
        self.now_playing_bar.append(np_info)

        np_mid = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        np_mid.set_hexpand(True)
        np_mid.set_valign(Gtk.Align.CENTER)

        np_ctrl_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.np_toggle_btn = Gtk.Button()
        self.np_toggle_btn.add_css_class("wtm-play-btn")
        self.np_toggle_btn.connect("clicked", self._on_np_toggle)
        self.np_stop_btn = Gtk.Button()
        self.np_stop_btn.add_css_class("wtm-header-btn")
        self.np_stop_btn.connect("clicked", lambda _b: self.player.stop())
        self.np_status_lbl = Gtk.Label(xalign=0.0)
        self.np_status_lbl.add_css_class("wtm-song-meta")
        self.np_status_lbl.set_hexpand(True)
        self.np_time_lbl = Gtk.Label(label="0:00 / 0:30", xalign=1.0)
        self.np_time_lbl.add_css_class("wtm-song-meta")
        self.np_time_lbl.add_css_class("tabular")

        np_ctrl_row.append(self.np_toggle_btn)
        np_ctrl_row.append(self.np_stop_btn)
        np_ctrl_row.append(self.np_status_lbl)
        np_ctrl_row.append(self.np_time_lbl)
        np_mid.append(np_ctrl_row)

        self.np_progress = Gtk.ProgressBar()
        self.np_progress.add_css_class("wtm-progress")
        np_mid.append(self.np_progress)
        self.now_playing_bar.append(np_mid)

        # Volume control
        vol_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0.0, 1.0, 0.05)
        vol_scale.set_size_request(110, -1)
        vol_scale.set_draw_value(False)
        vol_scale.set_value(self.config.volume)
        vol_scale.connect("value-changed", self._on_volume_changed)
        self.now_playing_bar.append(vol_scale)

        root_vbox.append(self.now_playing_bar)

    def _apply_theme(self, dark: bool) -> None:
        self.config.theme = "dark" if dark else "light"
        Adw.StyleManager.get_default().set_color_scheme(
            Adw.ColorScheme.FORCE_DARK if dark else Adw.ColorScheme.FORCE_LIGHT
        )
        self._css_provider.load_from_string(DARK_CSS if dark else LIGHT_CSS)
        self.theme_btn.set_label(self.t("btn_theme_light") if dark else self.t("btn_theme_dark"))

    def _apply_language_texts(self) -> None:
        self.set_title(self.t("window_title"))
        self.brand_sub_lbl.set_label(self.t("brand_sub", version=__version__))
        self.mode_pill.set_label(self.t("demo_badge") if self.demo_mode else self.t("live_badge"))

        self.refresh_btn.set_label(self.t("btn_refresh"))
        self.refresh_btn.set_tooltip_text(self.t("tip_refresh"))
        self.theme_btn.set_label(
            self.t("btn_theme_light") if self.config.theme == "dark" else self.t("btn_theme_dark")
        )
        self.lang_btn.set_label(self.t("btn_lang_switch"))
        self.donate_btn.set_label(self.t("btn_donate"))
        self.sidebar_donate_btn.set_label(self.t("btn_donate_sidebar"))

        self.country_search.set_placeholder_text(self.t("search_country"))
        self.song_search.set_placeholder_text(self.t("search_songs"))
        self.retry_btn.set_label(self.t("btn_retry"))
        self.demo_fallback_btn.set_label(self.t("btn_demo_load"))
        self.np_stop_btn.set_label(self.t("btn_stop"))

        for reg in REGIONS:
            self._region_buttons[reg.id].set_label(reg.title(self.lang))
        for ct in CHART_TYPES:
            self._chart_buttons[ct.id].set_label(ct.title(self.lang))

        self._update_hero_header()
        self._sync_now_playing_bar()

    def _update_hero_header(self) -> None:
        c = self.current_country
        ct = self.current_chart
        self.hero_title_lbl.set_label(f"{c.flag}  {c.name(self.lang)}")
        self.hero_sub_lbl.set_label(f"{ct.title(self.lang)} · {self.t('songs_count', count=len(self._songs))}")

    def _show_toast(self, msg: str, timeout: int = 3) -> None:
        toast = Adw.Toast.new(msg)
        toast.set_timeout(timeout)
        self.toast_overlay.add_toast(toast)

    def _on_toggle_theme(self, _btn: Gtk.Button) -> None:
        self._apply_theme(self.config.theme != "dark")
        self.config.save()

    def _on_toggle_language(self, _btn: Gtk.Button) -> None:
        self.config.language = "en" if self.config.language == "es" else "es"
        self.config.save()
        self._apply_language_texts()
        self._rebuild_countries()
        self._render_songs()
        self._show_toast(self.t("toast_lang"))

    def _select_region(self, region_id: str) -> None:
        self.config.region_id = region_id
        for rid, btn in self._region_buttons.items():
            if rid == region_id:
                btn.add_css_class("active")
            else:
                btn.remove_css_class("active")
        self.config.save()
        self._rebuild_countries()

    def _rebuild_countries(self) -> None:
        child = self.countries_box.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            self.countries_box.remove(child)
            child = nxt

        items = filter_countries(self.config.region_id, self.country_search.get_text(), self.lang)
        self.countries_hdr_lbl.set_label(self.t("countries_hdr", count=len(items)))

        for c in items:
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            row.add_css_class("wtm-country-row")
            if c.id == self.config.country_id:
                row.add_css_class("selected")

            click = Gtk.GestureClick.new()
            click.connect("released", lambda _g, _n, _x, _y, cid=c.id: self._select_country(cid))
            row.add_controller(click)

            flag_lbl = Gtk.Label(label=c.flag)
            flag_lbl.add_css_class("wtm-flag")
            name_lbl = Gtk.Label(label=c.name(self.lang), xalign=0.0, ellipsize=3)
            name_lbl.add_css_class("wtm-country-name")
            name_lbl.set_hexpand(True)
            code_lbl = Gtk.Label(label=c.id.upper())
            code_lbl.add_css_class("wtm-song-meta")

            row.append(flag_lbl)
            row.append(name_lbl)
            row.append(code_lbl)
            self.countries_box.append(row)

    def _select_country(self, country_id: str) -> None:
        if country_id == self.config.country_id:
            return
        self.config.country_id = country_id
        self.config.save()
        self._rebuild_countries()
        self._load_current_chart(force_refresh=False)

    def _select_chart(self, chart_id: str) -> None:
        self.config.chart_type_id = chart_id
        for cid, btn in self._chart_buttons.items():
            if cid == chart_id:
                btn.add_css_class("active")
            else:
                btn.remove_css_class("active")
        self.config.save()
        self._load_current_chart(force_refresh=False)

    def _on_load_demo_fallback(self, _btn: Gtk.Button) -> None:
        self.demo_mode = True
        self.mode_pill.set_label(self.t("demo_badge"))
        self._songs = demo_songs_for(self.current_country, self.current_chart)
        self._update_hero_header()
        self._render_songs()
        self.content_stack.set_visible_child_name("songs")

    def _load_current_chart(self, force_refresh: bool = False) -> None:
        country = self.current_country
        chart = self.current_chart
        self._update_hero_header()

        if self.demo_mode:
            self._songs = demo_songs_for(country, chart)
            self._update_hero_header()
            self._render_songs()
            self.content_stack.set_visible_child_name("songs")
            return

        self._fetch_seq += 1
        seq = self._fetch_seq
        self.loading_lbl.set_label(
            self.t("loading_chart", chart=chart.title(self.lang), country=country.name(self.lang))
        )
        self.spinner.start()
        self.content_stack.set_visible_child_name("loading")

        cur_lang = self.lang

        def _worker() -> None:
            songs, err = self.chart_client.fetch_chart(
                chart, country, lang=cur_lang, force_refresh=force_refresh
            )

            def _apply() -> bool:
                if seq != self._fetch_seq:
                    return False
                self.spinner.stop()
                if err:
                    self._songs = []
                    self.err_lbl.set_label(
                        self.t("err_network", chart=chart.title(self.lang), country=country.name(self.lang))
                    )
                    self.content_stack.set_visible_child_name("error")
                elif not songs:
                    self._songs = []
                    self.err_lbl.set_label(self.t("err_empty", country=country.name(self.lang)))
                    self.content_stack.set_visible_child_name("error")
                else:
                    self._songs = songs
                    self._update_hero_header()
                    self._render_songs()
                    self.content_stack.set_visible_child_name("songs")
                    if force_refresh:
                        self._show_toast(self.t("toast_refreshed"))
                return False

            GLib.idle_add(_apply)

        threading.Thread(target=_worker, daemon=True).start()

    def _load_artwork_async(self, song: Song, widget: RoundedArtworkWidget) -> None:
        url = song.artwork_url
        if not url:
            return
        if url in self._pixbuf_cache:
            widget.set_pixbuf(self._pixbuf_cache[url])
            return

        def _worker() -> None:
            raw = self.chart_client.fetch_artwork_bytes(url)
            if not raw:
                return
            try:
                loader = GdkPixbuf.PixbufLoader()
                loader.write(raw)
                loader.close()
                pb = loader.get_pixbuf()
                if pb is None:
                    return
                scaled = pb.scale_simple(56, 56, GdkPixbuf.InterpType.BILINEAR)
            except Exception:
                return

            def _apply() -> bool:
                if scaled is not None:
                    self._pixbuf_cache[url] = scaled
                    widget.set_pixbuf(scaled)
                return False

            GLib.idle_add(_apply)

        threading.Thread(target=_worker, daemon=True).start()

    def _render_songs(self) -> None:
        child = self.songs_box.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            self.songs_box.remove(child)
            child = nxt
        self._song_row_cards.clear()

        query = self.song_search.get_text().strip().lower()
        filtered = [
            s
            for s in self._songs
            if not query
            or query in s.title.lower()
            or query in s.artist.lower()
            or query in s.album.lower()
            or query in s.genre.lower()
        ]
        self._update_hero_header()

        active_id = self.player.current_song.id if self.player.current_song else None

        for song in filtered:
            card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
            card.add_css_class("wtm-card")
            if song.id == active_id:
                card.add_css_class("playing")

            # Rank number
            rank_lbl = Gtk.Label(label=f"#{song.rank}", xalign=0.5)
            rank_lbl.add_css_class("wtm-rank")
            if song.rank in (1, 2, 3):
                rank_lbl.add_css_class(f"wtm-rank-{song.rank}")
            card.append(rank_lbl)

            # Rounded artwork thumbnail
            art = RoundedArtworkWidget(rank=song.rank, size=56)
            self._load_artwork_async(song, art)
            card.append(art)

            # Song metadata
            meta = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            meta.set_hexpand(True)
            meta.set_valign(Gtk.Align.CENTER)

            title_lbl = Gtk.Label(label=song.title, xalign=0.0, ellipsize=3)
            title_lbl.add_css_class("wtm-song-title")
            artist_lbl = Gtk.Label(label=song.artist, xalign=0.0, ellipsize=3)
            artist_lbl.add_css_class("wtm-song-artist")

            sub_parts = [p for p in (song.album, song.genre) if p]
            sub_lbl = Gtk.Label(label=" · ".join(sub_parts), xalign=0.0, ellipsize=3)
            sub_lbl.add_css_class("wtm-song-meta")

            meta.append(title_lbl)
            meta.append(artist_lbl)
            meta.append(sub_lbl)
            card.append(meta)

            # Action buttons: 30s Preview + Quick YouTube/Spotify + All 17 Platforms
            actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            actions.set_valign(Gtk.Align.CENTER)

            is_this_playing = song.id == active_id and self.player.is_playing
            play_btn = Gtk.Button(label="⏸" if is_this_playing else "▶ 30s")
            play_btn.add_css_class("wtm-play-btn")
            play_btn.set_sensitive(bool(song.preview_url))
            play_btn.set_tooltip_text(
                self.t("btn_pause")
                if is_this_playing
                else (self.t("btn_preview") if song.preview_url else self.t("btn_no_preview"))
            )
            play_btn.connect("clicked", lambda _b, s=song: self._on_play_song(s))
            actions.append(play_btn)

            for svc_id, short_lbl in (("youtube", "YouTube"), ("spotify", "Spotify")):
                svc = SERVICE_BY_ID[svc_id]
                qbtn = Gtk.Button(label=short_lbl)
                qbtn.add_css_class("wtm-chip")
                qbtn.connect("clicked", lambda _b, sv=svc, s=song: self._open_service(sv, s))
                actions.append(qbtn)

            more_btn = Gtk.Button(label="17+")
            more_btn.add_css_class("wtm-header-btn")
            more_btn.set_tooltip_text(self.t("btn_platforms"))
            more_btn.connect("clicked", lambda _b, s=song: self.show_streaming_dialog(s))
            actions.append(more_btn)

            card.append(actions)
            self.songs_box.append(card)
            self._song_row_cards[song.id] = (card, play_btn)

    def _on_play_song(self, song: Song) -> None:
        self.player.toggle_song(song)

    def _on_np_toggle(self, _btn: Gtk.Button) -> None:
        if self.player.current_song is not None:
            self.player.toggle_song(self.player.current_song)

    def _on_volume_changed(self, scale: Gtk.Scale) -> None:
        v = float(scale.get_value())
        self.config.volume = round(v, 2)
        self.player.set_volume(v)

    def _on_audio_state_changed(self) -> None:
        GLib.idle_add(self._sync_now_playing_bar)

    def _sync_now_playing_bar(self) -> bool:
        song = self.player.current_song
        if song is None:
            self.now_playing_bar.set_visible(False)
        else:
            self.now_playing_bar.set_visible(True)
            self.np_title.set_label(song.title)
            self.np_artist.set_label(song.artist)
            self.np_toggle_btn.set_label(self.t("btn_pause") if self.player.is_playing else self.t("btn_preview"))
            self.np_status_lbl.set_label(self.t("now_playing") if self.player.is_playing else self.t("paused_preview"))
            if song.artwork_url and song.artwork_url in self._pixbuf_cache:
                pb = self._pixbuf_cache[song.artwork_url].scale_simple(44, 44, GdkPixbuf.InterpType.BILINEAR)
                self.np_art.set_pixbuf(pb)

        active_id = song.id if song else None
        for sid, (card, btn) in self._song_row_cards.items():
            if sid == active_id:
                card.add_css_class("playing")
                btn.set_label("⏸" if self.player.is_playing else "▶ 30s")
            else:
                card.remove_css_class("playing")
                if btn.get_sensitive():
                    btn.set_label("▶ 30s")
        return False

    def _on_audio_progress(self, pos_s: float, dur_s: float) -> None:
        def _upd() -> bool:
            frac = max(0.0, min(1.0, pos_s / max(1.0, dur_s)))
            self.np_progress.set_fraction(frac)
            self.np_time_lbl.set_label(f"0:{int(pos_s):02d} / 0:{int(dur_s):02d}")
            return False

        GLib.idle_add(_upd)

    def _on_audio_error(self, err: str) -> None:
        GLib.idle_add(lambda: (self._show_toast(self.t("toast_audio_err", err=err), timeout=4), False)[1])

    def _open_url(self, url: str, parent: Optional[Gtk.Window] = None) -> None:
        try:
            launcher = Gtk.UriLauncher.new(url)
            launcher.launch(parent or self, None, None, None)
        except Exception:
            webbrowser.open(url)

    def _open_service(self, svc: StreamingService, song: Song, parent: Optional[Gtk.Window] = None) -> None:
        self._open_url(svc.url_for(song), parent=parent)
        self._show_toast(self.t("toast_opening", title=song.title, service=svc.name))

    def show_streaming_dialog(self, song: Song) -> Gtk.Window:
        """Open Apple-styled modal displaying all 17 streaming platforms (Free / Paid filter)."""
        dialog = Adw.Window(
            transient_for=self,
            modal=True,
            title=self.t("stream_dialog_title"),
        )
        dialog.set_default_size(640, 560)
        dialog.add_css_class("wtm-window")

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        dialog.set_content(outer)

        hdr = Adw.HeaderBar()
        hdr.add_css_class("wtm-header")
        hdr.set_show_end_title_buttons(True)
        hdr.set_title_widget(Gtk.Label(label=self.t("stream_dialog_title")))
        outer.append(hdr)

        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        body.set_margin_top(16)
        body.set_margin_bottom(18)
        body.set_margin_start(20)
        body.set_margin_end(20)
        body.set_vexpand(True)
        outer.append(body)

        # Song header strip
        s_hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        art = RoundedArtworkWidget(rank=song.rank, size=50)
        if song.artwork_url and song.artwork_url in self._pixbuf_cache:
            art.set_pixbuf(self._pixbuf_cache[song.artwork_url].scale_simple(50, 50, GdkPixbuf.InterpType.BILINEAR))
        s_hdr.append(art)

        s_info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        s_info.set_valign(Gtk.Align.CENTER)
        st = Gtk.Label(label=song.title, xalign=0.0, ellipsize=3)
        st.add_css_class("wtm-song-title")
        sa = Gtk.Label(label=song.artist, xalign=0.0, ellipsize=3)
        sa.add_css_class("wtm-song-artist")
        s_info.append(st)
        s_info.append(sa)
        s_hdr.append(s_info)
        body.append(s_hdr)

        # Tier segmented control: All (17) / Free (7) / Paid (10)
        seg = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=3)
        seg.add_css_class("wtm-segmented")
        seg.set_homogeneous(True)
        tier_btns: Dict[str, Gtk.Button] = {}

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_vexpand(True)

        flow = Gtk.FlowBox()
        flow.set_selection_mode(Gtk.SelectionMode.NONE)
        flow.set_homogeneous(True)
        flow.set_max_children_per_line(2)
        flow.set_min_children_per_line(2)
        flow.set_column_spacing(10)
        flow.set_row_spacing(10)
        scroll.set_child(flow)

        def _populate(tier_filter: str) -> None:
            for tid, tb in tier_btns.items():
                if tid == tier_filter:
                    tb.add_css_class("active")
                else:
                    tb.remove_css_class("active")
            c = flow.get_first_child()
            while c is not None:
                n = c.get_next_sibling()
                flow.remove(c)
                c = n
            for svc in STREAMING_SERVICES:
                if tier_filter != "all" and svc.tier != tier_filter:
                    continue
                card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
                card.add_css_class("wtm-service-card")

                info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
                info.set_hexpand(True)
                nm = Gtk.Label(label=svc.name, xalign=0.0)
                nm.add_css_class("wtm-song-title")
                bdg = Gtk.Label(label=svc.badge(self.lang), xalign=0.0)
                bdg.add_css_class("wtm-pill")
                bdg.add_css_class("wtm-pill-green" if svc.tier == "free" else "wtm-pill-blue")
                bdg.set_halign(Gtk.Align.START)
                info.append(nm)
                info.append(bdg)

                obtn = Gtk.Button(label=self.t("btn_open"))
                obtn.add_css_class("wtm-chip")
                obtn.set_valign(Gtk.Align.CENTER)
                obtn.connect("clicked", lambda _b, sv=svc: (self._open_service(sv, song, parent=dialog), dialog.close()))

                card.append(info)
                card.append(obtn)
                flow.append(card)

        for tid, key in (("all", "tier_all"), ("free", "tier_free"), ("paid", "tier_paid")):
            b = Gtk.Button(label=self.t(key))
            b.add_css_class("wtm-seg-btn")
            b.connect("clicked", lambda _b, tf=tid: _populate(tf))
            seg.append(b)
            tier_btns[tid] = b

        body.append(seg)
        body.append(scroll)
        _populate("all")

        key_ctrl = Gtk.EventControllerKey.new()
        key_ctrl.connect(
            "key-pressed",
            lambda _c, keyval, _kc, _st: (dialog.close(), True)[1] if keyval == Gdk.KEY_Escape else False,
        )
        dialog.add_controller(key_ctrl)

        dialog.present()
        return dialog

    def show_donate_dialog(self) -> Gtk.Window:
        """Open Apple-styled PayPal donation sheet."""
        dialog = Adw.Window(
            transient_for=self,
            modal=True,
            title=self.t("donate_title"),
            resizable=False,
        )
        dialog.set_default_size(430, -1)
        dialog.add_css_class("wtm-window")

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        dialog.set_content(outer)

        hdr = Adw.HeaderBar()
        hdr.add_css_class("wtm-header")
        hdr.set_show_end_title_buttons(True)
        hdr.set_title_widget(Gtk.Label(label=self.t("donate_header")))
        outer.append(hdr)

        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        body.set_margin_top(20)
        body.set_margin_bottom(22)
        body.set_margin_start(24)
        body.set_margin_end(24)
        outer.append(body)

        icon_path = ASSETS_DIR / "org.cachyos.worldtopmusic-128.png"
        if not icon_path.exists():
            icon_path = ASSETS_DIR / "org.cachyos.worldtopmusic.png"
        if icon_path.exists():
            img = Gtk.Image.new_from_file(str(icon_path))
            img.set_pixel_size(70)
            img.set_halign(Gtk.Align.CENTER)
            body.append(img)

        heading = Gtk.Label(label=self.t("donate_heading"))
        heading.add_css_class("wtm-brand-title")
        heading.set_halign(Gtk.Align.CENTER)
        body.append(heading)

        desc = Gtk.Label(label=self.t("donate_desc"), wrap=True, justify=Gtk.Justification.CENTER)
        desc.add_css_class("wtm-subtitle")
        desc.set_max_width_chars(44)
        body.append(desc)

        selected: List[Optional[int]] = [5]
        amt_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=3)
        amt_bar.add_css_class("wtm-segmented")
        amt_bar.set_homogeneous(True)
        amt_btns: List[Tuple[Optional[int], Gtk.Button]] = []

        def _pick(val: Optional[int]) -> None:
            selected[0] = val
            for v, b in amt_btns:
                if v == val:
                    b.add_css_class("active")
                else:
                    b.remove_css_class("active")

        for val, lbl in ((3, "$3"), (5, "$5"), (10, "$10"), (None, self.t("donate_free"))):
            b = Gtk.Button(label=lbl)
            b.add_css_class("wtm-seg-btn")
            if val == selected[0]:
                b.add_css_class("active")
            b.connect("clicked", lambda _b, v=val: _pick(v))
            amt_bar.append(b)
            amt_btns.append((val, b))
        body.append(amt_bar)

        p_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        p_row.add_css_class("wtm-paypal-box")
        p_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        p_col.set_hexpand(True)
        pl = Gtk.Label(label=self.t("donate_account"), xalign=0.0)
        pl.add_css_class("wtm-brand-sub")
        pe = Gtk.Label(label=DEVELOPER_PAYPAL_EMAIL, xalign=0.0, selectable=True)
        pe.add_css_class("wtm-mono")
        p_col.append(pl)
        p_col.append(pe)
        p_row.append(p_col)

        def _copy(_b: Gtk.Button) -> None:
            disp = Gdk.Display.get_default()
            if disp is not None:
                disp.get_clipboard().set(DEVELOPER_PAYPAL_EMAIL)
            self._show_toast(self.t("toast_copied", email=DEVELOPER_PAYPAL_EMAIL))

        cbtn = Gtk.Button(label=self.t("donate_copy"))
        cbtn.add_css_class("wtm-chip")
        cbtn.set_valign(Gtk.Align.CENTER)
        cbtn.connect("clicked", _copy)
        p_row.append(cbtn)
        body.append(p_row)

        def _open_pp(_b: Gtk.Button) -> None:
            self._open_url(build_paypal_donate_url(selected[0], lang=self.lang), parent=dialog)
            self._show_toast(self.t("toast_paypal"))
            dialog.close()

        cta = Gtk.Button(label=self.t("donate_cta"))
        cta.add_css_class("wtm-primary-btn")
        cta.connect("clicked", _open_pp)
        body.append(cta)

        key_ctrl = Gtk.EventControllerKey.new()
        key_ctrl.connect(
            "key-pressed",
            lambda _c, keyval, _kc, _st: (dialog.close(), True)[1] if keyval == Gdk.KEY_Escape else False,
        )
        dialog.add_controller(key_ctrl)

        dialog.present()
        return dialog

    def _on_close_request(self, _win: Gtk.Window) -> bool:
        self.player.stop()
        self.config.save()
        return False
