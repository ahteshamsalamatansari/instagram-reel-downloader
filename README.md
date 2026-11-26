# Instagram Reel Batch Downloader 🎬

A robust, stealthy Python downloader for Instagram Reels from public accounts. Designed with human-behavior simulation and anti-bot evasions so requests **do not trigger rate limits, spam flags, or bot blocks**.

Supports both **Playwright** (default, high-performance) and **Selenium** engines, with automatic **lossless audio + video muxing** via FFmpeg.

---

## ✨ Features

- **Anti-Bot & Anti-Spam Evasion**:
  - Masked `navigator.webdriver`, realistic plugins, fake WebGL vendor, mocked permissions.
  - Integration with `playwright-stealth` and `selenium-stealth`.
  - Realistic browser headers, modern desktop User-Agents, and standard 1280x800 viewport.
  - Humanized behavior: subtle randomized scrolling, mouse movements, and natural viewing pauses.
  - Configurable randomized delays between consecutive downloads (e.g. 2.5s – 5.5s) to avoid spamming the server.
- **Dual Engine Architecture**:
  - **Playwright** (Default): Fast, asynchronous network stream interception.
  - **Selenium**: Full Chrome automation with Chrome DevTools Protocol (CDP) performance log capture.
- **Full Quality Audio & Video**:
  - Instagram streams reels as separate DASH tracks (high-bitrate video + AAC audio).
  - Automatically captures the highest-bitrate video stream and AAC audio track, then losslessly muxes them via FFmpeg into a clean `.mp4`.
- **Flexible Input for 10 Reels (or more)**:
  - Provide URLs via CLI arguments.
  - Provide a `.txt` file containing 10 URLs.
  - Interactive multi-line paste mode.
- **Clean Batch Processing**:
  - Progress tracker `[1/10]`, real-time file size reporting, and a summary table at the end.

---

## 🚀 Quick Start

### 1. Requirements

- Python 3.10+
- FFmpeg (Installed on system for audio/video muxing)

Install dependencies:
```bash
pip install -r requirements.txt
playwright install chromium
```

---

## 📖 Usage Examples

### Option A: Download from a file containing 10 links
```bash
python main.py --file sample_reels.txt
```

### Option B: Pass 10 reel links directly via CLI
```bash
python main.py \
  https://www.instagram.com/reel/DgLBIFYxY4O/ \
  https://www.instagram.com/reel/Dfz_ew4hKVX/ \
  https://www.instagram.com/reel/Df7khkFoAZq/ \
  https://www.instagram.com/reel/DfxQeYNtW-_/ \
  https://www.instagram.com/reel/Dfp2916y8mk/ \
  https://www.instagram.com/reel/Df7IliPMXjl/ \
  https://www.instagram.com/reel/Df2aGgPtPZQ/ \
  https://www.instagram.com/reel/DfpG81Cs-so/ \
  https://www.instagram.com/reel/DgF28H6PcXh/ \
  https://www.instagram.com/reel/DgKljOfs6Gq/
```

### Option C: Interactive Mode
Run without arguments and paste your links when prompted:
```bash
python main.py
```

### Option D: Using the Selenium Engine
```bash
python main.py --file sample_reels.txt --engine selenium
```

### Option E: Customizing Output & Delays
```bash
# Save to custom folder with 3 to 7 second random delays
python main.py --file sample_reels.txt --output my_reels --min-delay 3.0 --max-delay 7.0
```

### Option F: Visible (Headed) Browser Mode
To watch the browser navigate and interact with the page:
```bash
python main.py --file sample_reels.txt --headed
```

---

## 🛠️ CLI Options Reference

| Flag | Description | Default |
|------|-------------|---------|
| `urls` | One or more Instagram Reel links or shortcodes | None |
| `-f, --file` | Path to text file containing links (1 per line) | None |
| `-e, --engine` | Automation engine (`playwright` or `selenium`) | `playwright` |
| `-o, --output` | Destination folder for saved `.mp4` files | `./downloads` |
| `--headed` | Open browser window visually (headed mode) | `False` (Headless) |
| `--min-delay` | Minimum randomized delay between reels in seconds | `2.5` |
| `--max-delay` | Maximum randomized delay between reels in seconds | `5.5` |

---

## 📁 Project Structure

```
instagram_downloader/
├── requirements.txt         # Dependencies (playwright, selenium, stealth)
├── sample_reels.txt         # 10 sample public reel links for testing
├── main.py                  # CLI entrypoint
├── downloader/
│   ├── __init__.py
│   ├── config.py            # Settings, defaults, user agents
│   ├── utils.py             # URL parser, stream cleaner, FFmpeg muxer
│   ├── stealth.py           # Evasion scripts, human scroll & mouse simulation
│   ├── manager.py           # Batch download coordinator & summary reporter
│   └── engines/
│       ├── __init__.py
│       ├── base.py          # Base engine interface & MediaStreamInfo
│       ├── playwright_engine.py  # Playwright implementation
│       └── selenium_engine.py    # Selenium implementation
└── downloads/               # Downloaded .mp4 files
```
