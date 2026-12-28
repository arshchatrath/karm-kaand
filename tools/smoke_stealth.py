"""Drive the development stealth room in headless Edge against a running Vite server."""
import argparse

from playwright.sync_api import expect, sync_playwright

from smoke import QA, TIMEOUT_MS, VIEWPORT


def move(page, key, axis, target, *, slow=True, stop_on_suspicion=False):
    if slow:
        page.keyboard.down('Shift')
    page.keyboard.down(key)
    try:
        page.wait_for_function(
            """([axis, target, increasing, stopOnSuspicion]) => {
                const value = Number(document.querySelector('canvas').dataset[axis]);
                const arrived = increasing ? value >= target : value <= target;
                return arrived || (stopOnSuspicion && document.querySelector('meter').value >= .18);
            }""",
            arg=[axis, target, key in ('w', 'd', 'ArrowRight'), stop_on_suspicion],
            timeout=TIMEOUT_MS,
        )
    finally:
        page.keyboard.up(key)
        if slow:
            page.keyboard.up('Shift')


def check(page, url):
    folder = QA / 'stealth'
    folder.mkdir(parents=True, exist_ok=True)
    page.goto(url + '?scene=stealth-test', wait_until='domcontentloaded')
    expect(page.locator('body')).to_have_attribute('data-ready', '1')
    page.wait_for_function("document.querySelector('canvas').dataset.testZ !== undefined")
    prompt = page.locator('#door-prompt')
    objective = page.locator('#story-prompt strong')
    vignette = page.locator('.mission-vignette')
    direction = page.locator('.mission-direction')
    meter = page.locator('meter')

    move(page, 'w', 'testZ', -2.7)
    expect(prompt).to_contain_text('Hide')
    assert float(meter.get_attribute('value')) == 0
    page.screenshot(path=folder / '01-sneaking.png')
    page.keyboard.press('e')
    expect(vignette).to_be_visible()
    expect(prompt).to_contain_text('Leave hiding spot')
    page.screenshot(path=folder / '02-hidden.png')
    page.keyboard.press('e')
    expect(vignette).to_be_hidden()

    move(page, 'w', 'testZ', .06)
    expect(prompt).to_contain_text('Collect practice file')
    page.keyboard.press('e')
    expect(objective).to_have_text('Copy practice file')
    move(page, 'w', 'testZ', 4.5)
    move(page, 'ArrowRight', 'testYaw', 1.9, slow=False)
    move(page, 'w', 'testX', -1.6, stop_on_suspicion=True)
    expect(direction).to_be_visible()
    page.screenshot(path=folder / '03-noticed.png')
    expect(page.get_by_text('KAAND HO GAYA', exact=True)).to_be_visible()
    page.screenshot(path=folder / '04-caught.png')
    expect(page.get_by_text('KAAND HO GAYA', exact=True)).to_be_hidden()
    camera = page.locator('canvas')
    expect(camera).to_have_attribute('data-test-x', '-5.000')
    expect(camera).to_have_attribute('data-test-z', '0.100')
    expect(objective).to_have_text('Copy practice file')
    page.screenshot(path=folder / '05-restarted.png')

    move(page, 's', 'testZ', -4.45)
    expect(prompt).to_contain_text('Hold E')
    page.keyboard.down('e')
    try:
        page.wait_for_function("""parseFloat(document.querySelector('.mission-ring')
            .style.getPropertyValue('--hold')) >= 20""")
        page.screenshot(path=folder / '06-holding.png')
        expect(objective).to_have_text('Mission complete')
    finally:
        page.keyboard.up('e')
    page.screenshot(path=folder / '07-complete.png')
    page.reload(wait_until='domcontentloaded')
    expect(objective).to_have_text('Mission complete')
    expect(camera).to_have_attribute('data-test-z', '0.100')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('url', nargs='?', default='http://127.0.0.1:5173/')
    url = parser.parse_args().url.rstrip('/') + '/'
    problems = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            channel='msedge', headless=True, args=['--force_high_performance_gpu'])
        page = browser.new_page(viewport=VIEWPORT)
        page.set_default_timeout(TIMEOUT_MS)
        page.on('pageerror', lambda error: problems.append(str(error)))
        page.route('**/*', lambda route: route.continue_()
                   if route.request.url.startswith((url, 'data:', 'blob:')) else route.abort())
        check(page, url)
        browser.close()
    assert not problems, '\n'.join(problems)
    print('STEALTH SMOKE OK (sneak, hide, heard/seen, caught, checkpoint, hold, reload)')


if __name__ == '__main__':
    main()
