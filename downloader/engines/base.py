"""
Base interface and dataclasses for browser automation engines.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional
from ..config import DownloaderConfig

@dataclass
class MediaStreamInfo:
    shortcode: str
    video_url: Optional[str] = None
    audio_url: Optional[str] = None
    video_bitrate: int = 0
    title: Optional[str] = None
    success: bool = False
    error_message: Optional[str] = None

class BaseEngine(ABC):
    def __init__(self, config: DownloaderConfig):
        self.config = config

    @abstractmethod
    def start(self):
        """Starts the browser instance."""
        pass

    @abstractmethod
    def close(self):
        """Closes the browser instance."""
        pass

    @abstractmethod
    def extract_streams(self, reel_url: str) -> MediaStreamInfo:
        """Navigates to the reel page and extracts video and audio stream URLs."""
        pass

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
