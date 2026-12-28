"""What v1 knew about the club's pages: its selectors and its page detection.

Everything here comes from golfbot.py at the tag v1 and may be stale. The
capture tool reports which of these the live site still has; M3 rewrites this
file from the captured pages.
"""
import re
from datetime import datetime

from selenium.webdriver.common.by import By

LOGIN = "login"
MEMBER = "member"
FORM = "booking_form"
TIMES = "time_list"
OPTIONS = "options"
OFFER = "replacement_offer"
CHECKOUT = "checkout"
CONFIRMATION = "confirmation"
UNKNOWN = "unknown"

V1 = {
    "username": (By.ID, "lgUserName"),
    "password": (By.ID, "lgPassword"),
    "login_button": (By.ID, "lgLoginButton"),
    "logged_in": (By.ID, "it69"),
    "golf_menu": (By.ID, "it41"),
    "tee_time_link": (By.XPATH, "//tr[@id='it64']/td/a"),
    "booking_form": (By.CSS_SELECTOR, "form[name='preSearchForm']"),
    "players": (By.ID, "pc"),
    "date": (By.ID, "dateInput"),
    "course_boxes": (By.XPATH, "//legend[contains(text(), 'Courses')]"
                               "/following-sibling::div//input[@type='checkbox']"),
    "search_button": (By.XPATH, "/html/body/div[3]/div[2]/div[2]/ui-view/div/div/div"
                                "/div[2]/div[2]/form/div/div/div/button"),
    "results": (By.CSS_SELECTOR, "div.search-result-data"),
    "time": (By.CSS_SELECTOR, "span.time"),
    "view_button": (By.CSS_SELECTOR, "button.primary-btn"),
    "date_picker": (By.ID, "pickerDate"),
    "loading": (By.CLASS_NAME, "loading-indicator"),
    "options_modal": (By.CSS_SELECTOR, ".select-pricing-modal"),
    "add_to_cart": (By.ID, "addToCartBtn"),
    "accept_offer": (By.CSS_SELECTOR, "button[data-ng-click='ec.onYesClick()']"),
    "buy": (By.ID, "buyTeeTime"),
    "finish": (By.ID, "bottomFinishBtn"),
}

# v1's detect_current_page, in v1's order: the first selector present names the page.
MARKS = [
    ("username", LOGIN),
    ("logged_in", MEMBER),
    ("booking_form", FORM),
    ("add_to_cart", OPTIONS),
    ("results", TIMES),
    ("buy", CHECKOUT),
    ("finish", CONFIRMATION),
    ("accept_offer", OFFER),
]

# v1's course order in the form's checkboxes
COURSES = ["Mountain", "Arroyo"]

BLOCK_SIGNS = re.compile(
    r"challenge-form|challenges\.cloudflare\.com|cf-turnstile|recaptcha|hcaptcha|"
    r"access denied|attention required", re.IGNORECASE)


def describe(name):
    by, value = V1[name]
    return "%s=%s" % (by, value)


def detect(driver):
    for name, state in MARKS:
        if driver.find_elements(*V1[name]):
            return state
    return UNKNOWN


def found(driver):
    """How many elements each v1 selector matches on the page now."""
    return {name: len(driver.find_elements(*selector)) for name, selector in V1.items()}


def looks_blocked(title, html):
    return title.strip().lower().startswith("just a moment") or bool(BLOCK_SIGNS.search(html))


def site_date(iso_date):
    """2027-01-23 becomes 01/23/2027, the form v1 typed into the date field."""
    return datetime.strptime(iso_date, "%Y-%m-%d").strftime("%m/%d/%Y")
