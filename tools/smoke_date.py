"""Replay the Hinge match through the start of Mission 1 on a private build."""
import argparse
import threading
from functools import partial
from pathlib import Path

from playwright.sync_api import sync_playwright

import smoke
from bake import expose_camera
from smoke_street import approach_story
from place import file_lock


def replay(page, url, choice, output, build):
    errors = []
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.set_default_timeout(65_000)
    page.route('**/*.js', expose_camera)
    page.goto(url)
    page.wait_for_selector('body[data-ready]')
    page.keyboard.press('p')
    page.click(f'[data-choice="{choice}"]')
    page.click('#story-ira-match')
    page.screenshot(path=output / 'match.jpg')
    page.click('#story-ira-meet')
    for place, reveal, stage in (('street', 'Margin', 'met'), ('rooftop', 'Sanjeevani', 'roof')):
        page.wait_for_url(f'**scene={place}**')
        dialog = page.locator('#ira-meet[open]')
        page.wait_for_selector('body[data-ready]')
        assert not dialog.count()
        approach_story(page, build, place, (4.48,-12.83) if place == 'street' else (-5.7,-4.5))
        page.keyboard.press('e')
        dialog.wait_for()
        page.wait_for_timeout(550)
        page.screenshot(path=output / f'{place}.jpg')
        first_line = dialog.locator('p').inner_text()
        page.keyboard.press('e')
        page.keyboard.press('ArrowLeft')
        assert dialog.locator('p').inner_text() == first_line
        lines = []
        for _ in range(30):
            lines.append(dialog.locator('p').inner_text())
            if dialog.locator('nav button').last.inner_text() != 'Next':
                break
            page.keyboard.press('e')
        else:
            raise AssertionError('Conversation never reached the next scene')
        assert any(reveal in line for line in lines), lines
        assert page.evaluate("JSON.parse(localStorage.getItem('karm-kaand:ira'))") == {'v': 1, 'stage': stage}
        if place == 'street':
            assert all('Sanjeevani' not in line for line in lines)
        page.keyboard.press('Enter')
    page.wait_for_url('**scene=house**')
    page.wait_for_selector('body[data-ready]')
    assert 'meet=' not in page.url
    assert page.locator('.mission-ui').count() == 1
    assert not errors, errors
    print(f'FIRST DATE OK ({choice})')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('--choice', choices=('truth', 'lie'), default='truth')
    args = parser.parse_args()
    assert (args.build / 'index.html').is_file(), 'Build the game first'
    folder = smoke.ROOT / 'qa' / ('date-' + args.choice)
    folder.mkdir(parents=True, exist_ok=True)
    handler = partial(smoke.Handler, directory=str(args.build))
    with smoke.AssetServer(('127.0.0.1', 0), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with file_lock('browser'), sync_playwright() as pw:
                browser = pw.chromium.launch(channel='msedge', headless=True, args=['--force_high_performance_gpu'])
                replay(browser.new_page(viewport=smoke.VIEWPORT),
                       f'http://127.0.0.1:{server.server_port}/?quality=cinema', args.choice, folder, args.build)
                browser.close()
        finally:
            server.shutdown()
