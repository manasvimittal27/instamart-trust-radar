import os
import socket
socket.setdefaulttimeout(30)
import sys
import time
from datetime import datetime
import pandas as pd
from google_play_scraper import reviews, Sort

APPS = {
    "swiggy": "in.swiggy.android",
    "instamart": "in.swiggy.android.instamart",
    "blinkit": "com.grofers.customerapp",
    "zepto": "com.zeptoconsumerapp",
}
CUTOFF = datetime(2026, 6, 1)
SAVE_EVERY = 25      # pages -> 25 x 200 = 5,000 reviews per part file
MAX_RETRIES = 3

def save_part(rows, name, part):
    df = pd.DataFrame(rows).drop(columns=["userName", "userImage"], errors="ignore")
    df["app"] = name
    path = f"data/raw/{name}/part_{part:03d}.csv"
    df.to_csv(path, index=False)
    print(f"  saved {len(df)} rows -> {path}")

def scrape_app(name, app_id):
    os.makedirs(f"data/raw/{name}", exist_ok=True)
    rows, token, pages, part = [], None, 0, 0
    while True:
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                batch, token = reviews(app_id, lang="en", country="in",
                                       sort=Sort.NEWEST, count=200,
                                       continuation_token=token)
                break
            except Exception as e:
                print(f"  error (attempt {attempt}): {e} - waiting 30s")
                time.sleep(30)
        else:
            print("  too many errors, stopping. Parts saved so far are safe.")
            break

        if not batch:
            break
        rows.extend(batch)
        pages += 1
        oldest = batch[-1]["at"]
        print(f"{name}: page {pages}, oldest so far {oldest:%Y-%m-%d}")

        if pages % SAVE_EVERY == 0:
            save_part(rows, name, part)
            rows, part = [], part + 1
        if oldest < CUTOFF or token is None:
            break
        time.sleep(1)

    if rows:
        save_part(rows, name, part)

if __name__ == "__main__":
    name = sys.argv[1]
    scrape_app(name, APPS[name])