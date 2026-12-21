import os
import shutil
import subprocess
import time
from datetime import datetime, timezone, timedelta
from playwright.sync_api import sync_playwright

IST = timezone(timedelta(hours=5, minutes=30))
MAX_MINUTES = 6
SLEEP_SECONDS = 20
REFRESH_EVERY = 60
FFMPEG_TIMEOUT = 120

TICKERS = [
    "NSE:SUZLON",
    "NSE:KPITTECH",
    "NSE:IEX",
    "BINANCE:BTCUSDT",
    "NSE:PRISMOYO",
]

BLANK_PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc```\x00\x00"
    b"\x00\x04\x00\x01\xf6\x178U\x00\x00\x00\x00IEND\xaeB`\x82"
)


def open_pages(playwright):
    browser = playwright.chromium.launch(headless=True)
    pages = []
    for sym in TICKERS:
        page = browser.new_page(viewport={"width": 960, "height": 540})
        encoded_sym = sym.replace(":", "%3A")
        url = f"[https://www.tradingview.com/chart/?symbol=](https://www.tradingview.com/chart/?symbol=){encoded_sym}"
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
        except Exception as exc:
            print(f"Warning: {sym} load issue: {exc}")
        pages.append(page)
    return browser, pages


def write_fallback_frame(path):
    with open(path, "wb") as f:
        f.write(BLANK_PNG_BYTES)


def main():
    shutil.rmtree("frames", ignore_errors=True)
    os.makedirs("frames", exist_ok=True)
    os.makedirs("videos", exist_ok=True)

    deadline = time.monotonic() + MAX_MINUTES * 60
    frame_idx = 0
    browser = None

    with sync_playwright() as p:
        try:
            browser, pages = open_pages(p)
            time.sleep(min(8, max(0, deadline - time.monotonic())))

            while time.monotonic() < deadline:
                if frame_idx > 0 and frame_idx % REFRESH_EVERY == 0:
                    if browser:
                        browser.close()
                    browser, pages = open_pages(p)
                    time.sleep(min(8, max(0, deadline - time.monotonic())))

                for idx, page in enumerate(pages):
                    frame_path = f"frames/p{idx}_{frame_idx:04d}.png"
                    try:
                        page.screenshot(path=frame_path, timeout=30000)
                    except Exception as exc:
                        print(f"Warning: screenshot failed for p{idx} frame {frame_idx}: {exc}")
                        write_fallback_frame(frame_path)

                frame_idx += 1
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                time.sleep(min(SLEEP_SECONDS, remaining))
        finally:
            if browser:
                try:
                    browser.close()
                except Exception as exc:
                    print(f"Warning: browser close issue: {exc}")

    if frame_idx == 0:
        print("Warning: no frames captured; skipping ffmpeg.")
        return

    stamp = datetime.now(IST).strftime("%Y%m%d_%H%M%S")
    out_video = f"videos/market_{stamp}.mp4"

    cmd = [
        "ffmpeg",
        "-y",
        "-framerate",
        "15",
        "-i",
        "frames/p0_%04d.png",
        "-i",
        "frames/p1_%04d.png",
        "-i",
        "frames/p2_%04d.png",
        "-i",
        "frames/p3_%04d.png",
        "-i",
        "frames/p4_%04d.png",
        "-f",
        "lavfi",
        "-i",
        "color=c=black:s=960x540",
        "-filter_complex",
       "[0:v]scale=960:540,setsar=1[v0];"
        "[1:v]scale=960:540,setsar=1[v1];"
        "[2:v]scale=960:540,setsar=1[v2];"
        "[3:v]scale=960:540,setsar=1[v3];"
        "[4:v]scale=960:540,setsar=1[v4];"
        "[5:v]scale=960:540,setsar=1[v5];"
        "[v0][v1][v2]hstack=inputs=3[top];"
        "[v3][v4][v5]hstack=inputs=3[bot];"
        "[top][bot]vstack=inputs=2,format=yuv420p[v]",
        "-map",
        "[v]",
        "-c:v",
        "libx264",
        "-movflags",
        "+faststart",
        out_video,
    ]

    try:
        res = subprocess.run(
            cmd,
            check=False,
            capture_output=True,
            text=True,
            timeout=FFMPEG_TIMEOUT,
        )
        if res.returncode != 0:
            print(f"Warning: ffmpeg exited with {res.returncode}")
            print(res.stderr[-2000:])
        elif not os.path.exists(out_video) or os.path.getsize(out_video) == 0:
            print("Warning: ffmpeg produced an empty output file.")
        else:
            print(f"Saved {out_video} ({os.path.getsize(out_video)} bytes)")
    except subprocess.TimeoutExpired:
        print(f"Warning: ffmpeg timed out after {FFMPEG_TIMEOUT}s.")
    finally:
        shutil.rmtree("frames", ignore_errors=True)


if __name__ == "__main__":
    main()
