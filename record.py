
import os
import time
import subprocess
from datetime import datetime, timezone, timedelta
from playwright.sync_api import sync_playwright

ist = timezone(timedelta(hours=5, minutes=30))
os.makedirs("frames", exist_ok=True)
os.makedirs("videos", exist_ok=True)

# Each box below explicitly loads one specific company/asset by its ticker symbol
html_content = """
<!DOCTYPE html>
<html>
<head>
<style>
  body { margin: 0; background: #131722; display: grid; grid-template-columns: 1fr 1fr 1fr; grid-template-rows: 1fr 1fr; height: 100vh; gap: 4px; }
  .box { width: 100%; height: 100%; }
</style>
</head>
<body>
  <!-- 1. SUZLON ENERGY -->
  <div class="box" id="chart1"></div>
  <!-- 2. KPIT TECHNOLOGIES -->
  <div class="box" id="chart2"></div>
  <!-- 3. INDIAN ENERGY EXCHANGE (IEX) -->
  <div class="box" id="chart3"></div>
  <!-- 4. BITCOIN -->
  <div class="box" id="chart4"></div>
  <!-- 5. NIFTY 50 (Replace "NSE:NIFTY" with OYO's NSE symbol on Friday Dec 18) -->
  <div class="box" id="chart5"></div>

  <script type="text/javascript" src="https://tradingview.com"></script>
  <script type="text/javascript">
    const symbols = [
      { id: "chart1", sym: "NSE:SUZLON" },
      { id: "chart2", sym: "NSE:KPITTECH" },
      { id: "chart3", sym: "NSE:IEX" },
      { id: "chart4", sym: "BINANCE:BTCUSDT" },
      { id: "chart5", sym: "NSE:NIFTY" }
    ];
    symbols.forEach(item => {
      new TradingView.widget({
        "autosize": true,
        "symbol": item.sym,
        "interval": "5",
        "timezone": "Asia/Kolkata",
        "theme": "dark",
        "style": "1",
        "locale": "en",
        "hide_top_toolbar": false,
        "save_image": false,
        "container_id": item.id
      });
    });
  </script>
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
    time.sleep(10)
    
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
