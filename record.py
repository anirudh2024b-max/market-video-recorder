from datetime import datetime
from pathlib import Path
import time
import zipfile
from playwright.sync_api import sync_playwright

TICKERS = [
    "NSE:SUZLON",
    "NSE:KPITTECH",
    "NSE:IEX",
    "BINANCE:BTCUSDT",
    "NSE:PRISMOYO",
]

batch_id = datetime.utcnow().strftime("%Y-%m-%d_%H-%M-%S")
shots_dir = Path("screenshots") / f"run_{batch_id}"
shots_dir.mkdir(parents=True, exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False, args=["--start-maximized", "--no-sandbox"])
    context = browser.new_context(viewport={"width": 1920, "height": 1080})
    page = context.new_page()

    # Record for 30 minutes (adjust seconds as needed; max ~20000s per GitHub run)
    end_time = time.time() + (30 * 60)
    index = 0
    while time.time() < end_time:
        symbol = TICKERS[index % len(TICKERS)]
        safe_symbol = symbol.replace(":", "_")
        url = f"https://www.tradingview.com/chart/?symbol={symbol}"
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        time.sleep(15)
        page.screenshot(path=str(shots_dir / f"{index:03d}_{safe_symbol}.png"), full_page=False)
        # Hold each live chart on screen for 2 minutes total
        time.sleep(105)
        index += 1

    browser.close()

zip_path = Path("screenshots") / f"Market_Screenshots_{batch_id}.zip"
with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_STORED) as zf:
    for img in sorted(shots_dir.glob("*.png")):
        zf.write(img, arcname=img.name)
