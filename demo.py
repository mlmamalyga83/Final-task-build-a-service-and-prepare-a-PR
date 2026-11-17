import os
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.routes import init_routes, router
from llm.client import LLMError
from services.cache import TTLCache
from services.summarizer import Summarizer

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = FastAPI()
app.include_router(router)

cache = TTLCache()
s = Summarizer(cache=cache)
init_routes(s)
client = TestClient(app)

results = []
results.append("=" * 60)
results.append("  LLM SUMMARIZER - FULL DEMONSTRATION")
results.append("=" * 60)
results.append("")

with patch("services.summarizer.call_llm", side_effect=LLMError("LLM unavailable")):
    resp = client.post("/process", json={"text": "Test text for summarization."})
    data = resp.json()
    results.append("[1/6] FALLBACK (LLM unavailable)")
    results.append(f"  HTTP {resp.status_code}")
    results.append(f"  summary: {data['summary']}")
    results.append(f"  model: {data['model']}")
    results.append(f"  cached: {data['cached']}")
results.append("")

with patch("services.summarizer.call_llm", return_value="Short summary of the text."):
    resp = client.post("/process", json={"text": "Some text to summarize."})
    data = resp.json()
    results.append("[2/6] SUCCESS (mocked LLM)")
    results.append(f"  HTTP {resp.status_code}")
    results.append(f"  summary: {data['summary']}")
    results.append(f"  model: {data['model']}")
    results.append(f"  cached: {data['cached']}")
results.append("")

with patch("services.summarizer.call_llm", return_value="Should NOT be called"):
    resp = client.post("/process", json={"text": "Some text to summarize."})
    data = resp.json()
    results.append("[3/6] CACHE HIT (same text)")
    results.append(f"  HTTP {resp.status_code}")
    results.append(f"  summary: {data['summary']}")
    results.append(f"  model: {data['model']}")
    results.append(f"  cached: {data['cached']}")
results.append("")

resp = client.post("/process", json={"text": ""})
results.append("[4/6] VALIDATION ERROR (empty text)")
results.append(f"  HTTP {resp.status_code}")
results.append("")

resp = client.post("/process", json={"text": "a" * 10001})
results.append("[5/6] VALIDATION ERROR (text > 10000 chars)")
results.append(f"  HTTP {resp.status_code}")
results.append("")

resp = client.post("/process", json={})
results.append("[6/6] VALIDATION ERROR (missing field)")
results.append(f"  HTTP {resp.status_code}")
results.append("")

results.append("=" * 60)
results.append("  ALL 6 SCENARIOS COMPLETED")
results.append("=" * 60)

output = "\n".join(results)
print(output)

out_path = os.path.join(BASE_DIR, "screenshots", "demo_results.txt")
with open(out_path, "w", encoding="utf-8") as f:
    f.write(output)
print(f"\nSaved to {out_path}")