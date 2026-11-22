# 🎂🎄 HimigTube v2.0.3 — 1st Anniversary · Christmas Edition 2026 (Django + yt-dlp + FFmpeg)

HimigTube is a Filipino-built music toolkit that wraps four conversion utilities inside a festive winter-night holiday UI with hugot copy, snowfall ambience, and PWA polish. Version **2.0.3 “1st Anniversary · Christmas Edition 2026”** celebrates HimigTube's first year with an animated Christmas cake & appreciation letter popup, snow-capped buttons, a snow-packed loading bar, and refreshed Pinoy Pasko & Global Holiday playlists aligned with the Philippine Data Privacy Act (R.A. 10173).

> 📅 Release snapshot: **November 2026 (Christmas Edition 2026 · v2.0.3)**  
> 🧑‍💻 Maintainer: **Fred Rex Salac (Computer Science Student)**  
> 🌐 Live preview: `https://himigtube.onrender.com` (Render free tier)  
> 🧱 Stack: Django 5.2 · Python 3.11+ · yt-dlp · FFmpeg · Mutagen · RapidAPI

---

## 🆕 What’s refreshed in v2.0.3 (Christmas Edition 2026)

| Theme | Highlights |
| --- | --- |
| **Snow-Packed Loading Screen** | Deep winter twilight sky, aurora borealis ribbons, canvas snowfall, festive fairy lights, and a Christmas candy-cane loading bar topped with a sculpted pack of snow, icicles, holly cluster, and gliding snowflake tracker. |
| **Christmas 2026 Homepage** | Cozy winter-night theme with twinkling fairy-light hero garland, ambient snowfall, snowy dividers, frosted snow-glass cards, and curated **Pinoy Pasko & Global Christmas 2026** discovery rails. |
| **Stabilized UI & Bug Fixes** | Rebuilt CSS without duplicate rules or broken media-query braces, aligned equal-height song cards, fixed apostrophe breaking in convert buttons, added drag-and-drop to all 3 upload tools, and prevented loading-spinner lockups on empty form submits or browser Back navigation. |
| **Multi-Feature Hub** | • YouTube → MP3 smart search<br>• Direct Video → MP3 upload<br>• 🎬 Music-to-Video (metadata-driven)<br>• 🎚 Bitrate Changer with FLAC option |
| **PWA & Offline (v2.0.3)** | Updated manifest metadata, cache-busted service worker (`himigtube-christmas-v2.0.3`) with network-first HTML routing and cache-first static assets. |
| **Data Privacy** | README + in-app modals reference R.A. 10173, cookie consent, minimal log retention, contact & takedown policies. |

---

## 🎁 Feature tour

### 1. Smart Search (YouTube → MP3)
- Debounced query hits the YouTube Search Python API + RapidAPI conversion endpoint.
- Dropdown suggestions with thumbnails, automatic logging to session history for personalization.
- Animated result cards, Christmas gradients, inline convert button w/ progress toast & auto-download.

### 2. Video Upload → MP3
- Drag & drop (100 MB limit) video container support (MP4, MOV, MKV, WebM, etc.).
- Uses FFmpeg via `ffmpeg-python` to extract audio, surfaces file info + progress components.

### 3. Music-to-Video (NEW)
- Accepts audio files, reads tags via Mutagen, falls back to filename parsing + FFprobe duration.
- Searches YouTube for official MV and prepares multi-quality downloads (720p/1080p/4K) through yt-dlp.
- Displays detected song, artist, and duration to prove metadata integration.

### 4. Bitrate Changer
- Upload audio, inspect bitrate with FFprobe, convert to 128/192/256/320 kbps or FLAC.
- Shows before/after sizes, persistent download link stored in `/media/converted`.

### Other niceties
- Hugot loading lines, meme GIFs, recommended playlists (Pinoy + global).
- Cookie consent, info modal, Terms & Privacy modal referencing Data Privacy Act.
- Installable PWA with offline cache for CSS/JS/logo and maskable icons.

---

## 🧱 Architecture / Stack

