"""
HimigTube — New Year 2027 Edition regression tests.

Every external call (YouTube search, RapidAPI, yt-dlp, FFmpeg) is mocked, so the
suite is fast, deterministic and never touches the network.
"""
import re
import shutil
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import requests
from django.conf import settings
from django.contrib.staticfiles import finders
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from converter import views
from converter.context_processors import PHT, get_new_year_popup_window, parse_release_datetime

BASE_DIR = Path(settings.BASE_DIR)
VALID_ID = "dQw4w9WgXcQ"


def fake_video(vid=VALID_ID, title="Sample Song (Official Video)", duration="3:30"):
    return {
        "id": vid,
        "title": title,
        "duration": duration,
        "thumbnail": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
        "channel": "Sample Channel",
        "link": f"https://www.youtube.com/watch?v={vid}",
    }


# ── Release gating (greeting popup activation) ─────────────────────────────
class ReleaseWindowTests(SimpleTestCase):
    RELEASE_UTC = datetime(2026, 12, 31, 16, 0, 0, tzinfo=timezone.utc)  # == 2027-01-01 00:00 PHT

    def test_release_is_exactly_midnight_manila(self):
        parsed = parse_release_datetime("2027-01-01T00:00:00+08:00")
        self.assertEqual(parsed, self.RELEASE_UTC)
        self.assertEqual(parsed.astimezone(PHT).strftime("%Y-%m-%d %H:%M:%S"), "2027-01-01 00:00:00")

    def test_never_live_before_release(self):
        for delta in (timedelta(days=30), timedelta(hours=1), timedelta(seconds=1)):
            with self.subTest(delta=delta):
                self.assertFalse(get_new_year_popup_window(self.RELEASE_UTC - delta)["is_live"])

    def test_live_from_the_exact_release_second(self):
        self.assertTrue(get_new_year_popup_window(self.RELEASE_UTC)["is_live"])
        self.assertTrue(get_new_year_popup_window(self.RELEASE_UTC + timedelta(days=3))["is_live"])

    def test_not_live_after_window_ends(self):
        after_end = datetime(2027, 2, 1, 0, 0, 1, tzinfo=PHT)
        self.assertFalse(get_new_year_popup_window(after_end)["is_live"])

    @override_settings(NEW_YEAR_POPUP_START="2027-03-01T00:00:00", NEW_YEAR_POPUP_END="2027-03-02T00:00:00")
    def test_window_is_configurable_and_naive_means_manila(self):
        window = get_new_year_popup_window(datetime(2027, 3, 1, 0, 0, 0, tzinfo=PHT))
        self.assertTrue(window["is_live"])
        self.assertEqual(window["start"].utcoffset(), timedelta(hours=8))

    @override_settings(NEW_YEAR_POPUP_START="not-a-date")
    def test_invalid_config_fails_closed(self):
        self.assertFalse(get_new_year_popup_window(self.RELEASE_UTC + timedelta(days=1))["is_live"])


# ── SEO / site ownership endpoints ─────────────────────────────────────────
class SeoEndpointTests(TestCase):
    def test_google_verification_endpoint_preserved(self):
        res = self.client.get("/googlef7a4e737ec62d8fa.html")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.content.decode(), "google-site-verification: googlef7a4e737ec62d8fa.html")

    def test_robots_txt(self):
        res = self.client.get("/robots.txt")
        body = res.content.decode()
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res["Content-Type"].startswith("text/plain"))
        self.assertIn("User-agent: *", body)
        self.assertIn("Disallow: /admin/", body)
        self.assertIn(f"Sitemap: {settings.SITE_URL}/sitemap.xml", body)

    def test_sitemap_lists_only_public_pages(self):
        res = self.client.get("/sitemap.xml")
        body = res.content.decode()
        self.assertEqual(res.status_code, 200)
        self.assertIn("<urlset", body)
        self.assertIn("/home/", body)
        self.assertNotIn("/process/", body)
        self.assertNotIn("/result/", body)

    def test_root_still_redirects_to_loading_then_home(self):
        self.assertRedirects(self.client.get("/"), reverse("converter:loading"), fetch_redirect_response=False)
        self.assertEqual(self.client.get("/loading/").status_code, 200)


