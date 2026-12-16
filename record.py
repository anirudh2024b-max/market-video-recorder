

import os
import time
import subprocess
from datetime import datetime, timezone, timedelta
from playwright.sync_api import sync_playwright

ist = timezone(timedelta(hours=5, minutes=30))
os.makedirs("frames", exist_ok=True)
os.makedirs("videos", exist_ok=True)

# Direct chart URLs for each company (avoids embed widget restrictions)
assets = [
    ("SUZLON", "https://tradingview.com"),
    ("KPITTECH", "https://tradingview.com"),
    ("IEX", "https://tradingview.com"),
    ("BITCOIN", "https://tradingview.com"),
    # On Friday Dec 18 at 10:00 AM IST, replace BSE%3ASENSEX with OYO's symbol (e.g., BSE%3AORAV)
    ("NIFTY_OYO", "https://tradingview.com")
]

with sync_playwright() as p:
    browser = p.chromium.launch()
    # Open 5 pages at 960x540 each so we can stitch them into one 1920x1080 grid
    pages = []
    for name, url in assets:
        page = browser.new_page(viewport={"width": 960, "height": 540})
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        pages.append((name, page))
    
    time.sleep(12)  # Wait for all 5 charts to finish rendering
    
    # Capture 220 frames (1 frame every 15 seconds = 55 minutes per hourly run)
    for i in range(220):
        for idx, (name, page) in enumerate(pages):
            page.screenshot(path=f"frames/p{idx}_{i:04d}.png")
        time.sleep(15)
    browser.close()

# Stitch all 5 charts into one 1920x1080 5-in-1 grid video using FFmpeg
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
    "nullsrc=size=2880x1080 [base];"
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
