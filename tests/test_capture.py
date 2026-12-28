import json
import os
import signal
import threading
import zipfile

import pytest

from golfbot import capture, pages
from tests import fakesite


def walk(driver, site, folder, **changes):
    args = dict(url=site.login_url, username=fakesite.USERNAME, password=fakesite.PASSWORD,
                date="2027-01-23", players=4, course="Mountain", timeout=4)
    args.update(changes)
    saver = capture.Saver(folder, "walk")
    result = capture.walk(driver, saver, **args)
    saver.finish(result)
    return result, json.loads((folder / "report.json").read_text())


def states(report):
    return [p["state"] for p in report["pages"]]


@pytest.mark.browser
def test_walk_stops_at_checkout(driver, site, tmp_path):
    result, report = walk(driver, site, tmp_path)
    assert result == "stopped at checkout"
    assert states(report) == [pages.LOGIN, pages.MEMBER, pages.FORM, pages.TIMES,
                              pages.OPTIONS, pages.CHECKOUT]


@pytest.mark.browser
def test_walk_never_requests_the_buy_action(driver, site, tmp_path):
    walk(driver, site, tmp_path)
    assert "/teetimes/checkout" in site.paths()  # it did get as far as the buy button
    assert "/teetimes/buy" not in site.paths()
    assert "/teetimes/confirmation" not in site.paths()
    assert site.paths("POST") == ["/login.aspx"]


@pytest.mark.browser
def test_walk_saves_one_html_and_one_png_per_page(driver, site, tmp_path):
    _, report = walk(driver, site, tmp_path)
    names = sorted(p.name for p in tmp_path.iterdir())
    assert names == ["01_login.html", "01_login.png", "02_member.html", "02_member.png",
                     "03_booking_form.html", "03_booking_form.png",
                     "04_time_list.html", "04_time_list.png", "05_options.html", "05_options.png",
                     "06_checkout.html", "06_checkout.png", "report.json"]
    assert 'id="buyTeeTime"' in (tmp_path / "06_checkout.html").read_text()
    assert (tmp_path / "06_checkout.png").read_bytes().startswith(b"\x89PNG")


@pytest.mark.browser
def test_walk_searches_with_the_date_players_and_course_given(driver, site, tmp_path):
    walk(driver, site, tmp_path, date="2027-02-06", players=3, course="Arroyo")
    searches = [f for m, p, f in site.requests if p == "/teetimes/search"]
    assert searches == [{"pc": "3", "date": "02/06/2027", "course": "Arroyo"}]


@pytest.mark.browser
def test_walk_saves_the_login_page_before_typing_the_login(driver, site, tmp_path):
    walk(driver, site, tmp_path)
    html = (tmp_path / "01_login.html").read_text()
    assert fakesite.USERNAME not in html and fakesite.PASSWORD not in html
    assert fakesite.PASSWORD not in (tmp_path / "report.json").read_text()


@pytest.mark.browser
def test_walk_with_a_wrong_password_stops_at_login(driver, site, tmp_path):
    result, report = walk(driver, site, tmp_path, password="wrong")
    assert result == "stopped: still on the login page after signing in"
    assert states(report) == [pages.LOGIN, pages.LOGIN]
    assert "/teetimes" not in site.paths()


@pytest.mark.browser
def test_walk_stops_where_a_v1_selector_is_missing(driver, tmp_path):
    with fakesite.FakeSite(missing=["pc"]) as site:
        result, report = walk(driver, site, tmp_path)
        assert result == "stopped: 'players' (id=pc) is not on the booking_form page"
        assert states(report) == [pages.LOGIN, pages.MEMBER, pages.FORM]
        assert "/teetimes/search" not in site.paths()


@pytest.mark.browser
def test_walk_stops_at_a_page_it_does_not_know(driver, tmp_path):
    with fakesite.FakeSite(missing=["lgUserName"]) as site:
        result, report = walk(driver, site, tmp_path)
        assert result == "stopped: page not recognised"
        assert states(report) == [pages.UNKNOWN]
        assert (tmp_path / "01_unknown.html").exists()


@pytest.mark.browser
def test_walk_says_when_the_site_blocks_it(driver, tmp_path):
    with fakesite.FakeSite(blocked=True) as site:
        result, report = walk(driver, site, tmp_path)
        assert result == "stopped: blocked or CAPTCHA"
        assert states(report) == [pages.UNKNOWN]


@pytest.mark.browser
def test_report_says_which_v1_selectors_were_found_and_missed(driver, site, tmp_path):
    _, report = walk(driver, site, tmp_path)
    assert report["result"] == "stopped at checkout"
    assert report["v1_selectors"]["buy"] == ["06_checkout"]
    assert report["v1_selectors"]["time"] == ["04_time_list", "05_options"]
    assert report["v1_selectors"]["finish"] == []  # never reached: the walk stops before it
    assert report["pages"][3]["found"]["time"] == 3


def test_the_buy_and_finish_buttons_cannot_be_clicked():
    for name in ("buy", "finish"):
        with pytest.raises(capture.Forbidden):
            capture.click(None, name)


