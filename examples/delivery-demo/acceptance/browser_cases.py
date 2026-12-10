from contextlib import contextmanager
from datetime import date
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
from support import server

@contextmanager
def page_for(day):
    with server(lambda: day) as url, sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get('DEMO_BROWSER_PATH') or None)
        context = browser.new_context()
        context.tracing.start(screenshots=True, snapshots=True, sources=True)
        page = context.new_page()
        try:
            page.goto(url)
            yield page
        except Exception:
            artifacts = Path(os.environ.get('DEMO_ARTIFACTS', 'examples/delivery-demo/.artifacts'))
            artifacts.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(artifacts / 'failure.png'))
            context.tracing.stop(path=str(artifacts / 'failure-trace.zip'))
            raise
        else:
            context.tracing.stop()
        finally:
            browser.close()

def test_create_and_list():
    with page_for(date(2024, 2, 29)) as page:
        page.get_by_label('Item', exact=True).fill('Synthetic apple')
        page.get_by_role('button', name='Add item').click()
        page.get_by_role('listitem').get_by_text('Synthetic apple').wait_for()

def test_date_calendar_boundary():
    for day in (date(2024, 2, 29), date(2024, 3, 1)):
        with page_for(day) as page:
            page.get_by_text(f'Today: {day.isoformat()}').wait_for()

def test_reject_empty():
    with page_for(date(2024, 2, 29)) as page:
        page.get_by_role('button', name='Add item').click()
        page.get_by_role('status').get_by_text('Invalid item').wait_for(timeout=1500)
        assert page.get_by_role('listitem').count() == 0

def test_reject_duplicate():
    with page_for(date(2024, 2, 29)) as page:
        for _ in range(2):
            page.get_by_label('Item', exact=True).fill('Synthetic apple')
            page.get_by_role('button', name='Add item').click()
            if _ == 0:
                page.get_by_role('status').get_by_text('Item added').wait_for()
        page.get_by_role('status').get_by_text('Duplicate item').wait_for(timeout=1500)
        assert page.get_by_role('listitem').count() == 1
