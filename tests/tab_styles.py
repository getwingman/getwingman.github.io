"""Exercise the mobile Survivor week menu against mocked pool data."""
import json
import sys

from playwright.sync_api import expect, sync_playwright

import mock


def test_survivor_week_picker(browser, url):
    sheet = "SURVtestsheet0000000000001"
    connection = {
        "p": "survivor",
        "key": "survivor:" + sheet,
        "sheet": sheet,
        "cfg": {"me": "Our Group", "meSet": True},
    }
    page = browser.new_page(viewport={"width": 390, "height": 850}, is_mobile=True, has_touch=True)
    page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(("file:", "data:")) else mock.handle(r))
    page.add_init_script(f"localStorage.setItem('lm_conns', {json.dumps(json.dumps([connection]))})")
    page.goto(url)

    picker = page.locator(".sv16-weekpick summary")
    picker.click()
    weeks = page.get_by_role("group", name="Pool week")
    first = weeks.get_by_role("button", name="Week 1", exact=True)
    second = weeks.get_by_role("button", name="Week 2", exact=True)
    first_bounds = first.bounding_box()
    second_bounds = second.bounding_box()
    assert first_bounds["x"] + first_bounds["width"] <= second_bounds["x"], "Adjacent week buttons overlap"

    week = first if first.get_attribute("aria-pressed") == "false" else second
    name = week.get_attribute("aria-label")
    week.click()
    expect(picker).to_contain_text(name)
    picker.click()
    expect(weeks.get_by_role("button", name=name, exact=True)).to_have_attribute("aria-pressed", "true")
    page.close()


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        test_survivor_week_picker(browser, sys.argv[1])
        browser.close()
    print("PASS mobile Survivor week menu fits its buttons and updates the selected week")
