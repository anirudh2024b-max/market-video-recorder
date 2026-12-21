import os
import subprocess
import time
from datetime import datetime, timedelta, timezone
from playwright.sync_api import sync_playwright

ist = timezone(timedelta(hours=5, minutes=30))
os.makedirs("frames", exist_ok=True)
os.makedirs("videos", exist_ok=True)

tickers = [
    "NSE:SUZLON",
    "NSE:KPITTECH",
    "NSE:IEX",
    "BINANCE:BTCUSDT",
    "NSE:PRISMOYO",  # Verified OYO / Prismo symbol
]

# ~45-55 min per chunk; chain multiple runs across 9:15 AM - 3:30 PM IST
MAX_MINUTES = 50
SLEEP_SECONDS = 20
REFRESH_EVERY = 60

deadline = time.monotonic() + MAX_MINUTES * 60
frame_idx = 0

with sync_playwright() as p:
    def open_pages():
        browser = p.chromium.launch()
        pages = []
        for sym in tickers:
            page = browser.new_page(viewport={"width": 960, "height": 540})
            encoded_sym = sym.replace(":", "%3A")
            target_url = f"https://www.tradingview.com/chart/?symbol={encoded_sym}"
            try:
                page.goto(target_url, wait_until="domcontentloaded", timeout=60000)
            except Exception as exc:
                print(f"Warning: {sym} load issue: {exc}")
            pages.append(page)
        return browser, pages

    browser, pages = open_pages()
    time.sleep(min(SLEEP_SECONDS, max(0, deadline - time.monotonic())))

    while time.monotonic() < deadline:
        if frame_idx > 0 and frame_idx % REFRESH_EVERY == 0:
            browser.close()
            browser, pages = open_pages()

        for idx, page in enumerate(pages):
            frame_path = f"frames/p{idx}_{frame_idx:04d}.png"
            try:
                page.screenshot(path=frame_path)
            except Exception as exc:
                print(f"Warning: screenshot failed for p{idx} frame {frame_idx}: {exc}")

        frame_idx += 1
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        time.sleep(min(SLEEP_SECONDS, remaining))

    browser.close()

stamp = datetime.now(ist).strftime("%Y%m%d_%H%M%S")
out_video = f"videos/market_{stamp}.mp4"

# 3x2 composite grid (2880x1080) matching 5 tickers + 1 black filler pane
cmd = [
    "ffmpeg", "-y", "-framerate", "15",
    "-i", "frames/p0_%04d.png",
    "-i", "frames/p1_%04d.png",
    "-i", "frames/p2_%04d.png",
    "-i", "frames/p3_%04d.png",
    "-i", "frames/p4_%04d.png",
    "-f", "lavfi", "-i", "color=c=black:s=960x540",
    "-filter_complex",
    "[0:v][1:v][2:v]hstack=inputs=3[top];"
    "[3:v][4:v][5:v]hstack=inputs=3[bot];"
    "[top][bot]vstack=inputs=2[v]",
    "-map", "[v]",
    "-c:v", "libx264", "-pix_fmt", "yuv420p",
    out_video,
]
res = subprocess.run(cmd, check=False)
if res.returncode != 0:
    print(f"Warning: ffmpeg exited with {res.returncode}")



