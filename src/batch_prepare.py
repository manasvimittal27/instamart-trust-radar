import json
import os
from datetime import datetime
import psycopg
from dotenv import load_dotenv
from taxonomy import PROMPT_VERSION, ReviewTags, SYSTEM, user_message

load_dotenv()
MODEL = os.environ["OPENAI_MODEL"]
CHUNK = 5000
OUT_DIR = "data/batch"
stamp = datetime.now().strftime("%Y%m%d%H%M")

schema = ReviewTags.model_json_schema()
schema["additionalProperties"] = False   # required for strict structured output

os.makedirs(OUT_DIR, exist_ok=True)
with psycopg.connect("dbname=instamart_trust") as conn:
    rows = conn.execute("""
        SELECT s.app, s.review_id, r.rating, r.content
        FROM tag_sample s
        JOIN reviews r USING (app, review_id)
        LEFT JOIN review_tags t USING (app, review_id)
        WHERE t.review_id IS NULL
        ORDER BY s.app, s.review_id""").fetchall()

files = []
for start in range(0, len(rows), CHUNK):
    path = f"{OUT_DIR}/requests_{PROMPT_VERSION}_{stamp}_{start // CHUNK:02d}.jsonl"
    with open(path, "w") as f:
        for app, rid, rating, content in rows[start:start + CHUNK]:
            req = {
                "custom_id": f"{app}|{rid}",
                "method": "POST",
                "url": "/v1/responses",
                "body": {
                    "model": MODEL,
                    "input": [{"role": "system", "content": SYSTEM},
                              {"role": "user", "content": user_message(app, rating, content)}],
                    "text": {"format": {"type": "json_schema", "name": "review_tags",
                                        "schema": schema, "strict": True}},
                },
            }
            f.write(json.dumps(req, ensure_ascii=False) + "\n")
    files.append(path)

print(f"{len(rows)} requests in {len(files)} files:")
for p in files:
    print("  ", p)
