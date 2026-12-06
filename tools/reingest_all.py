"""Re-extract facts for every flyer and approve them (dev convenience). Usage: python -m tools.reingest_all"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fastapi.testclient import TestClient

from backend.main import app

c = TestClient(app)
for p in c.get("/api/products").json():
    r = c.post(f"/api/ingest/{p['id']}")
    if r.status_code != 200:
        print(p["id"], "FAILED", r.status_code, r.text[:200])
        continue
    pack = r.json()["pack"]
    c.put(f"/api/facts/{p['id']}", json={"pack": pack, "approved": True})
    cats = sorted({f["category"] for f in pack["facts"]})
    print(f"{p['id']}: {len(pack['facts'])} facts | categories: {', '.join(cats)}")
    print("  NOT STATED:", " | ".join(pack["missing_info"]))
