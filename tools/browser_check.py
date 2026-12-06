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
    page.wait_for_function("document.querySelectorAll('.pcard').length >= 3",timeout=30000)
    assert page.locator(".pcard").count()>=3
    assert page.locator('[role="tab"]').count()==5
    assert page.locator('[role="tabpanel"]:visible').count()==1
    assert page.locator('#tab-s3').get_attribute('aria-disabled')=='true'
    page.locator('#tab-s1').focus()
    page.keyboard.press('End')
    assert page.locator('#tab-insights').evaluate('(e)=>e===document.activeElement')
    page.keyboard.press('Home')
    assert page.locator('#tab-s1').evaluate('(e)=>e===document.activeElement')
    page.screenshot(path=str(ROOT/'docs/screenshots/01-product-brief.png'),full_page=True)
    page.locator("#factEditor summary").click()
    page.locator("#editName").fill("PureFuel Whey Protein")
    page.locator("#btnSaveFacts").click()
    page.locator("#factEditor summary").click()
    page.wait_for_function("document.querySelector('#factsStatus').innerText.includes('Review')")
    page.locator("#btnApprove").click()
    page.wait_for_function("!document.querySelector('#btnStart').disabled")
    assert page.locator(".lchip").count()==7
    (ROOT/"docs/screenshots").mkdir(parents=True,exist_ok=True)
    page.locator("#toast").evaluate("e=>e.replaceChildren()")
    page.screenshot(path=str(ROOT/"docs/screenshots/04-voice-studio.png"),full_page=True)
    assert page.locator('#s2').is_visible()
    page.locator('#voiceMode').select_option('assist')
    assert page.locator('#voiceHeading').inner_text()=='Ask your frontline copilot'
    assert not page.locator('#scenario').is_visible()
    page.locator('#voiceMode').select_option('practice')
    assert page.locator('#scenario').is_visible()
    # Tab changes cannot hide the stop control during an active voice session.
    page.evaluate('running=true')
    page.locator('#tab-insights').click()
    assert page.locator('#s2').is_visible()
    page.evaluate('running=false')
    page.locator('#tab-handoffs').click()
    assert page.locator('#handoffs').is_visible()
    page.wait_for_function("document.querySelector('#ticketList').innerText.length>0")
    page.locator('#tab-insights').click()
    page.wait_for_function("document.querySelector('#planningCost').innerText.includes('Planning scenario')")
    page.screenshot(path=str(ROOT/"docs/screenshots/02-economics-and-readiness.png"),full_page=True)
    page.locator('#tab-s2').click()
    page.screenshot(path=str(ROOT/'artifacts/ui-voice.png'),full_page=True)
    page.locator('#tab-s1').click()
    page.locator("#toast").evaluate("e=>e.replaceChildren()")
    page.set_viewport_size({"width":390,"height":844})
    page.screenshot(path=str(ROOT/"docs/screenshots/03-mobile.png"),full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),"Mobile layout overflows"
    # All five destinations remain accessible in the compact horizontal tab bar.
    for view in ['insights','handoffs','s1','s2']:
        page.locator('#tab-'+view).click(timeout=10000)
        assert page.locator('#'+view).is_visible()
        assert page.locator('[role="tabpanel"]:visible').count()==1
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.set_viewport_size({'width':768,'height':1024})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors,errors
    browser.close()
print("PASS: keyboard navigation, five tabs, source edit/approval, mode switching, active-session guard, reports and responsive layout")
