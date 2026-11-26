#!/usr/bin/env python3
"""
Instagram Reel Batch Downloader CLI
Downloads public Instagram reels using Playwright or Selenium with anti-bot evasion and FFmpeg audio/video muxing.
"""
import argparse
import sys
from pathlib import Path
from typing import List

from downloader import DownloaderConfig, ReelDownloadManager

def parse_args():
    parser = argparse.ArgumentParser(
        description="Download public Instagram Reels with anti-detection and full quality audio/video."
    )
    parser.add_argument(
        "urls",
        nargs="*",
        help="One or more Instagram reel URLs or shortcodes (e.g. 10 links)."
    )
    parser.add_argument(
        "-f", "--file",
        type=Path,
        help="Path to a text file containing reel URLs (one per line)."
    )
    parser.add_argument(
        "-e", "--engine",
        choices=["playwright", "selenium"],
        default="playwright",
        help="Automation engine to use: 'playwright' (default) or 'selenium'."
    )
    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=Path("downloads"),
        help="Destination directory for downloaded videos (default: ./downloads)."
    )
    parser.add_argument(
        "--headed",
        action="store_true",
        help="Run browser in visible (headed) mode instead of headless."
    )
    parser.add_argument(
        "--min-delay",
        type=float,
        default=2.5,
        help="Minimum anti-spam delay between reels in seconds (default: 2.5)."
    )
    parser.add_argument(
        "--max-delay",
        type=float,
        default=5.5,
        help="Maximum anti-spam delay between reels in seconds (default: 5.5)."
    )
    return parser.parse_args()

def collect_urls(args) -> List[str]:
    urls = []
    
    # 1. From CLI arguments
    if args.urls:
        urls.extend(args.urls)

    # 2. From file
    if args.file:
        if not args.file.exists():
            print(f"Error: File not found: {args.file}")
            sys.exit(1)
        with open(args.file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    urls.append(line)

    # 3. Interactive prompt if no URLs were provided
    if not urls:
        print("\n--- Instagram Reel Batch Downloader ---")
        print("Enter your reel URLs (one per line). Paste your links and press Enter on an empty line to start:")
        while True:
            try:
                line = input().strip()
                if not line:
                    break
                urls.append(line)
            except (EOFError, KeyboardInterrupt):
                break

    return urls

def main():
    args = parse_args()
    urls = collect_urls(args)

    if not urls:
        print("No URLs provided. Exiting.")
        sys.exit(0)

    config = DownloaderConfig(
        output_dir=args.output,
        engine=args.engine,
        headless=not args.headed,
        min_delay_between_reels=args.min_delay,
        max_delay_between_reels=args.max_delay
    )

    manager = ReelDownloadManager(config)
    results = manager.download_batch(urls)

    # Return exit code 0 if at least one succeeded, 1 if all failed
    if any(r.status == "success" for r in results):
        sys.exit(0)
    else:
        sys.exit(1)

if __name__ == "__main__":
    main()
