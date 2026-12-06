"""Headless feedback test with a synthetic transcript (one correct, one wrong, one unstated claim).
Usage: python -m tools.test_feedback [lang]"""
import os
if os.environ.get("RETAILIQ_RUN_LIVE_TESTS") != "1":
    raise SystemExit("Explicit live test only: set RETAILIQ_RUN_LIVE_TESTS=1 to call Gemini.")

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fastapi.testclient import TestClient

from backend import facts_store
from backend.main import app

lang = sys.argv[1] if len(sys.argv) > 1 else "en"
pid = "PureFuel_Whey_Matcha"
c = TestClient(app)

sid = facts_store.save_session({
    "session_id": "synthetic_test",
    "product_id": pid, "language": lang, "scenario": "price", "duration_s": 60,
    "transcript": [
        {"role": "customer", "text": "Which protein powder is good for me? Is this one very expensive?"},
        {"role": "associate", "text": "This is PureFuel Whey Protein Matcha. It has 24 g of protein per scoop and no added sugar. "
                                      "It has 30 g of protein per 100 rupees. Once opened it stays fresh for 12 months."},
        {"role": "customer", "text": "Does it have caffeine? And what is the price?"},
        {"role": "associate", "text": "Yes, about 30 mg caffeine per scoop from matcha. MRP is Rs 3,299 for 1 kg."},
    ],
    "live_usage": {},
})
r = c.post(f"/api/feedback/{sid}")
print(r.status_code)
d = r.json()
if r.status_code == 200:
    f = d["feedback"]
    print("SUMMARY:", f["summary"])
    for cl in f["claims"]:
        print(f" - [{cl['status']}] p{cl['source_page']} {cl['fact_id']}: {cl['claim']} -> {cl['note']}")
    print("missed:", f["missed_benefits"])
    print("clarify:", f["clarify"])
    print("scores:", f["objections_handled"], f["benefit_explanation_score"])
    print("retry:", f["retry_focus"])
else:
    print(d)
