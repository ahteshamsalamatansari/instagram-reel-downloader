"""
High-level manager for batch downloading Instagram Reels with anti-detection and audio/video muxing.
"""
import logging
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from .config import DownloaderConfig
from .engines import BaseEngine, create_engine
from .stealth import random_delay
from .utils import (
    check_ffmpeg,
    download_file,
    extract_shortcode,
    format_file_size,
    mux_video_audio,
)

logger = logging.getLogger("instagram_downloader")

@dataclass
class DownloadResult:
    index: int
    shortcode: str
    url: str
    output_path: Optional[Path] = None
    file_size: int = 0
    duration_s: float = 0.0
    status: str = "failed"
    error: Optional[str] = None

class ReelDownloadManager:
    def __init__(self, config: Optional[DownloaderConfig] = None):
        self.config = config or DownloaderConfig()
        self.has_ffmpeg = check_ffmpeg()
        if not self.has_ffmpeg:
            logger.warning(
                "FFmpeg is not installed or not in PATH. Reels with separate DASH audio tracks may download without sound. "
                "Install FFmpeg for automatic high-quality audio muxing."
            )

    def download_single(self, engine: BaseEngine, url_or_code: str, index: int = 1, total: int = 1) -> DownloadResult:
        """Downloads a single reel using the running engine and muxes audio if needed."""
        start_time = time.time()
        shortcode = extract_shortcode(url_or_code)
        if not shortcode:
            return DownloadResult(
                index=index,
                shortcode="unknown",
                url=url_or_code,
                status="failed",
                error=f"Invalid reel URL or shortcode: {url_or_code}"
            )

        output_filename = f"{shortcode}.mp4"
        final_path = self.config.output_dir / output_filename

        print(f"\n[{index}/{total}] Extracting streams for: https://www.instagram.com/reel/{shortcode}/")
        stream_info = engine.extract_streams(url_or_code)

        if not stream_info.success or not stream_info.video_url:
            error_msg = stream_info.error_message or "No video stream could be extracted."
            print(f"  [-] Failed: {error_msg}")
            return DownloadResult(
                index=index,
                shortcode=shortcode,
                url=url_or_code,
                duration_s=time.time() - start_time,
                status="failed",
                error=error_msg
            )

        temp_dir = self.config.output_dir / ".tmp"
        temp_dir.mkdir(parents=True, exist_ok=True)
        temp_video = temp_dir / f"vid_{shortcode}.mp4"
        temp_audio = temp_dir / f"aud_{shortcode}.mp4"

        try:
            print(f"  [+] Downloading video stream ({stream_info.video_bitrate} bps)...")
            video_ok = download_file(
                stream_info.video_url,
                temp_video,
                user_agent=self.config.user_agent
            )
            if not video_ok or not temp_video.exists() or temp_video.stat().st_size == 0:
                return DownloadResult(
                    index=index,
                    shortcode=shortcode,
                    url=url_or_code,
                    duration_s=time.time() - start_time,
                    status="failed",
                    error="Failed to download video stream."
                )

            # Check if separate audio stream is present and ffmpeg is available
            has_audio = False
            if stream_info.audio_url and self.has_ffmpeg and self.config.prefer_mux:
                print("  [+] Downloading separate audio stream...")
                audio_ok = download_file(
                    stream_info.audio_url,
                    temp_audio,
                    user_agent=self.config.user_agent
                )
                if audio_ok and temp_audio.exists() and temp_audio.stat().st_size > 0:
                    has_audio = True

            # Assemble final file
            if has_audio:
                print("  [+] Muxing video + audio with FFmpeg (lossless)...")
                mux_ok = mux_video_audio(temp_video, temp_audio, final_path)
                if not mux_ok:
                    print("  [!] Muxing failed, falling back to raw video stream.")
                    if final_path.exists():
                        final_path.unlink()
                    os.replace(temp_video, final_path)
            else:
                if final_path.exists():
                    final_path.unlink()
                os.replace(temp_video, final_path)

            file_size = final_path.stat().st_size
            duration = round(time.time() - start_time, 2)
            print(f"  [✓] Successfully downloaded: {final_path.name} ({format_file_size(file_size)}) in {duration}s")

            return DownloadResult(
                index=index,
                shortcode=shortcode,
                url=url_or_code,
                output_path=final_path,
                file_size=file_size,
                duration_s=duration,
                status="success"
            )

        except Exception as e:
            logger.error(f"Download processing error for {shortcode}: {e}")
            return DownloadResult(
                index=index,
                shortcode=shortcode,
                url=url_or_code,
                duration_s=time.time() - start_time,
                status="failed",
                error=str(e)
            )
        finally:
            # Clean temporary files
            for p in [temp_video, temp_audio]:
                if p.exists():
                    try:
                        p.unlink()
                    except Exception:
                        pass

    def download_batch(self, reel_urls: List[str]) -> List[DownloadResult]:
        """
        Downloads a list of reels (e.g. 10 reels) sequentially with anti-spam delays.
        """
        # Clean and filter URLs
        valid_urls = []
        for u in reel_urls:
            u_clean = u.strip()
            if u_clean and not u_clean.startswith("#"):
                valid_urls.append(u_clean)

        total = len(valid_urls)
        print(f"\n==================================================")
        print(f" Starting Instagram Reel Downloader")
        print(f" Engine:      {self.config.engine.capitalize()}")
        print(f" Headless:    {self.config.headless}")
        print(f" Reels:       {total} to process")
        print(f" Output Dir:  {self.config.output_dir.resolve()}")
        print(f" Anti-Spam:   {self.config.min_delay_between_reels}s - {self.config.max_delay_between_reels}s random delay")
        print(f"==================================================")

        results = []
        engine = create_engine(self.config.engine, self.config)

        try:
            with engine:
                for idx, url in enumerate(valid_urls, 1):
                    res = self.download_single(engine, url, index=idx, total=total)
                    results.append(res)

                    # Apply humanized delay between reels if there are more reels to download
                    if idx < total:
                        delay = round(
                            random_delay_val := __import__("random").uniform(
                                self.config.min_delay_between_reels,
                                self.config.max_delay_between_reels
                            ),
                            2
                        )
                        print(f"  [~] Anti-spam delay: waiting {delay}s before next reel...")
                        time.sleep(delay)

        finally:
            # Clean up temp dir if empty
            temp_dir = self.config.output_dir / ".tmp"
            if temp_dir.exists():
                try:
                    temp_dir.rmdir()
                except Exception:
                    pass

        self.print_summary(results)
        return results

    def print_summary(self, results: List[DownloadResult]):
        """Prints a well-formatted summary table of batch download results."""
        successes = [r for r in results if r.status == "success"]
        failures = [r for r in results if r.status != "success"]
        total_size = sum(r.file_size for r in successes)
        total_time = sum(r.duration_s for r in results)

        print("\n" + "=" * 65)
        print(" DOWNLOAD SUMMARY")
        print("=" * 65)
        print(f"Total Processed: {len(results)}")
        print(f"Successful:      {len(successes)} / {len(results)}")
        print(f"Failed:          {len(failures)}")
        print(f"Total Download:  {format_file_size(total_size)}")
        print(f"Total Time:      {round(total_time, 1)}s")
        print("-" * 65)

        for r in results:
            status_symbol = "[✓]" if r.status == "success" else "[✗]"
            size_str = format_file_size(r.file_size) if r.status == "success" else "0 B"
            info_str = f"{r.output_path.name if r.output_path else r.shortcode} ({size_str})"
            if r.status != "success":
                info_str += f" - Error: {r.error}"
            print(f"{status_symbol} #{r.index:02d} {r.shortcode:14s} | {info_str}")
        print("=" * 65 + "\n")
