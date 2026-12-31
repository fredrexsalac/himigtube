# HimigTube — New Year 2027 Edition (v2.1.0)

**New Year. Fresh Beginnings. Endless Music. One HimigTube.**

HimigTube is a Django-based YouTube-to-MP3 web application and audio/video utility suite founded and developed by **Fredrex Salac**.

## Release Information
- **Product:** HimigTube
- **Release:** New Year 2027 Edition (`v2.1.0`)
- **Scheduled Launch:** January 1, 2027 at 12:00 A.M. Philippine Standard Time (`Asia/Manila`, UTC+8)
- **Founder & Lead Developer:** Fredrex Salac

## What's New in New Year 2027 Edition
1. **Midnight Navy & Champagne Gold Visual Identity** — Redesigned responsive UI across `320px` to `1440px+` with accessible contrast, keyboard focus states, and mobile navigation drawer.
2. **New Year 2027 Loading Screen & Canvas Fireworks** — Lightweight Canvas fireworks (`fireworks.js`), animated equalizer, floating gold dust, and automatic `prefers-reduced-motion` support.
3. **Date-Gated New Year 2027 Greeting Popup** — Glassmorphism celebration card (`HAPPY NEW YEAR 2027!`) that activates strictly on/after **January 1, 2027 00:00 Asia/Manila** and displays once per browser via `localStorage`.
4. **4-Tool Converter Hub** — YouTube to MP3, Video to MP3, Music to Video, and Audio Bitrate Changer (`128k` / `192k` / `256k` / `320k`), plus dynamic **For You (FYP 2027)** mood shelf and OPM/Global discovery rails.
5. **SEO & Platform Hardening** — Preserved Google Search Console verification (`googlef7a4e737ec62d8fa.html`), `sitemap.xml`, `robots.txt`, Open Graph tags, canonical URLs, JSON-LD structured data, Django 5.2 `STORAGES` configuration, and mocked regression tests.

## Scheduled Production Deployment (GitHub Actions + Render)
See [docs/RELEASE_NEW_YEAR_2027.md](docs/RELEASE_NEW_YEAR_2027.md) for full release notes, Render `Auto-Deploy: Off` instructions, `RENDER_DEPLOY_HOOK_URL` secret setup, and post-launch workflow cleanup.

## Local Development & Testing
```bash
python -m venv venv
pip install -r requirements.txt
python manage.py check
python manage.py test converter -v 2
```