| Layer | Tools |
| --- | --- |
| Backend | Django 5.2, Python 3.11, django-urls + classless views, session-based history |
| Media pipeline | yt-dlp 2025.6, FFmpeg CLI (system dependency), ffmpeg-python helpers, Mutagen |
| Frontend | Vanilla HTML/CSS/JS, glowing gradients, Scroll-triggered animations, service worker |
| APIs | youtube-search-python, RapidAPI (`youtube-mp36`) for conversion fallback |
| Deployment | Render (Gunicorn + Whitenoise), `.env` for secrets, `dj-database-url` for managed DB |

---

## 📦 Requirements

See `requirements.txt` (Render build pack reads it). Key runtime deps:

```
Django==5.2.3
yt-dlp==2025.6.30
ffmpeg-python==0.2.0
pydub==0.25.1
mutagen==1.47.0
requests==2.31.0
youtube-search-python==1.6.5
python-dotenv==1.1.1
dj-database-url==3.0.1
httpx==0.24.1
gunicorn==21.2.0
whitenoise==6.6.0 (also pinned >=6,<7 for Render)
```

> **System packages:** FFmpeg binaries must be available on PATH for ffprobe + ffmpeg commands.

---

## ⚙️ Local setup

```bash
# 1. Clone
git clone https://github.com/fredrexsalac/himigtube.git
cd himigtube

# 2. Create virtualenv (optional but recommended)
python -m venv .venv
source .venv/Scripts/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1

# 3. Install deps
pip install -r requirements.txt

# 4. Configure env
cp .env.example .env   # or create manually, see table below

# 5. Run migrations + dev server
python manage.py migrate
python manage.py runserver
```

### Environment variables

| Var | Description |
| --- | --- |
| `SECRET_KEY` | Django secret. |
| `DEBUG` | `True/False`. |
| `RAPIDAPI_KEY` | Key for youtube-mp36 RapidAPI endpoint. |
| `RAPIDAPI_HOST` | Defaults to `youtube-mp36.p.rapidapi.com`. |
| `DATABASE_URL` | Optional; if absent Django uses sqlite. |
| `ALLOWED_HOSTS` | Comma-separated hosts for Render/custom domains. |

---

## 🗂 Project layout

```
himigtube/
├── himigtube/                 # Django project config
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── converter/                 # Core application
│   ├── views.py               # Search, conversion, bitrate, PWA endpoints
│   ├── urls.py
│   ├── static/converter/
│   │   ├── css/styles.css
│   │   ├── css/loading-screen.css
│   │   ├── js/script.js
│   │   └── sw.js
│   └── templates/converter/
│       ├── home.html
│       ├── result.html
│       ├── musicvideo_result.html
│       ├── bitrate_result.html
│       └── loading.html
├── media/                     # Generated MP3 / video assets
├── requirements.txt
└── README.md
```

---

## 🚀 Deploying to Render

1. Push latest code to GitHub.
2. In Render, create a **Web Service** → connect repo.
3. Set build command `pip install -r requirements.txt`.
4. Run command `gunicorn himigtube.wsgi`.
5. Add environment variables (see table).
6. Attach persistent disk if you want to retain generated media (optional).

Whitenoise serves static assets; `collectstatic` runs automatically when `DISABLE_COLLECTSTATIC` is not set.

---

## 🔐 Data & legal

- HimigTube does **not** store converted media long-term; temporary files clear via cron/script.
- Logs capture timestamp + hashed IP strictly for anti-abuse and PWA analytics.
- Terms/Privacy modal cite **R.A. 10173 (Data Privacy Act)** and list data subject rights (erasure, report requests).
- Respect original artists—tool is for personal, non-commercial use. Encourage supporting official platforms.

---

## 📬 Contact & support

- 📧 `fredrexsalac@gmail.com`
- ☕ Ko-fi: `https://ko-fi.com/s/21732092be`
- Issues/PRs welcome! Suggest hugot lines, UI tweaks, or new downloader modules.

> Made with ❤️ in the Philippines. Hugot + Meme + Music = Love.

