# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview
This is the ultimate Twitter scraper tool that combines Bird CLI for data collection and Playwright with stealth technology for screenshot capture. It searches for tweets containing specific keywords, downloads all media resources, and saves each tweet in its own folder with full content and screenshots.

## Key Files
- `ultimate_twitter_scraper_v2.py` - The ultimate scraper script (Bird CLI + Playwright + Stealth)
- `pyproject.toml` - Python dependencies (Playwright, playwright-stealth)
- `README_TWITTER_SCRAPER.md` - Chinese user documentation
- `SETUP_CHROME_DEVTOOLS.md` - Chrome DevTools MCP setup guide for WSL2

## Common Commands

### Installation
1. Install Python dependencies:
```bash
uv sync
```

2. Install Playwright browsers:
```bash
playwright install chromium
```

3. Install Bird CLI (external tool):
```bash
# Follow instructions at https://github.com/neet/bird
# Typically: npm install -g bird-cli
# Or using pnpm: pnpm add -g bird
```

4. Configure Bird CLI login:
```bash
bird login
```

### Running the Scraper
```bash
uv run ultimate_twitter_scraper_v2.py
```

## Architecture
- **Technology**: Python 3.14+ with Playwright (Chromium), playwright-stealth, and Bird CLI
- **Keywords**: ["男娘", "femboy", "sissy", "伪娘", "cd", "mtf", "ladyboy"]
- **Output Directories**:
  - `twitter_posts/` - Individual tweet folders (one per tweet)
  - `screenshots/` - Screenshots of tweet pages
- **Configuration Constants** (in ultimate_twitter_scraper_v2.py):
  - `TWEETS_PER_KEYWORD = 20` - Number of tweets to search per keyword
  - `MAX_TWEETS_TO_PROCESS = 10` - Maximum tweets to process
  - `FILTER_CONDITIONS = {"likes": 200}` - Filter conditions dictionary: {"field_name": min_value}
  - `PLAYWRIGHT_TIMEOUT = 60000` - Timeout in milliseconds
  - `SCREENSHOT_DELAY = 3` - Seconds to wait before screenshot
  - `SCREENSHOT_WIDTH = 800` - Fallback screenshot width
  - `SCREENSHOT_HEIGHT = 1200` - Fallback screenshot height
  - `SCREENSHOT_MODE = "both"` - Screenshot mode: "none", "mobile", "desktop", "both"
  - `HIGH_RESOLUTION = True` - Enable high-resolution mode (2K viewport)
  - `HIGH_RES_VIEWPORT = {"width": 2560, "height": 1440}` - 2K resolution viewport
  - `SCREENSHOT_QUALITY_MOBILE = 95` - Mobile screenshot quality (1-100)
  - `SCREENSHOT_QUALITY_DESKTOP = 95` - Desktop screenshot quality (1-100)
  - Desktop mode: viewport 1600x900, captures tweet element with margins (max width 1000px)
  - High-resolution mode: overrides viewport to 2560x1440 with device_scale_factor=2.0

## Workflow
1. Checks Bird CLI installation and login status
2. Searches for tweets matching keywords using Bird CLI
3. For each matching tweet:
   - Creates individual tweet folder under `twitter_posts/<tweet_id>/`
   - Downloads all media files (images, videos) to `media/` subfolder
   - Saves tweet metadata as `tweet.json`
4. Launches Chromium browser with stealth technology (bypasses detection)
   - Uses mobile mode (Android Chrome) or desktop mode based on `SCREENSHOT_MODE`
   - Uses high-resolution mode (2560x1440 viewport, device_scale_factor=2.0) if `HIGH_RESOLUTION = True`
5. Navigates to each tweet URL and captures tweet-specific screenshots in selected modes
   - Mobile mode: Captures entire tweet element with margins (viewport 390x844)
   - Desktop mode: Captures entire tweet element with margins (max width 1000px, viewport 1600x900)
   - Can capture both modes if `SCREENSHOT_MODE = "both"`
6. Saves screenshots to `screenshots_mobile/` and/or `screenshots_desktop/` folders
7. Updates tweet metadata with screenshot path
8. Generates summary report

## Output Structure

### Root Directories
```
twitter_posts/          # All tweet data
├── <tweet_id_1>/       # Individual tweet folder
│   ├── tweet.json      # Tweet metadata (text, author, likes, etc.)
│   └── media/          # Downloaded media files
│       ├── media_1.jpg
│       └── media_2.mp4
├── <tweet_id_2>/
│   └── ...
└── summary_YYYYMMDD_HHMMSS.json  # Processing summary

screenshots_mobile/       # Mobile screenshots
├── tweet_<id>_YYYYMMDD_HHMMSS.png
└── ...
screenshots_desktop/      # Desktop screenshots
├── tweet_<id>_YYYYMMDD_HHMMSS.png
└── ...
```

### Tweet JSON Structure
```json
{
  "id": "tweet_id",
  "text": "full tweet text",
  "keywords": ["matched", "keywords"],
  "likes": 123,
  "url": "https://twitter.com/i/status/tweet_id",
  "author": {"username": "...", "name": "...", "id": "..."},
  "createdAt": "timestamp",
  "media": [...],
  "media_downloaded": 2,
  "media_total": 2,
  "screenshot_path": "screenshots_mobile/tweet_id_YYYYMMDD_HHMMSS.png",
  "screenshot_path_mobile": "screenshots_mobile/tweet_id_YYYYMMDD_HHMMSS.png",
  "screenshot_path_desktop": "screenshots_desktop/tweet_id_YYYYMMDD_HHMMSS.png"
}
```

## Important Notes
- Bird CLI must be installed and logged in (run `bird login` first)
- Browser runs with stealth technology to bypass Twitter detection
- Each tweet gets its own folder with complete data
- Media files are downloaded to tweet-specific `media/` folders
- Screenshots are saved to root `screenshots/` folder
- The script uses persistent browser context for efficiency
- Configure `BIRD_PATH`, `USER_DATA_DIR`, and `EXECUTABLE_PATH` in script if needed
