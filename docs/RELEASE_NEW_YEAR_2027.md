# HimigTube New Year 2027 Edition — Release & Operations Guide

- **Product:** HimigTube
- **Version:** `2.1.0` (`New Year 2027 Edition`)
- **Tagline:** **New Year. Fresh Beginnings. Endless Music. One HimigTube.**
- **Founder & Lead Developer:** Fredrex Salac
- **Scheduled Production Release:** January 1, 2027, 12:00:00 A.M. `Asia/Manila` (UTC+8)

---

## Changelog (v2.0.3 -> v2.1.0)
- **Visual Identity:** Replaced seasonal Christmas/snow styling with Midnight Navy, Deep Blue, Champagne Gold, Silver, and Cyan accents.
- **Loading Screen:** Added animated logo ring, equalizer bars, progress indicator, and `fireworks.js` Canvas celebration with `prefers-reduced-motion` support.
- **New Year Greeting Popup:** Added `#newYearPopup` with configurable window (`NEW_YEAR_RELEASE_AT` / `NEW_YEAR_POPUP_START` / `NEW_YEAR_POPUP_END`), `localStorage` persistence, and Escape/keyboard dismissal.
- **Backend & SEO:** Added `converter/context_processors.py`, `converter/music_pools.py`, `robots.txt`, `sitemap.xml`, `googlef7a4e737ec62d8fa.html` route, Django 5.2 `STORAGES`, and input/extension/size validation.
- **Testing:** Added mocked regression suite in `converter/tests.py`.

---

## Required Manual Configuration Before December 31, 2026

### 1. Disable Render Auto-Deploy on GitHub Push
To ensure pushing the New Year 2027 code to GitHub does **not** publish it early:
1. Open the **Render Dashboard** -> select the **HimigTube** web service.
2. Go to **Settings** -> **Build & Deploy**.
3. Set **Auto-Deploy** to **No** (Off). (`render.yaml` also sets `autoDeploy: false`.)
4. Copy the **Deploy Hook** URL from **Settings** -> **Build & Deploy** -> **Deploy Hook**.

### 2. Add the GitHub Repository Secret
1. Open your GitHub repository -> **Settings** -> **Secrets and variables** -> **Actions**.
2. Click **New repository secret**.
3. Name: `RENDER_DEPLOY_HOOK_URL`
4. Value: paste your Render Deploy Hook URL. *(Never commit this URL to source code, docs, or workflows.)*

### 3. Verify Default Branch & Dry-Run
- Ensure `.github/workflows/new-year-2027-release.yml` is committed to the default branch (`main`).
- You may safely test via **Actions** -> **HimigTube New Year 2027 Scheduled Production Release** -> **Run workflow** leaving `confirm_deploy` as `DRY-RUN`.

---

## How the Scheduled Release Works
- Cron `50 15 31 12 *` triggers at **23:50 Asia/Manila on December 31, 2026**.
- The workflow checks the exact date/year in `Asia/Manila`, waits in a loop until **2027-01-01 00:00:00 Asia/Manila**, validates `RENDER_DEPLOY_HOOK_URL`, and sends a single `POST` request to Render with concurrency protection.

---

## Post-Release Cleanup (After January 1, 2027)
Once the production deploy succeeds on January 1, 2027:
1. **Disable or delete** `.github/workflows/new-year-2027-release.yml` (either disable the workflow in GitHub **Actions** UI or remove the file in a commit) so the December 31 cron cannot trigger in future years.
2. Re-enable **Auto-Deploy** in Render if you want normal push-based deployments going forward.