# ── Page rendering ─────────────────────────────────────────────────────────
@mock.patch.object(views, "get_discovery_recommendations", return_value=[])
@mock.patch.object(views, "get_recommended_songs", return_value=[])
class PageRenderingTests(TestCase):
    def test_home_renders_new_year_branding_and_popup_config(self, *_):
        res = self.client.get("/home/")
        html = res.content.decode()
        self.assertEqual(res.status_code, 200)
        self.assertIn("New Year 2027", html)
        self.assertIn("HAPPY NEW YEAR 2027!", html)
        self.assertIn("Celebrate 2027", html)
        self.assertIn('id="newYearPopup"', html)
        start_ms = int(datetime(2026, 12, 31, 16, tzinfo=timezone.utc).timestamp() * 1000)
        self.assertIn(f'data-start-ms="{start_ms}"', html)
        self.assertIn(f'rel="canonical" href="{settings.SITE_URL}/home/"', html)
        self.assertIn("application/ld+json", html)
        self.assertIn('property="og:title"', html)
        self.assertNotIn("Christmas", html)

    def test_home_has_no_deploy_secrets(self, *_):
        html = self.client.get("/home/").content.decode()
        self.assertNotIn("api.render.com", html)
        self.assertNotIn("RENDER_DEPLOY_HOOK", html)

    def test_home_search_shows_results(self, *_):
        with mock.patch.object(views, "search_youtube_videos", return_value=[fake_video(), fake_video("abcdefghijk", "Second Song")]):
            html = self.client.get("/home/", {"query": "sample"}).content.decode()
        self.assertIn("Sample Song", html)
        self.assertIn("Second Song", html)
        self.assertIn('name="video_id"', html)

    def test_home_search_failure_degrades_gracefully(self, *_):
        with mock.patch.object(views, "search_youtube_videos", side_effect=RuntimeError("boom")):
            res = self.client.get("/home/", {"query": "sample"})
        self.assertEqual(res.status_code, 200)
        self.assertIn("Hindi makakonekta", res.content.decode())

    def test_loading_screen_markup(self, *_):
        html = self.client.get("/loading/").content.decode()
        self.assertIn('id="fireworksCanvas"', html)
        self.assertIn("fireworks.js", html)
        self.assertIn("New Year 2027", html)
        self.assertNotIn("snow", html.lower())

    def test_static_assets_resolve(self, *_):
        for asset in (
            "converter/css/newyear-theme.css", "converter/css/styles.css", "converter/css/process.css",
            "converter/css/loading-screen.css", "converter/css/pwa-styles.css",
            "converter/js/script.js", "converter/js/fireworks.js", "converter/js/pwa.js", "converter/js/sw.js",
            "converter/logo/logo.png", "converter/manifest.json",
        ):
            with self.subTest(asset=asset):
                self.assertIsNotNone(finders.find(asset), f"missing static asset: {asset}")


# ── Conversion workflow (all network mocked) ───────────────────────────────
class ProcessViewTests(TestCase):
    URL = "/process/"

    def test_get_redirects_home(self):
        self.assertRedirects(self.client.get(self.URL), "/home/", fetch_redirect_response=False)

    def test_invalid_video_ids_never_reach_the_network(self):
        for bad in ("", "short", "../../etc/passwd", "a" * 40, "dQw4w9WgXc!", "<script>"):
            with self.subTest(video_id=bad), mock.patch.object(views.requests, "get") as get:
                res = self.client.post(self.URL, {"video_id": bad})
                self.assertEqual(res.status_code, 200)
                self.assertFalse(res.context["success"])
                get.assert_not_called()

    def test_missing_video_id_field(self):
        self.assertFalse(self.client.post(self.URL, {}).context["success"])

    def test_successful_conversion(self):
        resp = mock.Mock()
        resp.json.return_value = {"link": "https://cdn.example.com/a.mp3", "title": "Sample", "duration": 200}
        with mock.patch.object(views.requests, "get", return_value=resp):
            res = self.client.post(self.URL, {"video_id": VALID_ID})
        self.assertTrue(res.context["success"])
        self.assertEqual(res.context["download_url"], "https://cdn.example.com/a.mp3")

    def test_none_title_does_not_crash(self):
        """Regression: a None title from the API used to risk string/None errors."""
        resp = mock.Mock()
        resp.json.return_value = {"link": "https://cdn.example.com/a.mp3", "title": None, "duration": None}
        with mock.patch.object(views.requests, "get", return_value=resp):
            res = self.client.post(self.URL, {"video_id": VALID_ID})
        self.assertTrue(res.context["success"])
        self.assertEqual(res.context["title"], "Unknown")

    def test_unavailable_video_shows_friendly_error(self):
        resp = mock.Mock()
        resp.json.return_value = {"status": "fail", "msg": "unavailable"}
        with mock.patch.object(views.requests, "get", return_value=resp):
            res = self.client.post(self.URL, {"video_id": VALID_ID})
        self.assertFalse(res.context["success"])
        self.assertIn("unavailable", res.context["error"].lower())

    def test_non_json_and_non_dict_responses(self):
        bad_json = mock.Mock()
        bad_json.json.side_effect = ValueError("not json")
        list_json = mock.Mock()
        list_json.json.return_value = ["unexpected"]
        for resp in (bad_json, list_json):
            with self.subTest(resp=resp), mock.patch.object(views.requests, "get", return_value=resp):
                res = self.client.post(self.URL, {"video_id": VALID_ID})
                self.assertEqual(res.status_code, 200)
                self.assertFalse(res.context["success"])

    def test_dangerous_link_scheme_rejected(self):
        resp = mock.Mock()
        resp.json.return_value = {"link": "javascript:alert(1)"}
        with mock.patch.object(views.requests, "get", return_value=resp):
            self.assertFalse(self.client.post(self.URL, {"video_id": VALID_ID}).context["success"])

    def test_timeout_and_connection_errors(self):
        for exc in (requests.exceptions.Timeout(), requests.exceptions.ConnectionError(), RuntimeError("x")):
            with self.subTest(exc=type(exc).__name__), mock.patch.object(views.requests, "get", side_effect=exc):
                res = self.client.post(self.URL, {"video_id": VALID_ID})
                self.assertEqual(res.status_code, 200)
                self.assertFalse(res.context["success"])


