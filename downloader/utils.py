"""
Helper utilities for URL extraction, stream cleaning, downloading, and FFmpeg muxing.
"""
import base64
import json
import logging
import os
import re
import shutil
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Dict, Optional, Tuple

logger = logging.getLogger("instagram_downloader")

REEL_SHORTCODE_REGEX = re.compile(
    r"(?:https?://)?(?:www\.)?instagram\.com/(?:reel|reels|p)/([A-Za-z0-9_-]+)",
    re.IGNORECASE
)

def extract_shortcode(url: str) -> Optional[str]:
    """
    Extracts the Instagram shortcode from a given URL or raw shortcode.
    """
    url = url.strip()
    match = REEL_SHORTCODE_REGEX.search(url)
    if match:
        return match.group(1)
    
    # If the user passed raw shortcode (e.g., DgLBIFYxY4O)
    if re.match(r"^[A-Za-z0-9_-]{8,15}$", url):
        return url
    
    return None

def normalize_reel_url(url_or_code: str) -> str:
    """
    Returns a standardized public reel URL for a given URL or shortcode.
    """
    shortcode = extract_shortcode(url_or_code)
    if not shortcode:
        raise ValueError(f"Invalid Instagram reel URL or shortcode: {url_or_code}")
    return f"https://www.instagram.com/reel/{shortcode}/"

def clean_stream_url(url: str) -> str:
    """
    Removes partial byte range parameters (bytestart, byteend) so the full file can be fetched.
    """
    parsed = urllib.parse.urlparse(url)
    params = urllib.parse.parse_qs(parsed.query)
    filtered = {k: v for k, v in params.items() if k not in ["bytestart", "byteend"]}
    new_query = urllib.parse.urlencode(filtered, doseq=True)
    return urllib.parse.urlunparse((parsed.scheme, parsed.netloc, parsed.path, parsed.params, new_query, parsed.fragment))

def parse_efg_metadata(url: str) -> Dict[str, any]:
    """
    Parses the base64-encoded 'efg' parameter from Meta/Instagram CDN URLs to inspect bitrate and stream type.
    """
    parsed = urllib.parse.urlparse(url)
    params = urllib.parse.parse_qs(parsed.query)
    efg_raw = params.get("efg", [""])[0]
    if not efg_raw:
        return {}
    try:
        pad = len(efg_raw) % 4
        if pad:
            efg_raw += "=" * (4 - pad)
        decoded = base64.b64decode(efg_raw).decode("utf-8", errors="ignore")
        return json.loads(decoded)
    except Exception:
        return {}

def download_file(url: str, dest_path: Path, user_agent: str, referer: str = "https://www.instagram.com/") -> bool:
    """
    Downloads a binary stream from URL to destination with realistic browser headers.
    """
    dest_path = Path(dest_path)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": user_agent,
            "Referer": referer,
            "Accept": "*/*",
            "Accept-Encoding": "identity",
            "Connection": "keep-alive"
        }
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp, open(dest_path, "wb") as f:
            shutil.copyfileobj(resp, f)
        return True
    except Exception as e:
        logger.error(f"Failed to download stream from {url[:80]}...: {e}")
        if dest_path.exists():
            dest_path.unlink()
        return False

def check_ffmpeg() -> bool:
    """
    Checks if ffmpeg is accessible on the system.
    """
    return shutil.which("ffmpeg") is not None

def mux_video_audio(video_path: Path, audio_path: Path, output_path: Path) -> bool:
    """
    Losslessly muxes separate video and audio streams into a single MP4 container using FFmpeg.
    """
    if not check_ffmpeg():
        logger.warning("FFmpeg not found. Cannot mux video and audio. Defaulting to video stream.")
        return False

    cmd = [
        "ffmpeg",
        "-y",
        "-i", str(video_path),
        "-i", str(audio_path),
        "-c", "copy",
        "-movflags", "+faststart",
        str(output_path)
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if result.returncode == 0 and output_path.exists() and output_path.stat().st_size > 0:
            return True
        else:
            logger.warning(f"FFmpeg muxing returned code {result.returncode}: {result.stderr[:200]}")
            return False
    except Exception as e:
        logger.error(f"Error during FFmpeg execution: {e}")
        return False

def format_file_size(size_in_bytes: int) -> str:
    """
    Formats byte size to a human-readable string (KB, MB, GB).
    """
    if size_in_bytes < 1024:
        return f"{size_in_bytes} B"
    elif size_in_bytes < 1024 * 1024:
        return f"{size_in_bytes / 1024:.1f} KB"
    elif size_in_bytes < 1024 * 1024 * 1024:
        return f"{size_in_bytes / (1024 * 1024):.2f} MB"
    else:
        return f"{size_in_bytes / (1024 * 1024 * 1024):.2f} GB"