@pytest.mark.browser
def test_record_saves_each_page_the_browser_visits(driver, tmp_path):
    with fakesite.FakeSite(tour=True) as site:  # the member page moves on by itself
        saver = capture.Saver(tmp_path, "record")
        result = capture.record(driver, saver, url=site.login_url, username=fakesite.USERNAME,
                                password=fakesite.PASSWORD, seconds=8, timeout=4)
        saver.finish(result)
    report = json.loads((tmp_path / "report.json").read_text())
    assert states(report) == [pages.LOGIN, pages.MEMBER, pages.FORM]
    assert result == "recorded 3 pages, stopped after 8 s"
    assert (tmp_path / "03_booking_form.png").exists()


@pytest.mark.browser
def test_record_leaves_an_unknown_login_page_to_the_person(driver, tmp_path):
    with fakesite.FakeSite(missing=["lgUserName"]) as site:
        saver = capture.Saver(tmp_path, "record")
        capture.record(driver, saver, url=site.login_url, username=fakesite.USERNAME,
                       password=fakesite.PASSWORD, seconds=3, timeout=2)
        saver.finish("x")
        assert site.paths("POST") == []
    assert [p.name for p in sorted(tmp_path.glob("*.html"))] == ["01_unknown.html"]


def make_folder(tmp_path):
    folder = tmp_path / "20270109_101500_walk"
    folder.mkdir()
    (folder / "01_login.html").write_text("<html>login</html>")
    (folder / "01_login.png").write_bytes(b"\x89PNG" + b"0" * 2000)
    (folder / "report.json").write_text("{}")
    return folder


def test_pack_makes_one_zip_of_the_folder(tmp_path):
    folder = make_folder(tmp_path)
    path = capture.pack(folder)
    assert path == folder / "20270109_101500_walk.zip"  # inside, so it stays in captures/
    with zipfile.ZipFile(path) as z:
        assert sorted(z.namelist()) == ["20270109_101500_walk/01_login.html",
                                        "20270109_101500_walk/01_login.png",
                                        "20270109_101500_walk/report.json"]
        assert z.read("20270109_101500_walk/01_login.html") == b"<html>login</html>"


def test_list_gives_each_file_with_its_size(tmp_path):
    folder = make_folder(tmp_path)
    assert capture.list_pages(folder) == [("01_login.html", 18), ("01_login.png", 2004),
                                          ("report.json", 2)]


def test_command_line_pack_and_list(tmp_path, capsys):
    folder = make_folder(tmp_path)
    assert capture.main(["list", str(folder)]) == 0
    assert "01_login.png" in capsys.readouterr().out
    assert capture.main(["pack", str(folder)]) == 0
    assert str(folder / "20270109_101500_walk.zip") in capsys.readouterr().out


def test_command_line_refuses_a_date_in_v1_format(capsys):
    with pytest.raises(SystemExit):
        capture.main(["walk", "--date", "01/23/2027", "--players", "4", "--course", "Mountain"])
    assert "YYYY-MM-DD" in capsys.readouterr().err


def test_command_line_walk_needs_the_login_in_the_environment(monkeypatch, capsys):
    monkeypatch.delenv("CLUB_USERNAME", raising=False)
    monkeypatch.delenv("CLUB_PASSWORD", raising=False)
    code = capture.main(["walk", "--date", "2027-01-23", "--players", "4", "--course", "Mountain"])
    assert code == 2
    assert "CLUB_USERNAME" in capsys.readouterr().err


@pytest.mark.browser
def test_record_ends_when_the_browser_is_closed(site, tmp_path):
    from golfbot.browser import start_browser

    own = start_browser(headless=True)  # its own Chrome: this test closes it
    try:
        threading.Timer(5, os.kill, [own.browser_pid, signal.SIGTERM]).start()
        saver = capture.Saver(tmp_path, "record")
        result = capture.record(own, saver, url=site.login_url, username=fakesite.USERNAME,
                                password=fakesite.PASSWORD, seconds=30, timeout=4)
    finally:
        own.quit()
    assert result == "recorded 2 pages, browser closed"


def test_pack_of_the_captures_folder_takes_every_capture_and_no_old_zip(tmp_path):
    captures = tmp_path / "captures"
    captures.mkdir()
    folder = make_folder(captures)
    capture.pack(folder)  # leaves a zip inside the folder
    path = capture.pack(captures)
    assert path == captures / "captures.zip"
    with zipfile.ZipFile(path) as z:
        assert sorted(z.namelist()) == ["captures/20270109_101500_walk/01_login.html",
                                        "captures/20270109_101500_walk/01_login.png",
                                        "captures/20270109_101500_walk/report.json"]


def test_list_of_the_captures_folder_shows_the_files_inside_each_capture(tmp_path):
    captures = tmp_path / "captures"
    captures.mkdir()
    make_folder(captures)
    assert capture.list_pages(captures)[0] == ("20270109_101500_walk/01_login.html", 18)
