"""Save the club's booking pages as they are today, so the bot can be built from them.

    python -m golfbot.capture walk --date 2027-01-23 --players 4 --course Mountain
    python -m golfbot.capture record
    python -m golfbot.capture list captures
    python -m golfbot.capture pack captures

walk goes from the login to the checkout page by itself and stops there.
record logs in and then leaves the browser to you, saving each page you open.
Neither ever clicks the buy button.
"""
import argparse
import json
import os
import sys
import time
import zipfile
from datetime import datetime
from pathlib import Path

from selenium.common.exceptions import WebDriverException
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import Select

from golfbot import pages

DEFAULT_URL = "https://www.redrockcountryclub.com/login.aspx"
AT_CHECKOUT = "stopped at checkout"
VIEWER_PORT = 6080

# The capture tool has no business with these, whatever page it is on.
NEVER_CLICKED = {"buy", "finish", "accept_offer"}

# Changes when the page's forms, buttons or anything with an id change or show.
FINGERPRINT = """
var text = location.href + '|' + document.title + '|';
document.querySelectorAll('[id],form,button,input,select').forEach(function (e) {
  text += e.tagName + '#' + e.id + (e.offsetParent === null ? '-' : '+') + ',';
});
var hash = 0;
for (var i = 0; i < text.length; i++) { hash = (hash * 31 + text.charCodeAt(i)) | 0; }
return location.href + '|' + hash;
"""


class Forbidden(Exception):
    pass


class Missing(Exception):
    def __init__(self, name):
        super().__init__(name)
        self.name = name


def one(driver, name):
    elements = driver.find_elements(*pages.V1[name])
    if not elements:
        raise Missing(name)
    return elements[0]


def click(driver, name):
    if name in NEVER_CLICKED:
        raise Forbidden("the capture tool never clicks '%s'" % name)
    one(driver, name).click()


