import time
from playwright.sync_api import sync_playwright

TICKERS = ["NSE:SUZLON", "NSE:KPITTECH", "NSE:IEX", "BINANCE:BTCUSDT"]

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False, args=["--start-maximized", "--no-sandbox"])
    context = browser.new_context(viewport={"width": 1920, "height": 1080})
    page = context.new_page()

    # Record for 30 minutes (adjust seconds as needed; max ~20000s per GitHub run)
    end_time = time.time() + (30 * 60)
    index = 0

    while time.time() < end_time:
        symbol = TICKERS[index % len(TICKERS)]
        url = f"https://tradingview.com{symbol}"
        page.goto(url, wait_until="domcontentloaded")
        
        # Hold each live chart on screen for 2 minutes
        time.sleep(120)
        index += 1

    browser.close()
