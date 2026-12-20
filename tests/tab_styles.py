"""Exercise the mobile Survivor week menu against mocked pool data."""
import json
import sys
from datetime import datetime
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

import mock


def survivor_page(browser, url, width):
    sheet = "SURVtestsheet0000000000001"
    connection = {
        "p": "survivor",
        "key": "survivor:" + sheet,
        "sheet": sheet,
        "cfg": {"me": "Our Group", "meSet": True},
    }
    mobile = width < 760
    page = browser.new_page(viewport={"width": width, "height": 850}, is_mobile=mobile, has_touch=mobile)
    page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(("file:", "data:")) else mock.handle(r))
    image_fixture = Path(__file__).resolve().parents[1] / "favicon-32x32.png"
    page.route("**/images/team_logos/nfl/*.png", lambda r: r.fulfill(path=image_fixture, content_type="image/png"))
    page.add_init_script(f"localStorage.setItem('lm_conns', {json.dumps(json.dumps([connection]))})")
    page.goto(url)
    return page


def test_survivor_week_picker(browser, url):
    page = survivor_page(browser, url, 390)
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


def test_survivor_layout(browser, url, width):
    page = survivor_page(browser, url, width)
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.locator("#surv .sv16-hero").wait_for()
    page.clock.set_fixed_time(datetime.fromisoformat("2026-11-06T00:30:00+00:00"))
    page.evaluate('''() => {
        const row = (who, lane, pick) => ({who, let: lane, p: [pick]});
        const game = (oppN, st, me, op, date, home, r="") => ({oppN, st, me, op, date, home, r});
        const thursday = "2026-11-05T23:00:00Z", sunday = "2026-11-08T21:00:00Z";
        document.querySelector("#every").value = "0";
        S.nflWeek = S.dispWeek = SV.week = SV.maxPick = 1;
        Object.assign(SV.cfg, {me:"Our Group", missed:"out", deadline:"Thursday 17:00 (Los Angeles)", lock:{day:"thursday", time:"17:00", zone:"America/Los_Angeles"}});
        SV.lanes = [row("Our Group","A","Ravens"), row("Our Group","B",""), row("Our Group","C","Packers"),
          row("Other Group","D","Falcons"), row("Other Group","E","Jaguars"), row("Third Group","F","Bengals")];
        SV.res[1] = {
          Ravens: game("Bengals","in",10,14,thursday,false), Bengals: game("Ravens","in",14,10,thursday,true),
          Packers: game("Falcons","post",27,20,thursday,true,"W"), Falcons: game("Packers","post",20,27,thursday,false,"L"),
          Jaguars: game("Titans","pre",0,0,sunday,true), Titans: game("Jaguars","pre",0,0,sunday,false)
        };
        svRender();
    }''')
    main = page.locator("#surv")
    expect(main.locator(".sv-wire-deadline")).to_contain_text("Pick needed · 1 entry")
    expect(main.locator(".sv-wire-deadline")).to_contain_text("Thursday 17:00")
    main.get_by_text("Available teams", exact=False).first.click()
    expect(main.locator(".sv-wire-options")).to_contain_text("Jaguars")
    assert main.locator(".mod").evaluate_all("els => els.slice(0, 5).map(el => el.dataset.m)") == ["overview", "entries", "pool", "exposure", "stand"]
    entries = main.locator('[data-m="entries"]')
    pool = main.locator('[data-m="pool"]')
    entries_box, pool_box = entries.bounding_box(), pool.bounding_box()
    if width >= 1080:
        assert entries_box["y"] == pool_box["y"] and entries_box["x"] + entries_box["width"] < pool_box["x"]
    else:
        assert entries_box["y"] + entries_box["height"] < pool_box["y"]
    expect(entries).to_contain_text("Live · Trailing")
    expect(entries).to_contain_text("10–14")
    expect(entries).to_contain_text("Advanced")
    expect(main.locator('[data-m="pool"]')).to_contain_text("1 all season")
    games = main.locator('[data-m="exposure"]')
    live_game = games.locator('[data-state="live"]').first
    expect(live_game.get_by_role("img", name="Ravens 1 pick, Bengals 1 pick")).to_be_visible()
    live_game.get_by_text("View picks").click()
    expect(live_game).to_contain_text("Our Group · Entry A")
    expect(live_game).to_contain_text("Third Group · Entry F")
    page.clock.set_fixed_time(datetime.fromisoformat("2026-11-06T01:01:00+00:00"))
    page.evaluate("svRender()")
    expect(main.locator(".sv-wire-deadline")).to_have_count(0)
    expect(entries).to_contain_text("No pick recorded")
    expect(live_game.get_by_text("Our Group · Entry A")).to_be_visible()
    field = main.locator('[data-m="stand"]')
    field.get_by_role("searchbox").fill("Jaguars")
    expect(field.get_by_text("Entry E")).to_be_visible()
    expect(field.get_by_text("Entry F")).to_have_count(0)
    page.evaluate('''() => {
        for (const [team, result] of Object.entries({Ravens:"L", Bengals:"W", Jaguars:"W", Titans:"L"})) {
            SV.res[1][team].st = "post";
            SV.res[1][team].r = result;
        }
        svRender();
    }''')
    expect(main.locator(".sv-wire-deadline")).to_contain_text("Next deadline · Week 2")
    expect(entries).to_contain_text("Missed pick")
    expect(entries).to_contain_text("Eliminated")
    expect(main.locator('[data-m="pool"]')).to_contain_text("3 all season")
    page.evaluate('''() => {
        SV.week = S.nflWeek = S.dispWeek = 2;
        SV.lanes.find(l => l.let === "C").p[1] = "Jaguars";
        SV.res[2] = {Jaguars: {st:"pre",oppN:"Titans",home:true,date:"2026-11-15T21:00:00Z"}};
        svRender();
    }''')
    history = entries.get_by_role("list", name="Teams used")
    logo = history.get_by_role("img", name="Packers · Week 1")
    expect(logo).to_be_visible()
    expect(logo.locator("img")).to_have_attribute("src", "https://sleepercdn.com/images/team_logos/nfl/gb.png")
    expect(history).not_to_contain_text("Packers")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    assert not errors, errors
    page.close()


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        test_survivor_week_picker(browser, sys.argv[1])
        for width in (390, 1440):
            test_survivor_layout(browser, sys.argv[1], width)
        browser.close()
    print("PASS mobile Survivor week menu fits its buttons and updates the selected week")
    print("PASS Survivor layout and pick states before lock, live, and after final at phone and desktop widths")
