"""
Configuration constants and settings for Instagram Reel Downloader.
"""
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

DEFAULT_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0"
]

@dataclass
class DownloaderConfig:
    # Output settings
    output_dir: Path = field(default_factory=lambda: Path("downloads"))
    
    # Engine: 'playwright' or 'selenium'
    engine: str = "playwright"
    
    # Browser display
    headless: bool = True
    
    # Human-like delay ranges (seconds)
    min_delay_between_reels: float = 2.5
    max_delay_between_reels: float = 5.5
    
    min_watch_delay: float = 1.5
    max_watch_delay: float = 3.5
    
    # Page navigation timeout (seconds)
    page_timeout: int = 40
    
    # User-Agent and viewport
    user_agent: Optional[str] = None
    viewport_width: int = 1280
    viewport_height: int = 800
    
    # Persistent profile path (optional)
    user_data_dir: Optional[Path] = None
    
    # Muxing
    prefer_mux: bool = True
    
    def __post_init__(self):
        self.output_dir = Path(self.output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        if not self.user_agent:
            self.user_agent = DEFAULT_USER_AGENTS[0]
