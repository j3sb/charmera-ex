# Play your own videos on the camera

The camera plays videos from a computer if the format, file layout and name match its own
recordings. This doesn't change the firmware. Tested on a v008 camera with a video of 3 min 18 s
(304 MB). v012 has the same listing code, but this hasn't been tried on a v012 camera.

You need Python 3 and [ffmpeg](https://ffmpeg.org).

## 1. Convert the video
```bash
ffmpeg -i input.mp4 \
  -vf "scale=1440:1080:force_original_aspect_ratio=decrease,pad=1440:1080:(ow-iw)/2:(oh-ih)/2" \
  -r 30 -c:v mjpeg -huffman default -b:v 12M -maxrate 14M -bufsize 4M -pix_fmt yuvj420p \
  -c:a pcm_s16le -ar 16000 -ac 1 temp.avi
```
This gives the camera's own format: 1440x1080 Motion JPEG at 30 fps with 16 kHz mono PCM sound.
Widescreen videos get black bars. Expect about 90 MB per minute, and keep videos under about
10 minutes: the next step takes files up to about 1 GB.

## 2. Fix the file layout
```bash
python3 tools/camera_avi.py temp.avi for_camera.avi
```
The camera looks for the first frame at byte 4096 of the file, and ffmpeg puts it elsewhere.
Without this step the video doesn't show up. Picture and sound are copied unchanged.

## 3. Copy it to the card
Use a card reader, not the camera's USB connection.

1. Look in the card's `DCIM` folder and find the **highest number of any file**, `PICT`, `MOVI` or
   `RECR`.
2. Copy the video there as `MOVI` plus the next number in four digits. If the highest file is
   `PICT0046.jpg`, use `MOVI0047.avi`.
3. Eject the card before removing it. The gallery opens on the highest number, so the video comes
   up first.

## If it doesn't show up
- **Name:** it must be `MOVI` plus four digits and `.avi`, directly in `DCIM`.
- **Number:** photos and videos share one sequence. If `PICT0006.jpg` and `MOVI0006.avi` both
  exist, the camera shows only the video. The photo is hidden, not deleted; rename the video to
  bring it back.
- **Layout:** make sure you copied the file from step 2, not `temp.avi`.
