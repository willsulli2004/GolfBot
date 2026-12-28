"""Start Chrome the way v1 did: undetected-chromedriver and a random desktop user agent."""
import os
import random
import re
import shutil
import subprocess

DESKTOPS = [
    "Windows NT 10.0; Win64; x64",
    "Macintosh; Intel Mac OS X 10_15_7",
    "X11; Linux x86_64",
]


def parse_version(text):
    return re.search(r"\d+(\.\d+){3}", text).group(0)


def user_agent(chrome_version, rng=random):
    """A desktop Chrome user agent of the installed major version, on a random desktop."""
    major = chrome_version.split(".")[0]
    return ("Mozilla/5.0 (%s) AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/%s.0.0.0 Safari/537.36" % (rng.choice(DESKTOPS), major))


def start_browser(headless):
    import undetected_chromedriver as uc

    chrome = os.environ.get("CHROME_BIN") or shutil.which("google-chrome")
    chromedriver = os.environ.get("CHROMEDRIVER_BIN") or shutil.which("chromedriver")
    if not chrome or not chromedriver:
        raise RuntimeError("Chrome or chromedriver not found: set CHROME_BIN and CHROMEDRIVER_BIN")
    version = parse_version(subprocess.check_output([chrome, "--version"], text=True))

    options = uc.ChromeOptions()
    options.add_argument("--user-agent=" + user_agent(version))
    # undetected-chromedriver sets the window size itself: 1920x1080
    options.add_argument("--window-position=0,0")
    options.add_argument("--disable-dev-shm-usage")
    # Chrome's "save password?" prompt after the login swallows the hover that opens the Golf menu
    options.add_experimental_option("prefs", {
        "credentials_enable_service": False,
        "profile.password_manager_enabled": False,
        "profile.password_manager_leak_detection": False,
    })
    if headless:
        options.add_argument("--headless=new")
    # Chrome and the driver are the pair the image installed. Nothing is downloaded here.
    return uc.Chrome(options=options, browser_executable_path=chrome,
                     driver_executable_path=chromedriver,
                     version_main=int(version.split(".")[0]))
