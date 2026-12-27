"""Apple Music / macOS Sequoia inspired GTK4 CSS themes (Dark & Light) for WorldTopMusic."""

from __future__ import annotations

BASE_CSS = """
window, .wtm-window {
    font-family: "SF Pro Display", "SF Pro Text", "Adwaita Sans", "Inter", "Cantarell", sans-serif;
}

.tabular {
    font-feature-settings: "tnum" 1;
}

.wtm-header {
    min-height: 48px;
    padding: 4px 12px;
    box-shadow: none;
}

.wtm-brand-title {
    font-size: 17.5px;
    font-weight: 700;
    letter-spacing: -0.02em;
}

.wtm-brand-sub {
    font-size: 11px;
    font-weight: 500;
    opacity: 0.62;
}

.wtm-section-label {
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.08em;
    opacity: 0.52;
    margin-top: 6px;
    margin-bottom: 2px;
    margin-left: 4px;
}

.wtm-hero-title {
    font-size: 26px;
    font-weight: 800;
    letter-spacing: -0.03em;
}

.wtm-subtitle {
    font-size: 12.5px;
    font-weight: 500;
    opacity: 0.64;
}

.wtm-card {
    border-radius: 16px;
    padding: 12px 15px;
    margin-bottom: 8px;
    transition: background-color 140ms ease, border-color 140ms ease;
}

.wtm-rank {
    font-size: 18px;
    font-weight: 800;
    min-width: 34px;
    font-feature-settings: "tnum" 1;
}

.wtm-rank-1 { color: #FFD60A; }
.wtm-rank-2 { color: #C7C7CC; }
.wtm-rank-3 { color: #FF9F0A; }

.wtm-song-title {
    font-size: 14.5px;
    font-weight: 700;
    letter-spacing: -0.01em;
}

.wtm-song-artist {
    font-size: 12.5px;
    font-weight: 500;
    opacity: 0.72;
}

.wtm-song-meta {
    font-size: 11px;
    font-weight: 500;
    opacity: 0.54;
}

.wtm-country-row {
    border-radius: 11px;
    padding: 8px 10px;
    margin-bottom: 3px;
    transition: background-color 130ms ease;
}

.wtm-country-name {
    font-size: 13px;
    font-weight: 600;
}

.wtm-flag {
    font-size: 16px;
}

.wtm-pill {
    border-radius: 999px;
    padding: 3px 10px;
    font-size: 11px;
    font-weight: 600;
}

.wtm-pill-pink {
    background-color: rgba(250, 45, 72, 0.16);
    color: #FA2D48;
}

.wtm-pill-green {
    background-color: rgba(48, 209, 88, 0.16);
    color: #30D158;
}

.wtm-pill-blue {
    background-color: rgba(10, 132, 255, 0.16);
    color: #0A84FF;
}

button.wtm-header-btn {
    border-radius: 999px;
    padding: 5px 12px;
    font-size: 12px;
    font-weight: 600;
    min-height: 30px;
    box-shadow: none;
}

button.wtm-donate-btn {
    border-radius: 999px;
    padding: 5px 13px;
    font-size: 12px;
    font-weight: 600;
    min-height: 30px;
    box-shadow: none;
    background-color: rgba(250, 45, 72, 0.15);
    border: 1px solid rgba(250, 45, 72, 0.36);
    color: #FF375F;
}

button.wtm-donate-btn:hover {
    background-color: rgba(250, 45, 72, 0.24);
}

button.wtm-chip {
    border-radius: 999px;
    padding: 5px 12px;
    font-size: 12px;
    font-weight: 600;
    min-height: 28px;
    box-shadow: none;
}

button.wtm-chip.active {
    background-color: #FA2D48;
    border-color: #FA2D48;
    color: #FFFFFF;
}

button.wtm-chip.active label {
    color: #FFFFFF;
}

button.wtm-play-btn {
    border-radius: 999px;
    padding: 6px 13px;
    font-size: 12px;
    font-weight: 700;
    min-height: 32px;
    border: none;
    background-image: linear-gradient(180deg, #FF4964, #FA2D48);
    color: #FFFFFF;
    box-shadow: 0 3px 10px rgba(250, 45, 72, 0.30);
}

button.wtm-play-btn label {
    color: #FFFFFF;
}

button.wtm-play-btn:hover {
    background-image: linear-gradient(180deg, #FF6078, #FF375F);
}

button.wtm-play-btn:disabled {
    background-image: none;
    box-shadow: none;
    opacity: 0.45;
}

button.wtm-primary-btn {
    border-radius: 12px;
    padding: 10px 18px;
    font-size: 13.5px;
    font-weight: 700;
    min-height: 40px;
    border: none;
    background-image: linear-gradient(180deg, #FF4964, #FA2D48);
    color: #FFFFFF;
    box-shadow: 0 4px 14px rgba(250, 45, 72, 0.35);
}

button.wtm-primary-btn label {
    color: #FFFFFF;
}

.wtm-segmented {
    border-radius: 12px;
    padding: 3px;
}

button.wtm-seg-btn {
    border-radius: 9px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 600;
    border: none;
    background: transparent;
    box-shadow: none;
    min-height: 28px;
}

button.wtm-seg-btn.active {
    background-color: #FA2D48;
    color: #FFFFFF;
    box-shadow: 0 2px 8px rgba(250, 45, 72, 0.32);
}

button.wtm-seg-btn.active label {
    color: #FFFFFF;
}

.wtm-now-playing {
    padding: 10px 20px;
}

progressbar.wtm-progress trough {
    min-height: 6px;
    border-radius: 999px;
}

progressbar.wtm-progress progress {
    min-height: 6px;
    border-radius: 999px;
    background-image: linear-gradient(90deg, #FA2D48, #FF6B81);
}

.wtm-service-card {
    border-radius: 14px;
    padding: 11px 14px;
}

.wtm-paypal-box {
    border-radius: 12px;
    padding: 10px 14px;
}

.wtm-mono {
    font-family: "SF Mono", "Adwaita Mono", monospace;
    font-size: 13px;
    font-weight: 600;
}

.wtm-sidebar-footer {
    border-radius: 14px;
    padding: 10px 12px;
}
"""