class DownloadServingTests(TestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.media, ignore_errors=True)
        (Path(self.media) / "converted").mkdir()
        (Path(self.media) / "converted" / "song.mp3").write_bytes(b"ID3-fake")
        (Path(self.media) / "converted" / "subdir").mkdir()
        (Path(self.media) / "secret.txt").write_text("secret")
        override = override_settings(MEDIA_ROOT=self.media)
        override.enable()
        self.addCleanup(override.disable)

    def test_valid_file_is_served_as_attachment(self):
        res = self.client.get("/download/song.mp3")
        self.assertEqual(res.status_code, 200)
        self.assertIn("attachment", res["Content-Disposition"])
        b"".join(res.streaming_content)

    def test_traversal_directories_and_missing_files_are_404(self):
        for name in ("..", ".", "subdir", "missing.mp3", "..%2Fsecret.txt", ".hidden"):
            with self.subTest(name=name):
                self.assertEqual(self.client.get(f"/download/{name}").status_code, 404)


class UploadValidationTests(TestCase):
    def test_bitrate_rejects_unknown_quality_and_extension(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        song = SimpleUploadedFile("song.mp3", b"x" * 10, content_type="audio/mpeg")
        res = self.client.post("/bitrate-changer/", {"bitrate_audio_file": song, "target_bitrate": "9999; rm -rf"})
        self.assertFalse(res.context["success"])
        exe = SimpleUploadedFile("evil.exe", b"MZ", content_type="application/octet-stream")
        res = self.client.post("/bitrate-changer/", {"bitrate_audio_file": exe, "target_bitrate": "320"})
        self.assertFalse(res.context["success"])

    def test_bitrate_get_redirects(self):
        self.assertEqual(self.client.get("/bitrate-changer/").status_code, 302)

    def test_music_video_download_rejects_bad_ids_without_yt_dlp(self):
        with mock.patch.object(views.yt_dlp, "YoutubeDL") as ydl:
            res = self.client.get("/music-video-download/not-an-id/")
        self.assertEqual(res.status_code, 200)
        ydl.assert_not_called()


# ── Search resilience (regression for the "string concatenation"/None errors) ─
class SearchResilienceTests(SimpleTestCase):
    def test_title_filters_accept_none(self):
        for fn in (views.is_kids_content, views.is_movie_content, views.is_live_content):
            self.assertFalse(fn(None))
            self.assertFalse(fn(""))

    def test_component_builders_survive_missing_fields(self):
        from youtubesearchpython.handlers.componenthandler import ComponentHandler
        handler = ComponentHandler()
        video = handler._getVideoComponent({"videoRenderer": {}})
        self.assertTrue(video["link"].endswith("v="))
        self.assertEqual(video["title"], "")
        playlist = handler._getPlaylistComponent({"playlistRenderer": {}})
        self.assertTrue(playlist["link"].endswith("list="))

    def test_search_normalises_none_fields(self):
        class Fake:
            def __init__(self, *a, **k):
                pass

            def result(self):
                return {"result": [{"id": "abcdefghijk", "title": None, "thumbnails": None, "channel": None, "duration": None}]}

        with mock.patch.object(views, "VideosSearch", Fake):
            result = views.search_youtube_videos("anything")[0]
        self.assertEqual(result["title"], "Unknown Title")
        self.assertIn("ytimg.com", result["thumbnail"])
        self.assertEqual(result["duration"], "Unknown")

    def test_falls_back_to_yt_dlp_when_primary_search_breaks(self):
        class Broken:
            def __init__(self, *a, **k):
                pass

            def result(self):
                raise RuntimeError("proxies unexpected keyword")

        class FakeYDL:
            def __init__(self, opts):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def extract_info(self, query, download=False):
                return {"entries": [{"id": "xyz12345678", "title": None, "duration": 195, "channel": "Pinoy Music"}, None]}

        with mock.patch.object(views, "VideosSearch", Broken), mock.patch.object(views.yt_dlp, "YoutubeDL", FakeYDL):
            results = views.search_youtube_videos("christmas", limit=5)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["duration"], "3:15")
        self.assertEqual(results[0]["title"], "Unknown Title")

    def test_both_engines_failing_returns_empty_list(self):
        class Broken:
            def __init__(self, *a, **k):
                raise RuntimeError("down")

        with mock.patch.object(views, "VideosSearch", Broken), \
                mock.patch.object(views.yt_dlp, "YoutubeDL", side_effect=RuntimeError("down")):
            self.assertEqual(views.search_youtube_videos("x"), [])


