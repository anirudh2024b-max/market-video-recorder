import os
import shutil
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
    "NSE:PRISMOYO",
]

with sync_playwright() as p:
    browser = p.chromium.launch()
    pages = []
    for sym in tickers:
        page = browser.new_page(viewport={"width": 960, "height": 540})
        encoded_sym = sym.replace(":", "%3A")
        target_url = f"https://www.tradingview.com/chart/?symbol={encoded_sym}"
        page.goto(target_url, wait_until="domcontentloaded", timeout=60000)
        pages.append(page)
    time.sleep(15)

    # 12 frames * 15 seconds = 3 minutes total capture time
    for i in range(12):
        for idx, page in enumerate(pages):
            page.screenshot(path=f"frames/p{idx}_{i:04d}.png")
        time.sleep(15)

    browser.close()

batch_time = datetime.now(ist).strftime("%Y-%m-%d_%H-%M")
output_video = f"videos/Market_Timelapse_{batch_time}.mp4"

cmd = [
    "ffmpeg", "-y",
    "-framerate", "10",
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
    "-c:v", "libx264",
    "-pix_fmt", "yuv420p",
    "-crf", "18",
    "-movflags", "+faststart",
    output_video,
]

res = subprocess.run(cmd, capture_output=True, text=True, check=False)
if res.returncode != 0 or not os.path.exists(output_video) or os.path.getsize(output_video) < 1024:
    print(f"Warning: ffmpeg failed (rc={res.returncode})")
    print((res.stderr or "")[-2000:])
    if os.path.exists(output_video):
        os.remove(output_video)
else:
    print(f"Saved {output_video} ({os.path.getsize(output_video)} bytes)")

shutil.rmtree("frames", ignore_errors=True)
