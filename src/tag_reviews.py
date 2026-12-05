import os
import sys
import psycopg
from dotenv import load_dotenv
from openai import OpenAI
from taxonomy import PROMPT_VERSION, ReviewTags, SYSTEM, user_message

load_dotenv()
client = OpenAI()
MODEL = os.environ["OPENAI_MODEL"]

def tag(app, rating, content):
    resp = client.responses.parse(
        model=MODEL,
        input=[{"role": "system", "content": SYSTEM},
               {"role": "user", "content": user_message(app, rating, content)}],
        text_format=ReviewTags,
    )
    return resp.output_parsed

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "50"
    source, limit = ("gold_sample", 1000) if mode == "gold" else ("tag_sample", int(mode))

    with psycopg.connect("dbname=instamart_trust") as conn:
        rows = conn.execute(f"""
            SELECT s.app, s.review_id, r.rating, r.content
            FROM {source} s
            JOIN reviews r USING (app, review_id)
            LEFT JOIN review_tags t USING (app, review_id)
            WHERE t.review_id IS NULL
            ORDER BY random() LIMIT %s""", (limit,)).fetchall()

        for i, (app, rid, rating, content) in enumerate(rows, 1):
            try:
                t = tag(app, rating, content)
            except Exception as e:
                print(f"  skipped {rid}: {e}")
                continue
            conn.execute("""
                INSERT INTO review_tags (app, review_id, primary_theme, secondary_themes,
                    business_line, churn_intent, competitor_mentioned, language,
                    model, prompt_version)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
                (app, rid, t.primary_theme, t.secondary_themes, t.business_line,
                 t.churn_intent, t.competitor_mentioned, t.language, MODEL, PROMPT_VERSION))
            conn.commit()
            churn = "CHURN" if t.churn_intent else "     "
            print(f"[{i}/{len(rows)}] {app:9} {rating}★ {t.primary_theme:22} {churn} | {content[:60]}")
