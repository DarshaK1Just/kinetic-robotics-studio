"""Offline application smoke test. Run with Playwright and Chromium or Chrome."""
from pathlib import Path
from shutil import which
from zipfile import ZipFile
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which('chromium') or which('google-chrome'),
                                 args=['--no-sandbox', '--enable-unsafe-swiftshader'])
    page = browser.new_page(reduced_motion='reduce', viewport={'width':1440,'height':920})
    page.set_default_timeout(5000)
    errors = []
    page.on('pageerror', lambda err: errors.append(str(err)))
    page.goto((ROOT/'index.html').as_uri())
    def go(path):
        page.evaluate('(r)=>location.hash="/"+r', path)
        page.wait_for_selector('body[data-view="'+path.split('/')[0]+'"]')
    def click(k):
        page.locator('[data-ka="'+k+'"]').first.click()
    def count(n):
        assert page.locator('#ka-result-count').inner_text()==f'{n:,}'
    def fits():
        assert page.evaluate('document.body.scrollWidth <= innerWidth+1'), page.url
    count(1500)
    assert not page.locator('.ka-menu').is_visible()
    click('next')
    assert 'warehouse' in page.locator('h1').inner_text()
    click('prev')
    click('sector:Logistics')
    count(50)
    click('sectors')
    page.locator('dialog [data-ka="sector:Printing"]').click()
    count(50)
    click('filters')
    page.select_option('#ka-sector', label='All sectors')
    page.select_option('#ka-robot', label='Quadruped')
    click('apply')
    assert 0 < int(page.locator('#ka-result-count').inner_text()) < 1500
    click('clear')
    page.fill('.ka-search input', 'weld car body seams')
    count(1)
    click('save:1')
    page.reload()
    go('saved')
    count(1)
    page.click('.ka-card a')
    page.wait_for_selector('.ka-detail')
    assert 'seam tracking' in page.locator('.ka-columns').inner_text()
    page.click('.ka-back')
    page.wait_for_selector('body[data-view=saved]')
    click('save:1')
    count(0)
    go('explore')
    click('list')
    click('more')
    assert page.locator('.ka-list .ka-card').count()==36
    go('courses')
    click('lesson:0')
    page.reload()
    assert page.locator('#ka-progress').inner_text().startswith('1 / 20')
    with page.expect_download() as info:
        click('pack')
    with ZipFile(info.value.path()) as z:
        assert 'native-labs/13_gazebo_world.sdf' in z.namelist()
        assert 'reports/Robotics beyond 2032.md' in z.namelist()
        assert z.testzip() is None
    go('research/china')
    assert page.locator('.ka-profiles article').count()==11
    page.fill('#ka-research','CATL')
    assert page.locator('.ka-profiles article:visible').count()==1
    go('report')
    assert page.locator('article table').count()==3
    assert page.locator('.ka-report a').count()>=50
    go('outlook')
    assert '100,000' in page.locator('#ka-estimate').inner_text()
    for action in ['approve','release','timeout','retry','reconcile']:
        click('event:'+action)
    assert 'Receipt verified' in page.locator('#ka-log').inner_text()
    page.locator('#ka-range2').press('Home')
    assert page.locator('#ka-estimate strong').all_inner_texts()==['0']*3
    go('lab')
    assert page.locator('#ka-play').inner_text().strip()=='Play'
    page.check('#ka-block')
    page.locator('#ka-seek').press('End')
    assert page.locator('#ka-phase').inner_text()=='Transfer held'
    assert page.locator('#ka-play').is_disabled()
    page.uncheck('#ka-block')
    page.click('#ka-play')
    page.wait_for_function("Number(document.querySelector('#ka-seek').value)>670")
    page.click('#ka-reset')
    assert page.locator('#ka-seek').input_value()=='0'
    go('home')
    assert page.locator('[data-nav=home]').get_attribute('aria-current')=='page'
    page.click('.brand')
    page.wait_for_selector('.ka-hero')
    for width in (320,390,768,1024,1440):
        page.set_viewport_size({'width':width,'height':890})
        for route in ('explore','guide/1','courses','research','report','outlook','application/551','saved'):
            go(route)
            fits()
    assert not errors,errors
    print('Atlas browser checks passed, including offline downloads, persistence, motion, interlock and responsive routes.')
    browser.close()
