import json
import os
import psycopg
from dotenv import load_dotenv
from openai import OpenAI
from taxonomy import PROMPT_VERSION, ReviewTags

load_dotenv()
client = OpenAI()
MODEL = os.environ["OPENAI_MODEL"]
LOG = "data/batch/batches.json"
log = json.load(open(LOG))

def parse(body):
    for item in body.get("output", []):
        if item.get("type") == "message":
            for c in item.get("content", []):
                if c.get("type") == "output_text":
                    return ReviewTags.model_validate_json(c["text"])
    raise ValueError("no output_text in response")

with psycopg.connect("dbname=instamart_trust") as conn:
    for path, info in log.items():
        b = client.batches.retrieve(info["batch_id"])
        rc = b.request_counts
        done = f"{rc.completed}/{rc.total} done, {rc.failed} failed" if rc else ""
        print(f"{os.path.basename(path)}: {b.status} {done}")
        if b.status != "completed" or info["collected"]:
            continue

        ok = bad = 0
        for line in client.files.content(b.output_file_id).text.splitlines():
            rec = json.loads(line)
            app, rid = rec["custom_id"].split("|", 1)
            try:
                resp = rec.get("response") or {}
                if resp.get("status_code") != 200:
                    raise ValueError(resp.get("status_code"))
                t = parse(resp["body"])
            except Exception:
                bad += 1
                continue
            conn.execute("""
                INSERT INTO review_tags (app, review_id, primary_theme, secondary_themes,
                    business_line, churn_intent, competitor_mentioned, language,
                    model, prompt_version)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
                (app, rid, t.primary_theme, t.secondary_themes, t.business_line,
                 t.churn_intent, t.competitor_mentioned, t.language, MODEL, PROMPT_VERSION))
            ok += 1
        conn.commit()
        info["collected"] = True
        json.dump(log, open(LOG, "w"), indent=2)
        print(f"   saved {ok} tags, {bad} failed")
