import glob
import pandas as pd
import psycopg

COLS = {
    "reviewId": "review_id", "app": "app", "score": "rating",
    "content": "content", "thumbsUpCount": "thumbs_up",
    "appVersion": "app_version", "reviewCreatedVersion": "review_created_version",
    "at": "reviewed_at", "replyContent": "reply_content", "repliedAt": "replied_at",
}

files = glob.glob("data/raw/*/part_*.csv")
df = pd.concat(pd.read_csv(f) for f in files)[list(COLS)].rename(columns=COLS)
df["reviewed_at"] = pd.to_datetime(df["reviewed_at"])
df["replied_at"] = pd.to_datetime(df["replied_at"])
df = df[df["reviewed_at"] >= "2026-06-01"].drop_duplicates(["app", "review_id"])
df = df.astype(object).where(df.notna(), None)   # NaN/NaT -> NULL

with psycopg.connect("dbname=instamart_trust") as conn:
    with conn.cursor() as cur:
        cur.execute("TRUNCATE reviews")
        with cur.copy(f"COPY reviews ({', '.join(df.columns)}) FROM STDIN") as copy:
            for row in df.itertuples(index=False):
                copy.write_row(row)
print(f"Loaded {len(df):,} rows from {len(files)} files")
