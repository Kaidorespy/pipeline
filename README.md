# Pipeline

![Status](https://img.shields.io/badge/status-90%25-brightgreen)
![Platform](https://img.shields.io/badge/platform-Windows-blue)
![License](https://img.shields.io/badge/license-MIT-green)

Clipboard-to-file pipeline for sharing content with Claude. Super niche. Ugly UI. I use it constantly.

## The Problem This Solves

You copy text or a screenshot. You want to share it with Claude Code. But Claude Code reads files, not clipboard. So you need to:
1. Save clipboard to a file
2. Copy the file path
3. Paste the path to Claude

This tool does all that with one button.

## What It Does

### clipboard_stash.py

**Quick Share (⚡)**: Copy anything → hit button → file path is now in clipboard → paste to Claude.
- Text → saves as `.txt`
- Screenshots → compresses to JPEG (max 1200px, 70% quality), saves as `.jpg`

**Stash Mode**: Collect multiple clipboard items, then share all at once.
- Copy thing 1, add to stash
- Copy thing 2, add to stash
- "Share with Claude" → saves all to files, copies paths

**Clean (🧹)**: Fixes mangled clipboard text:
- PDF copy-paste line breaks → proper paragraphs
- Multiple spaces → single spaces
- Preserves intentional paragraph breaks

**Minimal Mode**: Compact UI that stays out of the way.

### outlier_tracker.py

Separate tiny tool. Counts tasks, tracks money at $2.52/task. Click +, see earnings. That's it.

## Installation

```bash
pip install pyperclip pillow
python clipboard_stash.py
```

Or use `run.bat`.

## Usage

1. Run the app (stays on top by default)
2. Copy something
3. Click ⚡ Quick Share
4. Paste the path to Claude

Files go to `shared/` folder.

## The UI

It's bad. I know. Two listboxes, some buttons, works fine. There's a minimal mode that shrinks it down. Toggle with ◀/▶.

## Requirements

- Windows
- Python 3.8+
- `pyperclip`
- `pillow`

## License

MIT
