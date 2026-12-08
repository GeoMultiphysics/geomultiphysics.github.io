"""Build one web animation for the Simulations page from one or more source videos.

The source videos (for example the clips of a talk) are put side by side as panels, each with
an optional label above it, and written as one small H.264 MP4 plus a poster JPG.
Nothing is uploaded; the files are written to assets/sim/.

Needs Python 3 with:  pip install opencv-python av pillow numpy

Examples
    one clip as it is, 1280 px wide:
        python tools/make_video.py pfas-fills --width 1280 --no-crop --row clips/fills.mp4

    three clips in one row, with labels:
        python tools/make_video.py pfas-fracture --width 1440 --poster 0.8 \
            --row "clips/pfas.mp4::Dissolved PFAS" "clips/fluid.mp4::Injected fluid" \
                  "clips/solid.mp4::Solid fraction"

    two rows of two clips (labels on the first row only):
        python tools/make_video.py pfas-pore --width 1200 \
            --row "a_water.mp4::A: permeable clusters" "b_water.mp4::B: sealed grains" \
            --row a_pfas.mp4 b_pfas.mp4

Clips of one animation should have the same size, frame rate and number of frames.
Videos inside a .pptx are in its ppt/media/ folder (a .pptx is a zip archive).
"""
import argparse
import os
from fractions import Fraction

import av
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "..", "assets", "sim")
FONTS = ["C:/Windows/Fonts/arialbd.ttf", "/Library/Fonts/Arial Bold.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]


def load_font(size):
    for path in FONTS:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def sample_frames(path, fracs=(0.0, 0.25, 0.5, 0.75, 0.97)):
    cap = cv2.VideoCapture(path)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frames = []
    for f in fracs:
        cap.set(cv2.CAP_PROP_POS_FRAMES, min(n - 1, int(n * f)))
        ok, frame = cap.read()
        if ok:
            frames.append(frame)
    cap.release()
    return frames


def union_bbox(paths, margin=14, tol=14):
    """Box round everything that differs from the background colour, over all clips."""
    x0 = y0 = 10 ** 9
    x1 = y1 = 0
    shape = None
    for path in paths:
        for frame in sample_frames(path):
            shape = frame.shape
            bg = frame[2, 2].astype(np.int16)
            ys, xs = np.where(np.abs(frame.astype(np.int16) - bg).max(axis=2) > tol)
            if len(xs):
                x0, x1 = min(x0, xs.min()), max(x1, xs.max())
                y0, y1 = min(y0, ys.min()), max(y1, ys.max())
    h, w = shape[:2]
    return max(0, x0 - margin), max(0, y0 - margin), min(w, x1 + margin + 1), min(h, y1 + margin + 1)


def label_band(text, width, bg_bgr):
    height = int(round(width * 0.080))
    img = Image.new("RGB", (width, height), tuple(int(c) for c in bg_bgr[::-1]))
    if text:
        font = load_font(int(round(width * 0.047)))
        draw = ImageDraw.Draw(img)
        draw.text(((width - draw.textlength(text, font=font)) / 2, height * 0.22), text,
                  fill=(22, 30, 32), font=font)
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name", help="output name without extension, e.g. pfas-tank")
    ap.add_argument("--row", nargs="+", action="append", required=True, metavar="FILE[::LABEL]",
                    help="clips of one row; repeat --row for more rows")
    ap.add_argument("--width", type=int, default=1440, help="width of the result in px (default 1440)")
    ap.add_argument("--crf", type=int, default=26, help="x264 quality, lower is better (default 26)")
    ap.add_argument("--poster", type=float, default=0.5, help="poster frame as a fraction of the length")
    ap.add_argument("--no-crop", action="store_true", help="keep the empty margins of the clips")
    ap.add_argument("--out", default=OUT_DIR, help="output folder (default assets/sim)")
    args = ap.parse_args()

    rows = [[(item.split("::", 1) + [None])[:2] for item in row] for row in args.row]
    paths = [path for row in rows for path, _ in row]
    caps = [cv2.VideoCapture(path) for path in paths]
    fps = caps[0].get(cv2.CAP_PROP_FPS)
    n = max(int(c.get(cv2.CAP_PROP_FRAME_COUNT)) for c in caps)
    box = None if args.no_crop else union_bbox(paths)
    bg = sample_frames(paths[0], (0.0,))[0][2, 2]
    last = [None] * len(caps)
    many = len(paths) > 1

    def compose():
        tiles = []
        for i, cap in enumerate(caps):
            ok, frame = cap.read()
            if ok:
                last[i] = frame
            frame = last[i]
            tiles.append(frame[box[1]:box[3], box[0]:box[2]] if box else frame)
        out_rows, k = [], 0
        for row in rows:
            labelled = any(label for _, label in row)
            cells = []
            for _, label in row:
                tile = tiles[k]
                k += 1
                if labelled:
                    tile = np.vstack([label_band(label, tile.shape[1], bg), tile])
                cells.append(tile)
                cells.append(np.full((tile.shape[0], 10, 3), bg, np.uint8))
            out_rows.append(np.hstack(cells[:-1]))
        img = np.vstack(out_rows)
        if many:
            img = cv2.copyMakeBorder(img, 8, 8, 8, 8, cv2.BORDER_CONSTANT, value=[int(v) for v in bg])
        return img

    os.makedirs(args.out, exist_ok=True)
    mp4 = os.path.join(args.out, args.name + ".mp4")
    container = av.open(mp4, "w", options={"movflags": "+faststart"})
    stream = container.add_stream("libx264", rate=Fraction(fps).limit_denominator(1000))
    stream.pix_fmt = "yuv420p"
    stream.options = {"crf": str(args.crf), "preset": "veryslow", "tune": "animation",
                      "x264-params": "colorprim=bt709:transfer=bt709:colormatrix=bt709"}
    poster_at = min(n - 1, int(n * args.poster))
    size = None
    for i in range(n):
        img = compose()
        if size is None:
            w = min(args.width, img.shape[1])
            w -= w % 2
            h = int(round(img.shape[0] * w / img.shape[1]))
            h -= h % 2
            size = (w, h)
            stream.width, stream.height = w, h
        rgb = cv2.cvtColor(cv2.resize(img, size, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
        if i == poster_at:
            Image.fromarray(rgb).save(os.path.join(args.out, args.name + ".jpg"),
                                      quality=84, optimize=True, subsampling=0)
        frame = av.VideoFrame.from_ndarray(rgb, format="rgb24")
        try:
            frame = frame.reformat(format="yuv420p", dst_colorspace="itu709")
        except Exception:
            frame = frame.reformat(format="yuv420p")
        for packet in stream.encode(frame):
            container.mux(packet)
    for packet in stream.encode():
        container.mux(packet)
    container.close()
    for cap in caps:
        cap.release()
    print("%s.mp4  %d x %d  %.1f s  %.2f MB" % (args.name, size[0], size[1], n / fps,
                                                os.path.getsize(mp4) / 1e6))
    print('In the page:  <video ... poster="assets/sim/%s.jpg" width="%d" height="%d">'
          % (args.name, size[0], size[1]))


if __name__ == "__main__":
    main()
