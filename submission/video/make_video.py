#!/usr/bin/env python3
"""Cut one OBS recording (iPhone + webcam layout, see README.md) into the demo videos.

Outputs in --out (default ~/Movies/bhl-demo/out):
  demo-mail.mp4   intro card + recording (cleaned voice, step captions) + outro card, < 24 MB
  demo-scena.mp4  phone screen only, big captions, no audio (narrated live in the final)
  poster.png      still for the deck slide
  phone-detect.png  debug frame with the detected phone rectangle

Needs: ffmpeg/ffprobe on PATH, Pillow.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 30
BG = (245, 245, 239)  # deck --page
INK = (0, 0, 0)
MUTED = (68, 68, 68)
LINE = (214, 214, 207)
FONT = "/System/Library/Fonts/SFNS.ttf"
CAPTION_BOX = (720, 720, 1880, 1040)  # empty strip under the webcam in the OBS layout
MAIL_MAX_MB = 24.0
REPO = "github.com/gluchy1/bhl-hackathon-2026"
PAGES = "gluchy1.github.io/bhl-hackathon-2026"


def font(size: int, weight: str = "Regular") -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_name(weight)
    except (OSError, ValueError):
        pass
    return f


def wrap(draw: ImageDraw.ImageDraw, text: str, f: ImageFont.FreeTypeFont, width: int) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if draw.textlength(trial, font=f) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def run(cmd: list[str]) -> str:
    print("$", " ".join(cmd[:6]), "…" if len(cmd) > 6 else "", file=sys.stderr)
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        sys.exit(f"command failed:\n{res.stderr[-3000:]}")
    return res.stdout


def probe(path: Path) -> dict:
    return json.loads(
        run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)])
    )


# ---------- cards and caption overlays (Pillow) ----------


def card(path: Path, title: str, lines: list[tuple[str, int, str, tuple]]) -> None:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    top = 340
    d.text((200, top), title, font=font(92, "Bold"), fill=INK)
    y = top + 140
    for text, size, weight, color in lines:
        d.text((200, y), text, font=font(size, weight), fill=color)
        y += int(size * 1.6)
    d.rectangle((140, top + 12, 152, y - 10), fill=INK)
    img.save(path)


def mail_caption(path: Path, idx: int, total: int, text: str) -> None:
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = CAPTION_BOX
    d.rectangle((x0, y0, x1, y1), fill=BG + (255,))
    d.rectangle((x0, y0 + 24, x0 + 8, y1 - 24), fill=INK)
    d.text((x0 + 40, y0 + 28), f"KROK {idx}/{total}", font=font(28, "Semibold"), fill=MUTED)
    f = font(50, "Bold")
    y = y0 + 80
    for line in wrap(d, text, f, x1 - x0 - 80)[:3]:
        d.text((x0 + 40, y), line, font=f, fill=INK)
        y += 66
    img.save(path)


def stage_bg(path: Path, ph_x: int, ph_y: int, ph_w: int, ph_h: int) -> None:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    pad = 14
    d.rounded_rectangle(
        (ph_x - pad, ph_y - pad, ph_x + ph_w + pad, ph_y + ph_h + pad), radius=48, fill=INK
    )
    d.text((900, 90), "Offline Flood Engine SDK", font=font(40, "Bold"), fill=INK)
    d.text((900, 146), "iPhone · tryb samolotowy · 0 B sieci", font=font(30), fill=MUTED)
    d.line((900, 210, 1800, 210), fill=LINE, width=2)
    img.save(path)


def stage_caption(path: Path, idx: int, total: int, text: str) -> None:
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((900, 430), f"KROK {idx}/{total}", font=font(32, "Semibold"), fill=MUTED + (255,))
    f = font(64, "Bold")
    y = 490
    for line in wrap(d, text, f, 900)[:4]:
        d.text((900, y), line, font=f, fill=INK + (255,))
        y += 84
    img.save(path)


# ---------- phone rectangle ----------


def detect_phone(rec: Path, at: float, tmp: Path, out_dir: Path) -> tuple[int, int, int, int]:
    frame = tmp / "frame.png"
    run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-ss",
            f"{at:.2f}",
            "-i",
            str(rec),
            "-frames:v",
            "1",
            "-vf",
            f"scale={W}:{H}",
            str(frame),
        ]
    )
    img = Image.open(frame).convert("RGB")
    px = img.load()
    xs, ys = range(60, 700), range(H)

    def differs(x: int, y: int) -> bool:
        r, g, b = px[x, y]
        return max(abs(r - BG[0]), abs(g - BG[1]), abs(b - BG[2])) > 10

    cols = [x for x in xs if sum(differs(x, y) for y in range(0, H, 4)) > 40]
    rows = [y for y in ys if sum(differs(x, y) for x in range(60, 700, 4)) > 20]
    if not cols or not rows:
        sys.exit("phone not detected; pass --phone-rect x,y,w,h")
    x, y = cols[0], rows[0]
    w, h = cols[-1] - x + 1, rows[-1] - y + 1
    w, h = w - w % 2, h - h % 2
    dbg = img.copy()
    ImageDraw.Draw(dbg).rectangle((x, y, x + w, y + h), outline=(255, 0, 0), width=4)
    dbg.save(out_dir / "phone-detect.png")
    return x, y, w, h


# ---------- main ----------


def read_captions(path: Path | None) -> list[tuple[float, float, str]]:
    if not path:
        return []
    caps = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        a, b, text = line.split("\t", 2)
        caps.append((float(a), float(b), text.strip()))
    return caps


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("recording", type=Path)
    ap.add_argument("--start", type=float, default=0.0, help="trim start (s) in the recording")
    ap.add_argument("--end", type=float, help="trim end (s) in the recording")
    ap.add_argument("--captions", type=Path, help="TSV start/end/text, relative to --start")
    ap.add_argument("--phone-rect", help="x,y,w,h of the phone screen in the 1920x1080 frame")
    ap.add_argument("--stage-speed", type=float, default=1.0, help="speed-up for demo-scena.mp4")
    ap.add_argument("--poster-at", type=float, help="poster time (s, relative to --start)")
    ap.add_argument("--out", type=Path, default=Path.home() / "Movies/bhl-demo/out")
    ap.add_argument("--only", choices=["mail", "scena"], help="render just one video")
    args = ap.parse_args()

    rec = args.recording.expanduser()
    info = probe(rec)
    total = float(info["format"]["duration"])
    end = args.end if args.end else total
    dur = end - args.start
    has_audio = any(s["codec_type"] == "audio" for s in info["streams"])
    caps = read_captions(args.captions)
    args.out.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="bhl-video-"))

    if args.phone_rect:
        px, py, pw, ph = (int(v) for v in args.phone_rect.split(","))
    else:
        px, py, pw, ph = detect_phone(rec, args.start + dur / 2, tmp, args.out)
    print(
        f"phone rect: {px},{py},{pw},{ph}  clip: {args.start:.2f}-{end:.2f} ({dur:.1f}s)",
        file=sys.stderr,
    )

    enc = ["-c:v", "libx264", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]

    # ----- demo-mail.mp4 -----
    if args.only in (None, "mail"):
        intro, outro, intro_d, outro_d = tmp / "intro.png", tmp / "outro.png", 3.0, 4.0
        card(
            intro,
            "Offline Flood Engine SDK",
            [
                ("Demo na iPhonie w trybie samolotowym", 44, "Semibold", INK),
                ("Nysa, powódź 15.09.2024 (Copernicus EMSR756)", 36, "Regular", MUTED),
                ("Startup Tesla · BEST Hacking League 2026", 30, "Regular", MUTED),
            ],
        )
        card(
            outro,
            "Offline Flood Engine SDK",
            [
                ("Prognoza zalania + trasa A* na urządzeniu, bez sieci", 40, "Semibold", INK),
                (f"Kod: {REPO}", 34, "Regular", MUTED),
                (f"Wypróbuj offline: {PAGES}", 34, "Regular", MUTED),
                ("Startup Tesla", 30, "Regular", MUTED),
            ],
        )
        inputs = [
            "-ss",
            f"{args.start}",
            "-t",
            f"{dur}",
            "-i",
            str(rec),
            "-loop",
            "1",
            "-framerate",
            str(FPS),
            "-t",
            f"{intro_d}",
            "-i",
            str(intro),
            "-loop",
            "1",
            "-framerate",
            str(FPS),
            "-t",
            f"{outro_d}",
            "-i",
            str(outro),
            "-f",
            "lavfi",
            "-t",
            f"{intro_d}",
            "-i",
            "anullsrc=r=48000:cl=stereo",
            "-f",
            "lavfi",
            "-t",
            f"{outro_d}",
            "-i",
            "anullsrc=r=48000:cl=stereo",
        ]
        if not has_audio:
            inputs += ["-f", "lavfi", "-t", f"{dur}", "-i", "anullsrc=r=48000:cl=stereo"]
        n_inputs = 6 if not has_audio else 5
        graph = [f"[0:v]setpts=PTS-STARTPTS,scale={W}:{H},fps={FPS},format=yuv420p,setsar=1[v0]"]
        last = "v0"
        for i, (a, b, text) in enumerate(caps):
            p = tmp / f"mcap{i}.png"
            mail_caption(p, i + 1, len(caps), text)
            inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur}", "-i", str(p)]
            idx = n_inputs + i
            graph.append(f"[{last}][{idx}:v]overlay=0:0:enable='between(t,{a},{b})'[v{i + 1}]")
            last = f"v{i + 1}"
        graph.append(f"[{last}]fade=in:st=0:d=0.4,fade=out:st={dur - 0.5:.2f}:d=0.5[main]")
        graph.append(
            f"[1:v]fps={FPS},format=yuv420p,setsar=1,fade=out:st={intro_d - 0.4}:d=0.4[iv]"
        )
        graph.append(f"[2:v]fps={FPS},format=yuv420p,setsar=1,fade=in:st=0:d=0.4[ov]")
        voice = "[0:a]" if has_audio else "[5:a]"
        graph.append(
            f"{voice}asetpts=PTS-STARTPTS,aformat=channel_layouts=stereo,aresample=48000,"
            "highpass=f=90,lowpass=f=12000,afftdn=nr=12:nf=-35,"
            "acompressor=threshold=-20dB:ratio=3:attack=5:release=120:makeup=2,"
            "loudnorm=I=-16:TP=-1.5:LRA=9,aresample=48000,"
            f"afade=in:st=0:d=0.3,afade=out:st={dur - 0.5:.2f}:d=0.5[ma]"
        )
        graph.append("[iv][3:a][main][ma][ov][4:a]concat=n=3:v=1:a=1[vout][aout]")
        out = args.out / "demo-mail.mp4"
        full = dur + intro_d + outro_d
        venc = enc + ["-crf", "22"]
        cmd = [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            *inputs,
            "-filter_complex",
            ";".join(graph),
            "-map",
            "[vout]",
            "-map",
            "[aout]",
            "-c:a",
            "aac",
            "-b:a",
            "160k",
        ]
        run(cmd + venc + [str(out)])
        mb = out.stat().st_size / 1e6
        if mb > MAIL_MAX_MB:
            kbps = int(MAIL_MAX_MB * 8000 * 0.95 / full) - 160
            print(f"{mb:.1f} MB > {MAIL_MAX_MB} MB, re-encoding at {kbps} kb/s", file=sys.stderr)
            run(
                cmd
                + enc
                + [
                    "-b:v",
                    f"{kbps}k",
                    "-maxrate",
                    f"{int(kbps * 1.5)}k",
                    "-bufsize",
                    f"{kbps * 2}k",
                    str(out),
                ]
            )
        print(f"wrote {out} ({out.stat().st_size / 1e6:.1f} MB, {full:.1f}s)")

    # ----- demo-scena.mp4 -----
    if args.only in (None, "scena"):
        sh = 960
        sw = round(pw * sh / ph / 2) * 2
        sx, sy = 420 - sw // 2, (H - sh) // 2
        bg = tmp / "stage-bg.png"
        stage_bg(bg, sx, sy, sw, sh)
        sp = args.stage_speed
        sdur = dur / sp
        inputs = [
            "-ss",
            f"{args.start}",
            "-t",
            f"{dur}",
            "-i",
            str(rec),
            "-loop",
            "1",
            "-framerate",
            str(FPS),
            "-t",
            f"{sdur}",
            "-i",
            str(bg),
        ]
        graph = [
            (
                f"[0:v]setpts=(PTS-STARTPTS)/{sp},scale={W}:{H},crop={pw}:{ph}:{px}:{py},"
                f"scale={sw}:{sh},fps={FPS}[ph]"
            ),
            f"[1:v]fps={FPS},format=yuv420p[bg]",
            f"[bg][ph]overlay={sx}:{sy}:shortest=1,format=yuv420p,setsar=1[s0]",
        ]
        last = "s0"
        for i, (a, b, text) in enumerate(caps):
            p = tmp / f"scap{i}.png"
            stage_caption(p, i + 1, len(caps), text)
            inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{sdur}", "-i", str(p)]
            graph.append(
                f"[{last}][{2 + i}:v]overlay=0:0:enable='between(t,{a / sp},{b / sp})'[s{i + 1}]"
            )
            last = f"s{i + 1}"
        graph.append(f"[{last}]fade=in:st=0:d=0.3,fade=out:st={sdur - 0.4:.2f}:d=0.4[vout]")
        out = args.out / "demo-scena.mp4"
        run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                *inputs,
                "-filter_complex",
                ";".join(graph),
                "-map",
                "[vout]",
                "-an",
                *enc,
                "-crf",
                "20",
                str(out),
            ]
        )
        print(f"wrote {out} ({out.stat().st_size / 1e6:.1f} MB, {sdur:.1f}s)")

        at = (args.poster_at if args.poster_at is not None else dur * 0.35) / sp
        run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-ss",
                f"{at:.2f}",
                "-i",
                str(out),
                "-frames:v",
                "1",
                str(args.out / "poster.png"),
            ]
        )
        print(f"wrote {args.out / 'poster.png'}")


if __name__ == "__main__":
    main()