# ── FYP "Made For You" feed ────────────────────────────────────────────────
class FypFeedTests(TestCase):
    def setUp(self):
        views._FYP_CACHE.update({"timestamp": 0.0, "items": []})

    def _fake_search(self, query, limit=10):
        slug = re.sub(r"[^a-z0-9]", "", query.lower())[:11].ljust(11, "0")
        return [fake_video(slug, f"Result for {query}")]

    def test_feed_covers_all_new_year_moods(self):
        with mock.patch.object(views, "search_youtube_videos", side_effect=self._fake_search):
            data = self.client.get("/api/fyp/").json()
        self.assertGreater(data["total"], 8)
        self.assertEqual({v["mood"] for v in data["videos"]}, {"party", "pinoy", "fresh", "hugot"})
        for item in data["videos"]:
            self.assertTrue(re.match(r"^[A-Za-z0-9_-]{11}$", item["video_id"]))
            self.assertNotIn("hristmas", item["mood_label"])

    def test_mood_filter_and_legacy_alias(self):
        with mock.patch.object(views, "search_youtube_videos", side_effect=self._fake_search):
            party = self.client.get("/api/fyp/", {"mood": "party"}).json()
            legacy = self.client.get("/api/christmas-fyp/", {"mood": "party"}).json()
        self.assertTrue(party["videos"])
        self.assertTrue(all(v["mood"] == "party" for v in party["videos"]))
        self.assertEqual(party["total"], legacy["total"])

    def test_feed_survives_total_search_outage(self):
        with mock.patch.object(views, "search_youtube_videos", side_effect=RuntimeError("down")):
            res = self.client.get("/api/fyp/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["total"], 0)

    def test_post_not_allowed(self):
        self.assertEqual(self.client.post("/api/fyp/").status_code, 405)


# ── Release-safety guards ──────────────────────────────────────────────────
class ReleaseSafetyTests(SimpleTestCase):
    WORKFLOW = BASE_DIR / ".github" / "workflows" / "new-year-2027-release.yml"
    TEXT_SUFFIXES = {".py", ".html", ".css", ".js", ".md", ".yml", ".yaml", ".json", ".txt"}
    SKIP_DIRS = {".git", "venv", ".venv", "staticfiles", "__pycache__", "node_modules"}

    def test_workflow_is_safe_by_construction(self):
        text = self.WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("secrets.RENDER_DEPLOY_HOOK_URL", text)
        self.assertIn("workflow_dispatch", text)
        self.assertIn("Asia/Manila", text)
        self.assertIn("2027-01-01 00:00:00", text)
        self.assertIn("concurrency:", text)
        self.assertIn("DEPLOY-NEW-YEAR-2027", text)       # explicit confirmation phrase
        self.assertRegex(text, r"cron:\s*'50 15 31 12 \*'")  # 23:50 Manila on Dec 31
        self.assertNotRegex(text, r"https://api\.render\.com/deploy/srv-")

    def test_no_deploy_hook_or_secret_is_committed_anywhere(self):
        pattern = re.compile(r"api\.render\.com/deploy/srv-[a-z0-9]{8,}|key=[A-Za-z0-9_-]{16,}\b.*render", re.I)
        offenders = []
        for path in BASE_DIR.rglob("*"):
            if not path.is_file() or path.suffix not in self.TEXT_SUFFIXES:
                continue
            if self.SKIP_DIRS.intersection(path.parts):
                continue
            if pattern.search(path.read_text(encoding="utf-8", errors="ignore")):
                offenders.append(str(path.relative_to(BASE_DIR)))
        self.assertEqual(offenders, [])

    def test_render_blueprint_disables_push_auto_deploy(self):
        self.assertRegex((BASE_DIR / "render.yaml").read_text(), r"autoDeploy:\s*false")
