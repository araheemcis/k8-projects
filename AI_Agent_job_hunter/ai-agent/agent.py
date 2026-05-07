import os
import sqlite3
import asyncio
from google import genai
from playwright.async_api import async_playwright

# Configuration
DB_PATH = "/app/data/jobs.db"
SCREENSHOT_PATH = "/app/data/debug_screenshot.png"
BROWSER_WS = os.environ.get("BROWSER_WS", "ws://ai-agent-browser-svc:3000")
GEMINI_KEY = os.environ.get("GEMINI_API_KEY")

# Context for this specific run
RUN_ID = os.environ.get("JOB_RUN_ID", "manual")
TARGET_ROLE = os.environ.get("TARGET_ROLE", "Engineer")
TARGET_LOCATION = os.environ.get("TARGET_LOCATION", "Remote")
TECH_STACK = os.environ.get("TECH_STACK", "Kubernetes")

def init_db():
    """Initializes the SQLite database with the correct schema."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_run_id TEXT,
            title TEXT,
            status TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

async def scrape_jobs():
    """Connects to the browser service and scrapes job titles."""
    async with async_playwright() as p:
        try:
            # Increase connection timeout to 30s for the remote browser service
            browser = await p.chromium.connect_over_cdp(BROWSER_WS, timeout=30000)
            
            # Use a realistic User Agent to avoid bot detection
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
            )
            page = await context.new_page()

            query = f"{TARGET_ROLE} {TECH_STACK} jobs in {TARGET_LOCATION}"
            # Switching to standard search for better results
            search_url = f"https://duckduckgo.com/?q={query.replace(' ', '+')}&ia=web"

            print(f"DEBUG: Navigating to {search_url}")
            await page.goto(search_url, wait_until="domcontentloaded")
            
            # Attempt to wait for the results with a 15s timeout
            try:
                # Target common DDG result selectors
                await page.wait_for_selector("[data-testid='result-title-a'], .result__a", timeout=15000)
            except Exception as timeout_err:
                # Capture what the browser sees if it fails
                await page.screenshot(path=SCREENSHOT_PATH)
                print(f"Scrape Timeout: Saved debug screenshot to {SCREENSHOT_PATH}")
                raise timeout_err

            titles = await page.locator("[data-testid='result-title-a'], .result__a").all_inner_texts()
            await browser.close()
            
            # Clean and filter results
            return [t.strip() for t in titles if len(t.strip()) > 10][:5]
        
        except Exception as e:
            print(f"Scrape Error: {e}")
            return []

async def main():
    print(f"Starting Job Run: {RUN_ID}")
    init_db()
    raw_jobs = await scrape_jobs()

    if raw_jobs:
        # Gemini Analysis Section
        if GEMINI_KEY:
            try:
                # Using 1.5-flash for better quota stability
                client = genai.Client(api_key=GEMINI_KEY)
                prompt = f"Summarize these job leads for a {TARGET_ROLE}: {raw_jobs}"
                response = client.models.generate_content(
                    model="gemini-1.5-flash", 
                    contents=prompt
                )
                print(f"Gemini Analysis complete.")
            except Exception as e:
                print(f"Gemini Analysis Failed (likely quota): {e}")

        # Save to Shared Database
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        for title in raw_jobs:
            cursor.execute(
                'INSERT INTO jobs (title, job_run_id, status) VALUES (?, ?, ?)',
                (title, RUN_ID, 'new')
            )
        conn.commit()
        conn.close()
        print(f"Run {RUN_ID} complete. Saved {len(raw_jobs)} entries.")
    else:
        print("No results found. Check the screenshot in the data directory.")

if __name__ == "__main__":
    asyncio.run(main())
