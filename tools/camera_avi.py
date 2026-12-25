#!/usr/bin/env python3
"""Rearrange an AVI made by ffmpeg so the Kodak Charmera can list it.

The camera looks for the first video frame at byte 4096 of the file, where its own recordings start.
This moves the header and padding to match; the video and sound data are copied unchanged.
Works on MJPG videos up to about 1 GB. See docs/VIDEOS.md.
Usage: python3 tools/camera_avi.py input.avi output.avi
"""
import os
import struct
import sys

START = 4096    # where the first video/sound chunk must be


def chunk(tag, data):
    return tag + struct.pack("<I", len(data)) + data + b"\0" * (len(data) & 1)


def chunks(f, pos, end):
    while pos + 8 <= end:
        f.seek(pos)
        tag, size = struct.unpack("<4sI", f.read(8))
        yield tag, pos + 8, size
        pos += 8 + size + (size & 1)


def main(src, dst):
    with open(src, "rb") as f:
        def data(p, n):
            f.seek(p)
            return f.read(n)
        total = os.path.getsize(src)
        if data(0, 4) != b"RIFF" or data(8, 4) != b"AVI ":
            sys.exit("not an AVI file")
        if 8 + struct.unpack("<I", data(4, 4))[0] + 1 < total:
            sys.exit("AVI has more than one part (over 1 GB?): make a shorter video")
        head, movi, index, video = b"hdrl", None, None, None
        for tag, p, n in chunks(f, 12, total):
            kind = data(p, 4) if tag == b"LIST" else tag
            if kind == b"hdrl":
                for t, q, m in chunks(f, p + 4, p + n):
                    if t == b"avih":
                        head += chunk(t, data(q, m))
                    elif t == b"LIST" and data(q, 4) == b"strl":
                        parts = {a: data(b, c) for a, b, c in chunks(f, q + 4, q + m)}
                        if parts[b"strh"][:4] == b"vids":
                            video = parts[b"strh"][4:8]
                        head += chunk(b"LIST", b"strl" + b"".join(chunk(a, parts[a]) for a in (b"strh", b"strf")))
            elif kind == b"movi":
                movi = (p + 4, n - 4)
            elif kind == b"idx1":
                index = data(p, n)      # offsets count from "movi", so they stay valid
        if video != b"MJPG" or movi is None or index is None:
            sys.exit(f"need an MJPG video with an index, found {video}")
        pad = START - (12 + 8 + len(head) + 8 + 12)    # RIFF, hdrl list, JUNK header, movi list
        head = chunk(b"LIST", head + chunk(b"JUNK", bytes(pad)))
        body = 4 + len(head) + 12 + movi[1] + 8 + len(index)
        with open(dst, "xb") as out:
            out.write(b"RIFF" + struct.pack("<I", body) + b"AVI " + head)
            out.write(b"LIST" + struct.pack("<I", movi[1] + 4) + b"movi")
            assert out.tell() == START
            f.seek(movi[0])
            left = movi[1]
            while left:
                block = f.read(min(left, 1 << 20))
                if not block:
                    sys.exit("input file is cut short")
                out.write(block)
                left -= len(block)
            out.write(chunk(b"idx1", index))
    print(f"wrote {dst}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
