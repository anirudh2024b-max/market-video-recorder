import os
import time
import subprocess
from datetime import datetime, timezone, timedelta
from playwright.sync_api import sync_playwright

ist = timezone(timedelta(hours=5, minutes=30))
today_str = datetime.now(ist).strftime("%Y-%m-%d")
os.makedirs("frames", exist_ok=True)
os.makedirs("videos", exist_ok=True)

# 5-in-1 Live Chart Dashboard HTML
html_content = """
<!DOCTYPE html>
<html>
<head>
<style>
  body { margin: 0; background: #131722; display: grid; grid-template-columns: 1fr 1fr 1fr; grid-template-rows: 1fr 1fr; height: 100vh; gap: 4px; }
  iframe { width: 100%; height: 100%; border: none; }
</style>
</head>
<body>
  <iframe src="https://tradingview.com"></iframe>
  <iframe src="https://tradingview.com"></iframe>
  <iframe src="https://tradingview.com"></iframe>
  <iframe src="https://tradingview.com"></iframe>
  <!-- On Friday Dec 18, replace NSE%3ANIFTY below with OYO's confirmed NSE symbol (e.g. NSE%3AORAV) -->
  <iframe src="https://tradingview.com"></iframe>
</body>
</html>
"""

with open("dashboard.html", "w") as f:
    f.write(html_content)

# Record 1 frame every 15 seconds for 55 minutes per batch (220 frames)
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1920, "height": 1080})
    page.goto(f"file://{os.path.abspath('dashboard.html')}", wait_until="networkidle")
    time.sleep(8)
    
    for i in range(220):
        page.screenshot(path=f"frames/frame_{i:04d}.png")
        time.sleep(15)
    browser.close()

# Stitch frames into a crisp 1080p MP4 time-lapse video
batch_time = datetime.now(ist).strftime("%Y-%m-%d_%H-%M")
output_video = f"videos/Market_Timelapse_{batch_time}.mp4"
subprocess.run([
    "ffmpeg", "-y", "-framerate", "10", "-i", "frames/frame_%04d.png",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", output_video
])
