import os
import time
import subprocess
from datetime import datetime, timezone, timedelta
from playwright.sync_api import sync_playwright

ist = timezone(timedelta(hours=5, minutes=30))
os.makedirs("frames", exist_ok=True)
os.makedirs("videos", exist_ok=True)

# Tickers are joined dynamically so URLs never break when copy-pasting
tickers = [
    "NSE:SUZLON",
    "NSE:KPITTECH",
    "NSE:IEX",
    "BINANCE:BTCUSDT",
    "NSE:PRISMOYO"  # On Friday Dec 18 at 10:00 AM IST, replace NSE:NIFTY with OYO's NSE symbol (e.g. NSE:ORAV)
]

base_url = "https://tradingview.com"

with sync_playwright() as p:
    browser = p.chromium.launch()
    pages = []
    for sym in tickers:
        page = browser.new_page(viewport={"width": 960, "height": 540})
        page.goto(base_url + sym, wait_until="domcontentloaded", timeout=60000)
        pages.append(page)
    
    time.sleep(15)  # Give all 5 candlestick charts 15 seconds to load completely
    
    # Keep at 4 for your 1-minute test; change to 220 before sleeping for full 55-min recordings
    for i in range(4):
        for idx, page in enumerate(pages):
            page.screenshot(path=f"frames/p{idx}_{i:04d}.png")
        time.sleep(15)
    browser.close()

# Stitch all 5 live candlestick charts into one 2880x1080 dark grid video
batch_time = datetime.now(ist).strftime("%Y-%m-%d_%H-%M")
output_video = f"videos/Market_Timelapse_{batch_time}.mp4"
subprocess.run([
    "ffmpeg", "-y", "-framerate", "10",
    "-i", "frames/p0_%04d.png",
    "-i", "frames/p1_%04d.png",
    "-i", "frames/p2_%04d.png",
    "-i", "frames/p3_%04d.png",
    "-i", "frames/p4_%04d.png",
    "-filter_complex",
    "color=c=black:s=2880x1080 [base];"
    "[0:v] setpts=PTS-STARTPTS [p0];"
    "[1:v] setpts=PTS-STARTPTS [p1];"
    "[2:v] setpts=PTS-STARTPTS [p2];"
    "[3:v] setpts=PTS-STARTPTS [p3];"
    "[4:v] setpts=PTS-STARTPTS [p4];"
    "[base][p0] overlay=shortest=1:x=0:y=0 [tmp1];"
    "[tmp1][p1] overlay=shortest=1:x=960:y=0 [tmp2];"
    "[tmp2][p2] overlay=shortest=1:x=1920:y=0 [tmp3];"
    "[tmp3][p3] overlay=shortest=1:x=0:y=540 [tmp4];"
    "[tmp4][p4] overlay=shortest=1:x=960:y=540",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", output_video
])
