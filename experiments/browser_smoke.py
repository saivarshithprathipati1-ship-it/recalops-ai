from playwright.sync_api import sync_playwright
import os
from pathlib import Path
base='http://127.0.0.1:5000'
# This script must be run against disposable demo data, never cloud.
import urllib.request
import json
assert json.load(urllib.request.urlopen(base+'/api/config'))['mode']=='demo', 'Use an isolated demo server only.'
output=Path('reports/browser-smoke');output.mkdir(parents=True,exist_ok=True)
pages=['/','/pages/incidents.html','/pages/log-analyzer.html','/pages/ai-workspace.html','/pages/memory-explorer.html','/pages/ml-analytics.html','/pages/settings.html']
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True, **({'executable_path': os.environ['CHROMIUM_PATH']} if os.getenv('CHROMIUM_PATH') else {}))
    context=browser.new_context(viewport={'width':1440,'height':900})
    page=context.new_page();page.set_default_timeout(15000)
    errors=[]
    page.on('pageerror',lambda exc:errors.append(str(exc)))
    page.goto(base)
    page.wait_for_selector('text=Total incidents')
    page.screenshot(path=str(output/'empty.png'),full_page=True)
    page.goto(base+'/pages/incidents.html')
    page.get_by_label('Title',exact=True).fill('Synthetic browser verification')
    page.get_by_label('Description',exact=True).fill('Synthetic PostgreSQL connection pool exhaustion and timeout.')
    page.get_by_label('Service',exact=True).fill('PostgreSQL')
    page.get_by_label('Severity',exact=True).first.select_option('high')
    page.get_by_role('button',name='Create incident',exact=True).click()
    page.wait_for_url('**?incident=*')
    page.get_by_role('heading',name='Synthetic browser verification').wait_for()
    page.get_by_label('Search incidents').fill('no match')
    page.get_by_text('No matching incidents.').wait_for()
    page.get_by_label('Search incidents').fill('Synthetic')
    page.get_by_label('Add log').fill('Synthetic timeout observed.')
    with page.expect_navigation():
        page.get_by_role('button',name='Save log').click()
    page.get_by_role('heading',name='Synthetic browser verification').wait_for()
    page.goto(base+'/pages/settings.html')
    page.get_by_label('Feedback verification token').fill('browser-verify')
    page.get_by_label('Telemetry / memory token').fill('browser-test')
    page.get_by_role('button',name='Save session tokens').click()
    page.get_by_text('Tokens saved for this browser session.').wait_for()
    page.goto(base+'/pages/ai-workspace.html')
    page.get_by_role('button',name='Analyze and save').click()
    page.get_by_text('Analysis saved to incident',exact=False).wait_for(timeout=90000)
    page.get_by_label('Verified root cause').fill('Synthetic pool leak')
    page.get_by_label('Attempted solution').fill('Close database connection after use')
    page.get_by_label('Solution succeeded').check()
    page.get_by_label('I verified this synthetic outcome').check()
    page.get_by_role('button',name='Save verified resolution').click()
    page.get_by_text('Verified resolution saved.',exact=False).wait_for()
    page.get_by_role('button',name='Learn from saved resolution').click()
    page.get_by_text('Feedback retained successfully.').wait_for()
    page.goto(base+'/pages/memory-explorer.html')
    page.get_by_label('Search query').fill('PostgreSQL')
    page.get_by_role('button',name='Search',exact=True).click()
    page.get_by_text('Memory search completed.').wait_for()
    for url in pages:
        page.goto(base+url)
        page.wait_for_selector('#liveContent .live-panel')
        assert page.locator('#liveNotice').inner_text()=='' ,url
        print('Rendered',url,flush=True)
    page.goto(base)
    page.wait_for_selector('text=Total incidents')
    page.screenshot(path=str(output/'desktop.png'),full_page=True)
    page.set_viewport_size({'width':390,'height':844})
    for url in pages:
        page.goto(base+url)
        page.wait_for_selector('#liveContent .live-panel')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), url
    page.goto(base)
    page.wait_for_selector('text=Total incidents')
    page.get_by_role('button',name='Toggle navigation').click()
    assert page.get_by_role('button',name='Toggle navigation').get_attribute('aria-expanded')=='true'
    page.keyboard.press('Escape')
    page.screenshot(path=str(output/'mobile.png'),full_page=True)
    assert not errors,errors
    print('Browser workflow and mobile overflow checks passed; no uncaught JS errors.')
    browser.close()
