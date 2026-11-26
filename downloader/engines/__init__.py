"""
Browser automation engines package.
"""
from .base import BaseEngine, MediaStreamInfo
from .playwright_engine import PlaywrightEngine
from .selenium_engine import SeleniumEngine

def create_engine(engine_name: str, config):
    engine_name = engine_name.lower().strip()
    if engine_name == "playwright":
        return PlaywrightEngine(config)
    elif engine_name == "selenium":
        return SeleniumEngine(config)
    else:
        raise ValueError(f"Unknown engine '{engine_name}'. Supported engines are 'playwright' and 'selenium'.")

__all__ = ["BaseEngine", "MediaStreamInfo", "PlaywrightEngine", "SeleniumEngine", "create_engine"]
