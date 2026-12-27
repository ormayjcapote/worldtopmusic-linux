"""Automated unit tests for WorldTopMusic for CachyOS Linux."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from worldtopmusic import DEVELOPER_PAYPAL_EMAIL, build_paypal_donate_url
from worldtopmusic.charts import demo_songs_for, parse_itunes_rss
from worldtopmusic.config import STRINGS, AppConfig, tr
from worldtopmusic.models import (
    CHART_TYPES,
    COUNTRIES,
    COUNTRY_BY_ID,
    REGIONS,
    SERVICE_BY_ID,
    STREAMING_SERVICES,
    Song,
    filter_countries,
)


class TestWorldTopMusicModels(unittest.TestCase):
    def test_catalog_counts_match_macos_edition(self) -> None:
        self.assertEqual(len(COUNTRIES), 29)
        self.assertEqual(len(REGIONS), 6)
        self.assertEqual(len(CHART_TYPES), 10)
        self.assertEqual(len(STREAMING_SERVICES), 17)
        self.assertEqual(len([s for s in STREAMING_SERVICES if s.tier == "free"]), 7)
        self.assertEqual(len([s for s in STREAMING_SERVICES if s.tier == "paid"]), 10)

    def test_country_filtering(self) -> None:
        europe = filter_countries("europe", "", "es")
        self.assertEqual(len(europe), 8)
        spain = filter_countries("all", "españa", "es")
        self.assertEqual([c.id for c in spain], ["es"])
        japan_en = filter_countries("asia", "japan", "en")
        self.assertEqual([c.id for c in japan_en], ["jp"])

    def test_streaming_urls(self) -> None:
        song = Song(
            id="1",
            rank=1,
            title="Die With A Smile",
            artist="Lady Gaga",
            album="Mayhem",
            genre="Pop",
            apple_music_url="https://music.apple.com/us/song/12345",
        )
        self.assertEqual(SERVICE_BY_ID["apple_music"].url_for(song), "https://music.apple.com/us/song/12345")
        self.assertIn("open.spotify.com/search/", SERVICE_BY_ID["spotify"].url_for(song))
        self.assertIn("youtube.com/results?search_query=", SERVICE_BY_ID["youtube"].url_for(song))

    def test_itunes_rss_parser_list_and_single_link(self) -> None:
        sample_payload = {
            "feed": {
                "entry": [
                    {
                        "id": {"attributes": {"im:id": "999"}},
                        "im:name": {"label": "Test Track"},
                        "im:artist": {"label": "Test Artist"},
                        "im:collection": {"im:name": {"label": "Test Album"}},
                        "category": {"attributes": {"label": "Pop"}},
                        "im:image": [{"label": "https://example.com/170x170bb.jpg"}],
                        "link": [
                            {"attributes": {"rel": "alternate", "href": "https://music.apple.com/us/album/999"}},
                            {"attributes": {"type": "audio/x-m4a", "href": "https://audio.example.com/preview.m4a"}},
                        ],
                    }
                ]
            }
        }
        songs = parse_itunes_rss(sample_payload, "us-top10Songs", lang="en")
        self.assertEqual(len(songs), 1)
        s = songs[0]
        self.assertEqual(s.rank, 1)
        self.assertEqual(s.title, "Test Track")
        self.assertEqual(s.artwork_url, "https://example.com/600x600bb.jpg")
        self.assertEqual(s.preview_url, "https://audio.example.com/preview.m4a")
        self.assertEqual(s.apple_music_url, "https://music.apple.com/us/album/999")

    def test_i18n_parity_and_config_roundtrip(self) -> None:
        self.assertEqual(set(STRINGS["es"].keys()), set(STRINGS["en"].keys()))
        self.assertEqual(tr("es", "btn_platforms"), "17 Plataformas")
        self.assertEqual(tr("en", "btn_platforms"), "17 Services")
        self.assertIn("ormayjcapote%40gmail.com", build_paypal_donate_url(5, "en"))
        self.assertEqual(DEVELOPER_PAYPAL_EMAIL, "ormayjcapote@gmail.com")

        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "cfg.json"
            cfg = AppConfig(theme="light", language="en", country_id="jp", chart_type_id="top10Pop")
            self.assertTrue(cfg.save(p))
            loaded = AppConfig.load(p)
            self.assertEqual(loaded.country_id, "jp")
            self.assertEqual(loaded.language, "en")

    def test_demo_songs(self) -> None:
        songs = demo_songs_for(COUNTRY_BY_ID["es"], CHART_TYPES[0])
        self.assertEqual(len(songs), 10)
        self.assertEqual(songs[0].rank, 1)


if __name__ == "__main__":
    unittest.main()
