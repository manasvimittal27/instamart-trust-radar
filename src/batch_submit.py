import glob
import json
import os
from dotenv import load_dotenv
from openai import OpenAI
from taxonomy import PROMPT_VERSION

load_dotenv()
client = OpenAI()
LOG = "data/batch/batches.json"
log = json.load(open(LOG)) if os.path.exists(LOG) else {}

for path in sorted(glob.glob(f"data/batch/requests_{PROMPT_VERSION}_*.jsonl")):
    if path in log:
        print("already submitted:", path)
        continue
    uploaded = client.files.create(file=open(path, "rb"), purpose="batch")
    batch = client.batches.create(input_file_id=uploaded.id,
                                  endpoint="/v1/responses",
                                  completion_window="24h")
    log[path] = {"batch_id": batch.id, "collected": False}
    json.dump(log, open(LOG, "w"), indent=2)
    print("submitted", path, "->", batch.id)
