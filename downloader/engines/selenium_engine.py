"""
Selenium-based stealth engine for Instagram Reel extraction.
"""
import json
import logging
import random
import time
from typing import Dict, Optional
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium_stealth import stealth

from .base import BaseEngine, MediaStreamInfo
from ..config import DownloaderConfig
from ..stealth import STEALTH_INIT_SCRIPT, random_delay, simulate_human_viewing_selenium
from ..utils import clean_stream_url, extract_shortcode, normalize_reel_url, parse_efg_metadata

logger = logging.getLogger("instagram_downloader")

class SeleniumEngine(BaseEngine):
    def __init__(self, config: DownloaderConfig):
        super().__init__(config)
        self.driver: Optional[webdriver.Chrome] = None

    def start(self):
        """Initializes ChromeDriver with anti-detection options, CDP logging, and stealth scripts."""
        if self.driver:
            return

        options = Options()
        if self.config.headless:
            options.add_argument("--headless=new")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument(f"--user-agent={self.config.user_agent}")
        options.add_argument(f"--window-size={self.config.viewport_width},{self.config.viewport_height}")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)

        if self.config.user_data_dir:
            options.add_argument(f"--user-data-dir={self.config.user_data_dir}")

        # Enable network log capture via CDP
        options.set_capability("goog:loggingPrefs", {"performance": "ALL"})

        logger.info(f"Launching Selenium Chrome (headless={self.config.headless})...")
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=options)

        # Apply selenium-stealth
        try:
            stealth(
                self.driver,
                languages=["en-US", "en"],
                vendor="Google Inc.",
                platform="Win32",
                webgl_vendor="Intel Inc.",
                renderer="Intel Iris OpenGL Engine",
                fix_hairline=True,
            )
        except Exception as e:
            logger.debug(f"selenium_stealth hook notice: {e}")

        # Inject custom comprehensive stealth script on new documents
        try:
            self.driver.execute_cdp_cmd(
                "Page.addScriptToEvaluateOnNewDocument",
                {"source": STEALTH_INIT_SCRIPT}
            )
        except Exception as e:
            logger.debug(f"CDP script injection error: {e}")

    def close(self):
        """Cleanly closes Chrome driver."""
        try:
            if self.driver:
                self.driver.quit()
        except Exception as e:
            logger.debug(f"Error quitting Selenium driver: {e}")
        finally:
            self.driver = None

    def extract_streams(self, url_or_code: str) -> MediaStreamInfo:
        """Navigates to reel URL and extracts video and audio stream URLs from CDP network logs."""
        shortcode = extract_shortcode(url_or_code)
        if not shortcode:
            return MediaStreamInfo(shortcode="unknown", success=False, error_message=f"Invalid URL: {url_or_code}")

        reel_url = normalize_reel_url(shortcode)
        logger.info(f"[Selenium] Navigating to {reel_url}")

        if not self.driver:
            self.start()

        captured_streams: Dict[str, dict] = {}

        try:
            # Clear previous performance logs
            try:
                self.driver.get_log("performance")
            except Exception:
                pass

            self.driver.set_page_load_timeout(self.config.page_timeout)
            self.driver.get(reel_url)

            # Human viewing simulation
            simulate_human_viewing_selenium(
                self.driver,
                min_watch=self.config.min_watch_delay,
                max_watch=self.config.max_watch_delay
            )

            # Parse performance logs for network responses
            logs = self.driver.get_log("performance")
            for entry in logs:
                try:
                    msg = json.loads(entry["message"])["message"]
                    if msg.get("method") == "Network.responseReceived":
                        resp = msg.get("params", {}).get("response", {})
                        url = resp.get("url", "")
                        mime = resp.get("mimeType", "")
                        if "video" in mime or ".mp4" in url or ".m4a" in url:
                            base_clean = clean_stream_url(url)
                            if base_clean not in captured_streams:
                                meta = parse_efg_metadata(url)
                                tag = meta.get("vencode_tag", "")
                                bitrate = meta.get("bitrate", 0)
                                captured_streams[base_clean] = {
                                    "url": base_clean,
                                    "tag": tag,
                                    "bitrate": bitrate,
                                    "content_type": mime
                                }
                except Exception:
                    continue

            # Separate video and audio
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

            if not video_url and captured_streams:
                first_item = list(captured_streams.values())[0]
                video_url = first_item["url"]

            # Fallback to DOM video element
            if not video_url:
                dom_video_src = self.driver.execute_script("""
                    const v = document.querySelector('video');
                    if (v && v.src && !v.src.startsWith('blob:')) return v.src;
                    const s = document.querySelector('video source');
                    if (s && s.src && !s.src.startsWith('blob:')) return s.src;
                    return null;
                """)
                if dom_video_src:
                    video_url = clean_stream_url(dom_video_src)

            title = self.driver.title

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
                    error_message="Could not locate video stream in network logs or DOM."
                )

        except Exception as e:
            logger.error(f"[Selenium] Error extracting reel {shortcode}: {e}")
            return MediaStreamInfo(shortcode=shortcode, success=False, error_message=str(e))