DARK_CSS = BASE_CSS + """
window, .wtm-window {
    background-color: #121216;
    color: #F5F5F7;
}

.wtm-header {
    background-color: #19191E;
    border-bottom: 1px solid rgba(255, 255, 255, 0.07);
    color: #F5F5F7;
}

.wtm-sidebar {
    background-color: #17171C;
    border-right: 1px solid rgba(255, 255, 255, 0.07);
}

.wtm-main-bg {
    background-color: #111115;
}

.wtm-card, .wtm-service-card {
    background-color: #1D1D23;
    border: 1px solid rgba(255, 255, 255, 0.08);
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.24);
}

.wtm-card:hover {
    background-color: #23232B;
    border-color: rgba(255, 255, 255, 0.13);
}

.wtm-card.playing {
    border-color: rgba(250, 45, 72, 0.65);
    background-color: rgba(250, 45, 72, 0.10);
}

.wtm-country-row:hover {
    background-color: rgba(255, 255, 255, 0.06);
}

.wtm-country-row.selected {
    background-color: rgba(250, 45, 72, 0.18);
    border: 1px solid rgba(250, 45, 72, 0.45);
}

button.wtm-header-btn, button.wtm-chip:not(.active) {
    background-color: rgba(255, 255, 255, 0.07);
    border: 1px solid rgba(255, 255, 255, 0.09);
    color: #F5F5F7;
}

button.wtm-header-btn:hover, button.wtm-chip:not(.active):hover {
    background-color: rgba(255, 255, 255, 0.13);
}

.wtm-segmented {
    background-color: #131317;
    border: 1px solid rgba(255, 255, 255, 0.07);
}

button.wtm-seg-btn:not(.active), button.wtm-seg-btn:not(.active) label {
    color: rgba(245, 245, 247, 0.80);
}

.wtm-now-playing {
    background-color: #1B1B21;
    border-top: 1px solid rgba(255, 255, 255, 0.09);
}

progressbar.wtm-progress trough {
    background-color: rgba(255, 255, 255, 0.12);
}

.wtm-paypal-box, .wtm-sidebar-footer {
    background-color: rgba(255, 255, 255, 0.045);
    border: 1px solid rgba(255, 255, 255, 0.08);
}
"""

LIGHT_CSS = BASE_CSS + """
window, .wtm-window {
    background-color: #F5F5F7;
    color: #1D1D1F;
}

.wtm-header {
    background-color: #FBFBFD;
    border-bottom: 1px solid rgba(0, 0, 0, 0.07);
    color: #1D1D1F;
}

.wtm-sidebar {
    background-color: #ECECF0;
    border-right: 1px solid rgba(0, 0, 0, 0.07);
}

.wtm-main-bg {
    background-color: #F5F5F7;
}

.wtm-card, .wtm-service-card {
    background-color: #FFFFFF;
    border: 1px solid rgba(0, 0, 0, 0.065);
    box-shadow: 0 3px 14px rgba(0, 0, 0, 0.04);
}

.wtm-card:hover {
    border-color: rgba(0, 0, 0, 0.12);
}

.wtm-card.playing {
    border-color: rgba(250, 45, 72, 0.55);
    background-color: rgba(250, 45, 72, 0.06);
}

.wtm-rank-1 { color: #C98A00; }
.wtm-rank-2 { color: #6E6E73; }
.wtm-rank-3 { color: #B86200; }

.wtm-country-row:hover {
    background-color: rgba(0, 0, 0, 0.045);
}

.wtm-country-row.selected {
    background-color: rgba(250, 45, 72, 0.12);
    border: 1px solid rgba(250, 45, 72, 0.40);
}

button.wtm-header-btn, button.wtm-chip:not(.active) {
    background-color: #EFEFF4;
    border: 1px solid rgba(0, 0, 0, 0.07);
    color: #1D1D1F;
}

button.wtm-header-btn label, button.wtm-chip:not(.active) label {
    color: #1D1D1F;
}

button.wtm-header-btn:hover, button.wtm-chip:not(.active):hover {
    background-color: #E3E3EB;
}

button.wtm-donate-btn {
    background-color: rgba(250, 45, 72, 0.10);
    border-color: rgba(250, 45, 72, 0.30);
    color: #D70036;
}

.wtm-segmented {
    background-color: #E6E6EC;
    border: 1px solid rgba(0, 0, 0, 0.06);
}

button.wtm-seg-btn:not(.active), button.wtm-seg-btn:not(.active) label {
    color: #1D1D1F;
}

.wtm-now-playing {
    background-color: #FFFFFF;
    border-top: 1px solid rgba(0, 0, 0, 0.08);
}

progressbar.wtm-progress trough {
    background-color: rgba(0, 0, 0, 0.10);
}

.wtm-paypal-box, .wtm-sidebar-footer {
    background-color: rgba(255, 255, 255, 0.72);
    border: 1px solid rgba(0, 0, 0, 0.065);
}
"""
