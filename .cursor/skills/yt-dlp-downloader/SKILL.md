---
name: yt-dlp-downloader
description: Download videos from YouTube, Bilibili, or other supported sites using a video link. Use when the user asks to download videos, save a video from a URL, or batch-download multiple links. Defaults to 1080p MP4 into the downloads folder.
allowed-tools: Bash
---

# yt-dlp Downloader

Use this Skill to download videos via `yt-dlp` from supported sites.

## Quick start

Default download (1080p MP4, saved to `downloads/`):

```bash
yt-dlp -f "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best" -o "downloads/%(title)s.%(ext)s" <URL>
```

Batch download (multiple URLs in one command):

```bash
yt-dlp -f "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best" -o "downloads/%(title)s.%(ext)s" <URL1> <URL2> <URL3>
```

Batch download from file:

```bash
yt-dlp -a links.txt -f "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best" -o "downloads/%(title)s.%(ext)s"
```

## Instructions

1. Confirm the URLs to download and whether it is a single URL or multiple URLs.
2. Ensure the output folder exists:
   ```bash
   mkdir -p downloads
   ```
3. Run `yt-dlp` with the default format selector:
   ```bash
   yt-dlp -f "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best" -o "downloads/%(title)s.%(ext)s" <URL...>
   ```
4. If the user provides a list file, use `-a links.txt` instead of inline URLs.

## Requirements

`yt-dlp` and `ffmpeg` must be installed and available in PATH.

Examples:

```bash
brew install yt-dlp ffmpeg
```

```bash
pipx install yt-dlp
brew install ffmpeg
```

## Notes

- Default behavior is video download only (with audio), 1080p MP4 preferred.
- If 1080p MP4 is not available, fall back to the best available MP4 or overall best format.
- Obey the source website's terms of service and local laws.
