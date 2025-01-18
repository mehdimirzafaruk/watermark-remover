# MP4 Watermark Remover

Removes a static watermark from a video by inpainting the area it covers, frame
by frame. Written for CapCut's corner logo, but the box can be placed anywhere.

The UI is in Turkish.

## How it finds the watermark

Three modes:

**Automatic.** Samples eight frames spread across the video and computes the
per-pixel standard deviation. A watermark is burned into the same place on every
frame, so it barely moves while the footage behind it does. Intersecting the
low-variance pixels with a Canny edge map leaves the overlay, and the largest
edge-touching contour becomes the box. It works well on handheld/panning footage
and poorly on static shots, where everything looks constant.

**CapCut preset.** Skips detection and puts a box in the top-left corner at 18%
of the frame width. That is where CapCut stamps its logo on exports.

**Manual.** Type X, Y, width and height yourself. Most reliable option if you can
read the coordinates off the video.

Once the box is known, `cv2.inpaint` (Telea) reconstructs the region from the
surrounding pixels. Radius 6 was the sweet spot in testing: below 3 the logo
outline stays visible, above 10 the patch smears.

## Audio

OpenCV writes video only, so the intermediate file is silent. If `ffmpeg` is on
PATH the original audio track is muxed back in and the video is re-encoded with
libx264 (CRF 18). Without ffmpeg you still get the cleaned video, just without
sound, and the status bar says so.

## Setup

```bat
setup.bat
```

Or manually:

```bat
pip install -r requirements.txt
python main.py
```

Install ffmpeg separately if you want audio: `winget install Gyan.FFmpeg`.

## Usage

1. Start with `run.vbs` (no console) or `run.bat` (console, shows tracebacks).
2. Pick the video and an output folder.
3. Choose a detection mode and hit Islemi Baslat.

Output lands next to your chosen folder as `<name>_filigransiz.mp4`.

## Known limits

- Detection is a heuristic. On static shots it usually guesses wrong, use manual mode.
- Inpainting reconstructs, it does not recover. Over busy backgrounds the patch is visible.
- Animated or moving watermarks are not handled.
- Long 1080p videos take a while. Roughly real-time on a mid-range CPU.

## Requirements

Windows 10/11, Python 3.9+, optionally ffmpeg.

## Fair use

Only strip watermarks from footage you own or are licensed to edit.

## License

MIT, see [LICENSE](LICENSE).
