FROM python:3.11-slim-bookworm

# The club releases tee times at 5:30 AM Pacific, so the container lives in that zone.
ENV TZ=America/Los_Angeles \
    PYTHONUNBUFFERED=1 \
    CHROME_BIN=/usr/bin/google-chrome \
    CHROMEDRIVER_BIN=/usr/local/bin/chromedriver

# Xvfb is the screen for HEADLESS=0. x11vnc and noVNC show that screen for `capture record`.
COPY docker/install-chrome.sh /tmp/install-chrome.sh
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl unzip tzdata \
       xvfb x11vnc novnc websockify fonts-liberation \
    && ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone \
    && /tmp/install-chrome.sh \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY pytest.ini .
COPY golfbot golfbot
COPY tests tests

CMD ["python", "-m", "golfbot.capture", "--help"]
