"""Check stale product responses and unknown-cost rendering without paid calls.

Run an isolated local server, then: python -m tools.browser_regression_check --url http://127.0.0.1:8095
All product writes in these tests are intercepted in the browser.
"""
import argparse
import asyncio
import copy
import json
from pathlib import Path

from playwright.async_api import async_playwright


async def check(base):
    results = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(channel="chrome", headless=True)
        page = await browser.new_page(viewport={"width": 1440, "height": 1000})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        a, b = "PureFuel_Whey_Matcha", "PureFuel_Whey_Hazelnut"

        async def reset():
            await page.unroute_all(behavior="wait")
            await page.goto(base, wait_until="networkidle")
            await page.wait_for_function("S.rec !== null")

        await reset()
        pack_a = await (await page.request.get(base+"/api/facts/"+a)).json()
        for action in ("read", "approve", "save", "ingest"):
            await reset()
            if action != "read":
                await page.evaluate("id=>selectProduct(id)", a)
            received, release = asyncio.Event(), asyncio.Event()

            def delay_response(ready, gate, mode):
                async def delayed(route):
                    ready.set()
                    await gate.wait()
                    record = copy.deepcopy(pack_a)
                    record["approved"] = mode == "approve"
                    await route.fulfill(json=record)
                return delayed

            endpoint = "/api/ingest/" if action == "ingest" else "/api/facts/"
            await page.route("**"+endpoint+a, delay_response(received, release, action))
            if action == "read":
                await page.evaluate("id=>{window.pendingProduct=selectProduct(id);}", a)
            else:
                button = {"approve":"btnApprove", "save":"btnSaveFacts", "ingest":"btnIngest"}[action]
                await page.evaluate("id=>{window.pendingProduct=document.getElementById(id).onclick();}", button)
            await asyncio.wait_for(received.wait(), 5)
            if action == "read":
                assert await page.locator("#btnApprove").is_disabled()
                assert await page.locator("#btnSaveFacts").is_disabled()
                results.append("loading product facts disables editing and approval")
            await page.evaluate("id=>selectProduct(id)", b)
            release.set()
            await page.evaluate("window.pendingProduct")
            state = await page.evaluate("({selected:S.pid,record:S.rec?.product_id,view:S.step})")
            assert state == {"selected": b, "record": b, "view": 1}, (action, state)
            results.append("stale "+action+" cannot replace another product's facts")

        await reset()
        await page.evaluate("id=>selectProduct(id)", a)
        products = await (await page.request.get(base+"/api/products")).json()
        received, release = asyncio.Event(), asyncio.Event()

        async def slow_products(route):
            received.set()
            await release.wait()
            await route.fulfill(json=products)

        async def approve(route):
            record = copy.deepcopy(pack_a)
            record["approved"] = True
            await route.fulfill(json=record)

        await page.route("**/api/products", slow_products)
        await page.route("**/api/facts/"+a, approve)
        await page.evaluate("()=>{window.pendingApproval=document.getElementById('btnApprove').onclick();}")
        await asyncio.wait_for(received.wait(), 5)
        await page.evaluate("id=>selectProduct(id)", b)
        release.set()
        await page.evaluate("window.pendingApproval")
        assert await page.evaluate("S.step") == 1
        results.append("late product-list refresh cannot move another product into practice")

        await reset()
        received, release = asyncio.Event(), asyncio.Event()
        old_calls = 0

        async def reordered(route):
            nonlocal old_calls
            old_calls += 1
            record = copy.deepcopy(pack_a)
            if old_calls == 1:
                record["revision"] = "stale-response"
                received.set()
                await release.wait()
            else:
                record["revision"] = "current-response"
            await route.fulfill(json=record)

        await page.route("**/api/facts/"+a, reordered)
        await page.evaluate("id=>{window.oldProduct=selectProduct(id);}", a)
        await asyncio.wait_for(received.wait(), 5)
        await page.evaluate("id=>selectProduct(id)", b)
        await page.evaluate("id=>selectProduct(id)", a)
        release.set()
        await page.evaluate("window.oldProduct")
        assert await page.evaluate("S.rec.revision") == "current-response"
        results.append("returning to the same product ignores its older request")

        await reset()
        response = await page.request.get(base+"/api/cost")
        cost = await response.json()
        cost["planning_scenario"]["estimated_model_cost_per_practice_usd"] = None
        cost["planning_scenario"]["estimated_1000_practices_usd"] = None
        async def unknown_cost(route):
            await route.fulfill(json=cost)
        await page.route("**/api/cost", unknown_cost)
        await page.locator("#tab-insights").click()
        await page.wait_for_function("document.querySelector('#planningCost').innerText.includes('estimate unavailable')")
        results.append("unknown model price is displayed without a JavaScript error")
        assert not errors, errors
        await page.set_viewport_size({"width":390,"height":844})
        assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        results.append("390px layout has no horizontal overflow")
        await browser.close()
    output = {"passed": True, "checks": results, "paid_model_calls": 0,
              "writes": "Product updates intercepted; original server facts were not changed."}
    Path("artifacts").mkdir(exist_ok=True)
    Path("artifacts/browser-regression-results.json").write_text(json.dumps(output,indent=2),encoding="utf-8")
    print(json.dumps(output))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8095")
    args = parser.parse_args()
    asyncio.run(check(args.url.rstrip("/")))
