import pandas as pd
import psycopg
from sklearn.metrics import classification_report, cohen_kappa_score
from taxonomy import THEMES, PROMPT_VERSION

pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 20)

gold = pd.read_csv("data/processed/gold_labeled.csv", dtype=str)
gold["my_theme"] = gold["my_theme"].fillna("").str.strip().str.lower()
gold = gold[gold["my_theme"] != ""]
gold["my_churn"] = gold["my_churn"].fillna("").str.strip().str.lower().eq("yes")

bad = gold[~gold["my_theme"].isin(THEMES)]
if len(bad):
    print("Fix these labels first (typos?):")
    print(bad[["review_id", "my_theme"]])
    raise SystemExit

with psycopg.connect("dbname=instamart_trust") as conn:
    rows = conn.execute("""SELECT app, review_id, primary_theme, secondary_themes, churn_intent
                           FROM review_tags WHERE prompt_version = %s""", (PROMPT_VERSION,)).fetchall()
model = pd.DataFrame(rows, columns=["app", "review_id", "primary_theme", "secondary_themes", "churn_intent"])

df = gold.merge(model, on=["app", "review_id"], how="inner")
df["lenient"] = df.apply(lambda r: r.my_theme == r.primary_theme
                         or r.my_theme in (r.secondary_themes or []), axis=1)

print(f"\nPrompt {PROMPT_VERSION} | compared {len(df)} reviews")
print(f"Theme accuracy (exact):   {(df.my_theme == df.primary_theme).mean():.1%}")
print(f"Theme accuracy (lenient): {df.lenient.mean():.1%}")
print(f"Cohen's kappa:            {cohen_kappa_score(df.my_theme, df.primary_theme):.2f}")
print(f"Churn agreement:          {(df.my_churn == df.churn_intent).mean():.1%}\n")

print(classification_report(df.my_theme, df.primary_theme, zero_division=0))
print(pd.crosstab(df.my_theme, df.primary_theme, rownames=["human"], colnames=["model"]))

dis = df[df.my_theme != df.primary_theme]
dis.to_csv("data/processed/gold_disagreements.csv", index=False)
print(f"\n--- {len(dis)} disagreements (saved to gold_disagreements.csv) ---")
for _, r in dis.iterrows():
    print(f"\n[{r.app} {r.rating}★] you={r.my_theme}  model={r.primary_theme}")
    print(f"  {str(r.content)[:220]}") 