class Saver:
    """Writes each page into one folder as NN_<state>.html and .png, and a report at the end."""

    def __init__(self, folder, mode):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.mode = mode
        self.started = datetime.now().isoformat(timespec="seconds")
        self.pages = []

    def save(self, driver, state):
        name = "%02d_%s" % (len(self.pages) + 1, state)
        (self.folder / (name + ".html")).write_text(driver.page_source, encoding="utf-8")
        driver.save_screenshot(str(self.folder / (name + ".png")))
        self.pages.append({"name": name, "state": state, "url": driver.current_url,
                           "title": driver.title, "found": pages.found(driver)})
        print("saved %s  %s" % (name, driver.current_url), flush=True)

    def finish(self, result):
        selectors = {name: [p["name"] for p in self.pages if p["found"][name]]
                     for name in pages.V1}
        report = {"mode": self.mode, "started": self.started, "result": result,
                  "v1_selectors": selectors, "pages": self.pages}
        (self.folder / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        return selectors


def settle(driver, timeout):
    """Wait until the page has stopped changing, and return its fingerprint."""
    end = time.monotonic() + timeout
    before = None
    while True:
        now = driver.execute_script(FINGERPRINT)
        if now == before or time.monotonic() > end:
            return now
        before = now
        time.sleep(0.3)


def arrive(driver, saver, timeout, leaving=None):
    """Wait for a page other than `leaving`, let it settle, save it, and say which it is."""
    end = time.monotonic() + timeout
    while True:
        state = pages.detect(driver)
        if state not in (pages.UNKNOWN, leaving) or time.monotonic() > end:
            break
        time.sleep(0.2)
    if state == pages.TIMES:  # the list can show before its rows do
        while not driver.find_elements(*pages.V1["time"]) and time.monotonic() < end:
            time.sleep(0.2)
    settle(driver, 3)
    state = pages.detect(driver)
    saver.save(driver, state)
    return state


def sign_in(driver, username, password):
    user_field, password_field = one(driver, "username"), one(driver, "password")
    user_field.clear()
    user_field.send_keys(username)
    password_field.clear()
    password_field.send_keys(password)
    click(driver, "login_button")


def open_booking(driver):
    """v1: hover the Golf menu, then click Make a Tee Time."""
    ActionChains(driver).move_to_element(one(driver, "golf_menu")).perform()
    link = one(driver, "tee_time_link")
    end = time.monotonic() + 3
    while not link.is_displayed() and time.monotonic() < end:
        time.sleep(0.1)
    link.click()


def search(driver, date, players, course):
    Select(one(driver, "players")).select_by_visible_text(str(players))
    boxes = driver.find_elements(*pages.V1["course_boxes"])
    wanted = pages.COURSES.index(course)
    if len(boxes) <= wanted:
        raise Missing("course_boxes")
    for index, box in enumerate(boxes):
        if box.is_selected() != (index == wanted):
            box.click()
    field = one(driver, "date")
    field.clear()
    field.send_keys(pages.site_date(date))
    field.send_keys(Keys.TAB)
    click(driver, "search_button")


def open_first_time(driver):
    one(driver, "time")
    click(driver, "view_button")


def walk(driver, saver, url, username, password, date, players, course, timeout=15):
    """Go from the login page to checkout, saving every page. Returns one line on where it stopped."""
    steps = {
        pages.LOGIN: lambda: sign_in(driver, username, password),
        pages.MEMBER: lambda: open_booking(driver),
        pages.FORM: lambda: search(driver, date, players, course),
        pages.TIMES: lambda: open_first_time(driver),
        pages.OPTIONS: lambda: click(driver, "add_to_cart"),
    }
    driver.get(url)
    state = arrive(driver, saver, timeout)
    seen = set()
    while True:
        if state == pages.CHECKOUT:
            return AT_CHECKOUT
        if state == pages.UNKNOWN:
            if pages.looks_blocked(driver.title, driver.page_source):
                return "stopped: blocked or CAPTCHA"
            return "stopped: page not recognised"
        if state not in steps:
            return "stopped: at the %s page, where a walk has nothing to do" % state
        if state in seen:
            if state == pages.LOGIN:
                return "stopped: still on the login page after signing in"
            return "stopped: back on the %s page" % state
        seen.add(state)
        try:
            steps[state]()
        except Missing as missing:
            return "stopped: '%s' (%s) is not on the %s page" % (
                missing.name, pages.describe(missing.name), state)
        state = arrive(driver, saver, timeout, leaving=state)


def record(driver, saver, url, username, password, seconds, timeout=15, poll=0.5):
    """Log in, then save every page the person at the browser opens, until it closes."""
    start = time.monotonic()
    driver.get(url)
    state = arrive(driver, saver, timeout)
    # Taken before the login is sent: afterwards the browser may already be on the next page,
    # which would then count as saved
    saved = before = driver.execute_script(FINGERPRINT)
    if state == pages.LOGIN:
        try:
            sign_in(driver, username, password)
        except Missing:
            pass  # the person signs in by hand
    while time.monotonic() - start < seconds:
        time.sleep(poll)
        try:
            handles = driver.window_handles
            if not handles:
                break
            if driver.current_window_handle != handles[-1]:
                driver.switch_to.window(handles[-1])
            now = driver.execute_script(FINGERPRINT)
            if now != saved and now == before:
                saver.save(driver, pages.detect(driver))
                saved = now
            before = now
        except WebDriverException:
            break  # the browser was closed
    else:
        return "recorded %d pages, stopped after %d s" % (len(saver.pages), seconds)
    return "recorded %d pages, browser closed" % len(saver.pages)


def list_pages(folder):
    """Every saved file under a capture folder, or under the folder that holds them all."""
    folder = Path(folder)
    return [(p.relative_to(folder).as_posix(), p.stat().st_size)
            for p in sorted(folder.rglob("*")) if p.is_file() and p.suffix != ".zip"]


def pack(folder):
    # The zip goes inside the folder, so that it lands in captures/ and never beside the code
    folder = Path(folder).resolve()
    path = folder / (folder.name + ".zip")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, _ in list_pages(folder):
            z.write(folder / name, "%s/%s" % (folder.name, name))
    return path


def print_report(saver, result, selectors):
    print()
    print("v1 selectors:")
    for name, where in selectors.items():
        print("  %-14s %-9s %s" % (name, "found" if where else "MISSED", ", ".join(where)))
    print()
    print("Folder: %s" % saver.folder)
    print("Result: %s" % result, flush=True)


def iso_date(text):
    try:
        pages.site_date(text)
    except ValueError:
        raise argparse.ArgumentTypeError("the date must be YYYY-MM-DD, like 2027-01-23")
    return text


def parse(argv):
    parser = argparse.ArgumentParser(prog="python -m golfbot.capture", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    walk_args = commands.add_parser("walk", help="go as far as checkout, saving every page")
    walk_args.add_argument("--date", required=True, type=iso_date, help="the day to play, YYYY-MM-DD")
    walk_args.add_argument("--players", required=True, type=int, choices=[1, 2, 3, 4])
    walk_args.add_argument("--course", required=True, choices=pages.COURSES)
    record_args = commands.add_parser("record", help="save every page you open in the browser")
    record_args.add_argument("--minutes", type=int, default=30,
                             help="stop by itself after this long (default 30)")
    for command in (walk_args, record_args):
        command.add_argument("--out", default="captures", help="where capture folders go")
    for name, text in (("list", "show the saved files with their sizes"),
                       ("pack", "make one zip of them")):
        commands.add_parser(name, help=text).add_argument(
            "folder", help="one capture folder, or captures for all of them")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse(argv)
    if args.command == "list":
        for name, size in list_pages(args.folder):
            print("%10d  %s" % (size, name))
        return 0
    if args.command == "pack":
        print(pack(args.folder))
        return 0

    username, password = os.environ.get("CLUB_USERNAME"), os.environ.get("CLUB_PASSWORD")
    if not username or not password:
        print("CLUB_USERNAME and CLUB_PASSWORD must be set in .env", file=sys.stderr)
        return 2
    url = os.environ.get("CLUB_URL") or DEFAULT_URL
    recording = args.command == "record"
    headless = os.environ.get("HEADLESS", "1") != "0" and not recording

    from golfbot import browser, display
    helpers = []
    if not headless:
        helpers += display.start_display()
    if recording:
        helpers += display.start_viewer(VIEWER_PORT)
        print("Watch and use the browser at http://<this machine>:%d/vnc.html" % VIEWER_PORT)
        print("Close every tab of the browser, or press Ctrl+C here, when you are done.", flush=True)

    folder = Path(args.out) / (datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + args.command)
    saver = Saver(folder, args.command)
    driver = browser.start_browser(headless=headless)
    result = "stopped: error"
    try:
        if recording:
            result = record(driver, saver, url, username, password, seconds=args.minutes * 60)
        else:
            result = walk(driver, saver, url, username, password,
                          args.date, args.players, args.course)
    except KeyboardInterrupt:
        result = "stopped by Ctrl+C after %d pages" % len(saver.pages)
    finally:
        selectors = saver.finish(result)
        try:
            driver.quit()
        except WebDriverException:
            pass
        for helper in helpers:
            helper.terminate()
    print_report(saver, result, selectors)
    return 0 if result == AT_CHECKOUT or recording else 1


if __name__ == "__main__":
    sys.exit(main())
