#!/bin/sh
# Install Google Chrome (stable) and the chromedriver made for exactly that Chrome.
# Nothing is pinned by hand: a rebuild takes today's Chrome and its own driver,
# and the build fails here if the two do not match.
set -eu

curl -fsSL -o /tmp/chrome.deb https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
apt-get install -y --no-install-recommends /tmp/chrome.deb
rm /tmp/chrome.deb

version=$(google-chrome --version | grep -oE '[0-9]+(\.[0-9]+){3}')
major=${version%%.*}
base=https://storage.googleapis.com/chrome-for-testing-public

if ! curl -fsSL -o /tmp/chromedriver.zip "$base/$version/linux64/chromedriver-linux64.zip"; then
    # No driver with the same full number: take the newest one of the same major version
    version=$(curl -fsSL "https://googlechromelabs.github.io/chrome-for-testing/LATEST_RELEASE_$major")
    curl -fsSL -o /tmp/chromedriver.zip "$base/$version/linux64/chromedriver-linux64.zip"
fi
unzip -q -j /tmp/chromedriver.zip chromedriver-linux64/chromedriver -d /usr/local/bin
chmod +x /usr/local/bin/chromedriver
rm /tmp/chromedriver.zip

driver_major=$(chromedriver --version | grep -oE '[0-9]+' | head -1)
echo "Chrome: $(google-chrome --version)"
echo "Driver: $(chromedriver --version)"
[ "$driver_major" = "$major" ] || { echo "chromedriver $driver_major does not match Chrome $major" >&2; exit 1; }
