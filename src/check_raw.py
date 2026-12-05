import glob
import pandas as pd

for app in ["swiggy", "instamart", "blinkit", "zepto"]:
    files = glob.glob(f"data/raw/{app}/part_*.csv")
    df = pd.concat(pd.read_csv(f, parse_dates=["at"]) for f in files)
    before = len(df)
    df = df[df["at"] >= "2026-06-01"].drop_duplicates("reviewId")
    print(f"\n{app}: {len(df)} rows ({before - len(df)} dropped), "
          f"{df['at'].min():%Y-%m-%d} -> {df['at'].max():%Y-%m-%d}")
    print(df["score"].value_counts(normalize=True).sort_index().round(3).to_dict())
