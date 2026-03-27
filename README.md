# ⛳ GolfBot — Automated Tee Time Booking Bot

A Selenium-based Python bot that automatically books tee times at Red Rock Country Club. Uses a state machine architecture to navigate the booking flow from login through confirmation.

---

## Features

- Automated login and navigation to the booking portal
- Configurable date, player count, course selection, and preferred tee times
- Smart time matching — picks the first available slot from your preferred list
- State machine design for robust, recoverable navigation
- Debug screenshots saved at key steps and on errors
- Timestamped log files for every session
- Stealth browser setup using `undetected-chromedriver` and randomized user agents

---

## Requirements

- Python 3.8+
- Google Chrome (version 136)

### Python Dependencies

```bash
pip install selenium undetected-chromedriver fake-useragent
```

---

## Configuration

All user-configurable settings are at the top of `golfbot2.py`:

| Variable | Description | Example |
|---|---|---|
| `username` | Club member username | `"USER_Name"` |
| `password` | Club member password | `"Password123"` |
| `date` | Target date (MM/DD/YYYY) | `"06/22/2025"` |
| `players` | Number of players | `"4"` |
| `course_name` | Which course to book | `"Red Rock CC - Mountain"` |
| `acceptable_times` | Ordered list of preferred tee times | See below |
| `DEBUG` | If `True`, skips final purchase clicks | `True` |

### Course Options

```python
course_name = "Red Rock CC - Mountain"   # 10-minute intervals
course_name = "Red Rock CC - Arroyo"     # 8-minute intervals
```

### Acceptable Times

List your preferred tee times in priority order. The bot selects the **first available match**:

```python
acceptable_times = [
    "6:00 AM",
    "6:10 AM",
    "6:20 AM",
    # ...
]
```

---

## Usage

```bash
python golfbot2.py
```

> **Note:** Set `DEBUG = False` when you're ready to actually book. While `DEBUG = True`, the bot will go through the entire flow but stop before clicking the final purchase/confirmation buttons.

---

## How It Works

The bot uses a **state machine** to track where it is in the booking flow and call the appropriate handler at each step:

```
READY_START
    └─> RRUNLOGGED  (login page)
            └─> RRLOGGED  (logged in, dashboard)
                    └─> BOOKING_FORM  (search form)
                            └─> TIME_SELECTION  (available tee times)
                                    └─> OPTIONS  (pricing/options modal)
                                            └─> CHECKOUT
                                                    └─> CONFIRMATION ✓
```

If a tee time adjustment is offered, the bot automatically accepts it. If the date cannot be filled on the booking form, it falls back to filling it on the time selection page.

---

## Output Files

| Directory | Contents |
|---|---|
| `logs/` | Timestamped `.log` files for each session |
| `debug_screenshots/` | PNG screenshots taken at key steps and on errors |

Log files are named by timestamp, e.g. `golf_bot_20250622_060000.log`.

---

## Project Structure

```
golfbot2.py          # Main bot script
logs/                # Auto-created on first run
debug_screenshots/   # Auto-created on first run
```

---

## Troubleshooting

**Bot stops at UNKNOWN state**
A debug screenshot is saved automatically. Check `debug_screenshots/` to see what the browser encountered.

**Date not filling on booking form**
This is handled automatically — the bot will attempt to fill the date on the time selection page instead.

**Chrome version mismatch**
The driver is pinned to Chrome 136 (`version_main=136` in `create_driver()`). Update this value if you upgrade Chrome.

**No acceptable tee times found**
The bot logs all available times. Check `logs/` to see what was on offer and update `acceptable_times` accordingly.

---

## Disclaimer

This bot is intended for personal use by club members to book their own tee times. Use responsibly and in accordance with Red Rock Country Club's terms of service.
