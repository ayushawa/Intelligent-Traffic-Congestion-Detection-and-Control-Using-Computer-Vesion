# Traffic Videos Folder

Place your pre-recorded traffic videos (`.mp4`, `.avi`, etc.) in this directory.

## Default Video Path

By default, `config.py` expects:

```text
videos/indian_traffic.mp4
```

## How to Run with a Video

1. Copy your traffic video into this folder (for example, `videos/indian_traffic.mp4`).
2. Ensure `config.py` has:
   ```python
   INPUT_MODE   = "video"
   VIDEO_SOURCE = "videos/indian_traffic.mp4"
   ```
3. Run:
   ```bash
   python main.py
   ```
   Or override the video path directly from the command line:
   ```bash
   python main.py --source videos/my_traffic_clip.mp4
   ```
