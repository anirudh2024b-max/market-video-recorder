import os
import subprocess
import time
from datetime import datetime, timezone, timedelta
from playwright.sync_api import sync_playwright

IST = timezone(timedelta(hours=5, minutes=30))
MAX_MINUTES = 45
SLEEP_SECONDS = 20
REFRESH_EVERY = 60
FFMPEG_TIMEOUT = 300

TICKERS = [
    "NSE:SUZLON",
    "NSE:KPITTECH",
    "NSE:IEX",
    "BINANCE:BTCUSDT",
    "NSE:PRISMOYO",
]


def open_pages(playwright):
    browser = playwright.chromium.launch(headless=True)
    pages = []
    for sym in TICKERS:
        page = browser.new_page(viewport={"width": 960, "height": 540})
        encoded_sym = sym.replace(":", "%3A")
        url = f"https://www.tradingview.com/chart/?symbol={encoded_sym}"
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
        except Exception as exc:
            print(f"Warning: {sym} load issue: {exc}")
        pages.append(page)
    return browser, pages


def main():
    os.makedirs("frames", exist_ok=True)
    os.makedirs("videos", exist_ok=True)

    deadline = time.monotonic() + MAX_MINUTES * 60
    frame_idx = 0
    browser = None

    with sync_playwright() as p:
        try:
            browser, pages = open_pages(p)
            time.sleep(min(10, max(0, deadline - time.monotonic())))

            while time.monotonic() < deadline:
                if frame_idx > 0 and frame_idx % REFRESH_EVERY == 0:
                    if browser:
                        browser.close()
                    browser, pages = open_pages(p)
                    time.sleep(min(10, max(0, deadline - time.monotonic())))

                for idx, page in enumerate(pages):
                    frame_path = f"frames/p{idx}_{frame_idx:04d}.png"
                    try:
                        page.screenshot(path=frame_path, timeout=30000)
                    except Exception as exc:
                        print(f"Warning: screenshot failed for p{idx} frame {frame_idx}: {exc}")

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
        "[0:v][1:v][2:v]hstack=inputs=3[top];"
        "[3:v][4:v][5:v]hstack=inputs=3[bot];"
        "[top][bot]vstack=inputs=2[v]",
        "-map",
        "[v]",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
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


if __name__ == "__main__":
    main()
