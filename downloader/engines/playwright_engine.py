"""
Playwright-based stealth engine for Instagram Reel extraction.
"""
import logging
import random
import time
from typing import Dict, List, Optional
from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page
from playwright_stealth import Stealth

from .base import BaseEngine, MediaStreamInfo
from ..config import DownloaderConfig
from ..stealth import STEALTH_INIT_SCRIPT, random_delay
from ..utils import clean_stream_url, extract_shortcode, normalize_reel_url, parse_efg_metadata

logger = logging.getLogger("instagram_downloader")

class PlaywrightEngine(BaseEngine):
    def __init__(self, config: DownloaderConfig):
        super().__init__(config)
        self.pw = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None

    def start(self):
        """Initializes Chromium with evasion flags and stealth context."""
        if self.browser:
            return

        self.pw = sync_playwright().start()

        launch_args = [
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
            "--disable-infobars",
            "--disable-dev-shm-usage",
            "--disable-web-security",
            "--lang=en-US,en"
        ]

        logger.info(f"Launching Playwright Chromium (headless={self.config.headless})...")
        self.browser = self.pw.chromium.launch(
            headless=self.config.headless,
            args=launch_args
        )

        context_kwargs = {
            "user_agent": self.config.user_agent,
            "viewport": {"width": self.config.viewport_width, "height": self.config.viewport_height},
            "locale": "en-US",
            "timezone_id": "America/New_York",
            "permissions": ["notifications"],
            "has_touch": False,
            "is_mobile": False,
        }

        if self.config.user_data_dir:
            self.context = self.pw.chromium.launch_persistent_context(
                str(self.config.user_data_dir),
                headless=self.config.headless,
                args=launch_args,
                **context_kwargs
            )
        else:
            self.context = self.browser.new_context(**context_kwargs)

        # Apply stealth hooks
        try:
            stealth = Stealth()
            stealth.apply_stealth_sync(self.context)
        except Exception as e:
            logger.debug(f"playwright_stealth hook notice: {e}")

        # Inject custom comprehensive evasions
        self.context.add_init_script(STEALTH_INIT_SCRIPT)

    def close(self):
        """Cleanly shuts down context and browser."""
        try:
            if self.context:
                self.context.close()
            if self.browser:
                self.browser.close()
            if self.pw:
                self.pw.stop()
        except Exception as e:
            logger.debug(f"Error closing Playwright browser: {e}")
        finally:
            self.context = None
            self.browser = None
            self.pw = None

    def extract_streams(self, url_or_code: str) -> MediaStreamInfo:
        """Navigates to reel URL and intercepts full quality video and audio streams."""
        shortcode = extract_shortcode(url_or_code)
        if not shortcode:
            return MediaStreamInfo(shortcode="unknown", success=False, error_message=f"Invalid URL: {url_or_code}")

        reel_url = normalize_reel_url(shortcode)
        logger.info(f"[Playwright] Navigating to {reel_url}")

        if not self.context:
            self.start()

        page = self.context.new_page()
        captured_streams: Dict[str, dict] = {}

        def on_response(response):
            url = response.url
            ct = response.headers.get("content-type", "")
            if "video" in ct or ".mp4" in url or ".m4a" in url:
                base_clean_url = clean_stream_url(url)
                if base_clean_url not in captured_streams:
                    meta = parse_efg_metadata(url)
                    tag = meta.get("vencode_tag", "")
                    bitrate = meta.get("bitrate", 0)
                    captured_streams[base_clean_url] = {
                        "url": base_clean_url,
                        "tag": tag,
                        "bitrate": bitrate,
                        "content_type": ct
                    }

        page.on("response", on_response)

        try:
            # Navigate with natural network wait
            page.goto(reel_url, wait_until="networkidle", timeout=self.config.page_timeout * 1000)

            # Human simulation: small scroll and mouse movement
            x = random.randint(350, 650)
            y = random.randint(250, 450)
            page.mouse.move(x, y)
            page.mouse.wheel(0, random.randint(60, 120))
            random_delay(0.4, 0.8)
            page.mouse.wheel(0, -random.randint(30, 60))

            # Dismiss any popup/dialog if visible
            page.evaluate("""() => {
                const elements = document.querySelectorAll('div[role="dialog"] button, button[type="button"], div[role="button"]');
                for (const el of elements) {
                    const txt = (el.innerText || el.getAttribute('aria-label') || '').toLowerCase();
                    if (txt.includes('close') || txt.includes('not now') || txt.includes('cancel')) {
                        if (typeof el.click === 'function') {
                            el.click();
                        } else {
                            el.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
                        }
                        break;
                    }
                }
            }""")

            # Simulate watching time
            random_delay(self.config.min_watch_delay, self.config.max_watch_delay)

            # Extract title / description
            title = page.title()

            # Separate video and audio streams
            video_url = None
            audio_url = None
            best_bitrate = -1

            for s in captured_streams.values():
                tag = s["tag"].lower()
                bitrate = s["bitrate"]
                url = s["url"]
                if "audio" in tag or "heaac" in tag:
                    audio_url = url
                else:
                    if bitrate > best_bitrate:
                        best_bitrate = bitrate
                        video_url = url

            # Fallback 1: if no video_url yet but streams exist
            if not video_url and captured_streams:
                first_item = list(captured_streams.values())[0]
                video_url = first_item["url"]

            # Fallback 2: Check DOM video element if network interception didn't yield anything
            if not video_url:
                dom_video_src = page.evaluate("""() => {
                    const v = document.querySelector('video');
                    if (v && v.src && !v.src.startsWith('blob:')) return v.src;
                    const s = document.querySelector('video source');
                    if (s && s.src && !s.src.startsWith('blob:')) return s.src;
                    return null;
                }""")
                if dom_video_src:
                    video_url = clean_stream_url(dom_video_src)

            if video_url:
                return MediaStreamInfo(
                    shortcode=shortcode,
                    video_url=video_url,
                    audio_url=audio_url,
                    video_bitrate=best_bitrate,
                    title=title,
                    success=True
                )
            else:
                return MediaStreamInfo(
                    shortcode=shortcode,
                    success=False,
                    error_message="Could not locate video stream. The reel may be private or restricted."
                )

        except Exception as e:
            logger.error(f"[Playwright] Error extracting reel {shortcode}: {e}")
            return MediaStreamInfo(shortcode=shortcode, success=False, error_message=str(e))
        finally:
            try:
                page.close()
            except Exception:
                pass
