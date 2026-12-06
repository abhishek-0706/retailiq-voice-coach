from pathlib import Path
import argparse
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parent.parent
parser=argparse.ArgumentParser();parser.add_argument("--url",default="http://127.0.0.1:8080");args=parser.parse_args()
with sync_playwright() as p:
    browser=p.chromium.launch(channel="chrome",headless=True)
    page=browser.new_page(viewport={"width":1440,"height":1050},color_scheme="dark")
    errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(args.url,wait_until="domcontentloaded",timeout=60000)
    page.get_by_role("heading",name="RetailIQ Voice Coach",exact=True).wait_for()
    page.wait_for_function("document.querySelectorAll('.pcard').length === 3",timeout=30000)
    assert page.locator(".pcard").count()==3
    page.locator("#factEditor summary").click()
    page.locator("#editName").fill("PureFuel Whey Protein")
    page.locator("#btnSaveFacts").click()
    page.wait_for_function("document.querySelector('#factsStatus').innerText.includes('Review')")
    page.locator("#btnApprove").click()
    page.wait_for_function("!document.querySelector('#btnStart').disabled")
    assert page.locator(".lchip").count()==7
    (ROOT/"docs/screenshots").mkdir(parents=True,exist_ok=True)
    page.screenshot(path=str(ROOT/"docs/screenshots/01-product-brief.png"),full_page=True)
    page.locator("#insights summary").click()
    page.wait_for_function("document.querySelector('#planningCost').innerText.includes('Planning scenario')")
    page.screenshot(path=str(ROOT/"docs/screenshots/02-economics-and-readiness.png"),full_page=True)
    page.set_viewport_size({"width":390,"height":844})
    page.screenshot(path=str(ROOT/"docs/screenshots/03-mobile.png"),full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),"Mobile layout overflows"
    assert not errors,errors
    browser.close()
print("PASS: page load, source edit, approval, languages, economics and mobile layout")
