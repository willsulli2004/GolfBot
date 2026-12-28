# Setting up the golf bot's container, and capturing the club's pages

These are your steps, Will. Nobody else has the club login or a way into this container.
Do them in order. Each step says what you should see before you go on.

Words in `<angle brackets>` are yours to fill in.

## 1. Make the container in Proxmox

1. In the Proxmox web page: your node, **local** storage, **CT Templates**, **Templates**. Download
   `debian-12-standard` if it is not there yet.
2. **Create CT**, top right:

   | Tab | Setting |
   |---|---|
   | General | Hostname `golfbot`. Set a root password and keep it. Leave **Unprivileged container** and **Nesting** ticked |
   | Template | `debian-12-standard` |
   | Disks | 12 GB |
   | CPU | 2 cores |
   | Memory | 2048 MB, swap 512 MB |
   | Network | IPv4: DHCP (or a fixed address if that is how you run the others) |

3. Before starting it: the container, **Options**, **Features**: tick **keyctl** as well as **nesting**.
   Docker needs both.
4. **Options**, **Start at boot**: Yes.
5. Start it and open its **Console**. Log in as `root`.
6. Find its address and write it down. It is `<LXC address>` in the rest of this page:

       hostname -I

   If it uses DHCP, give it a fixed lease in your router so the address stays.

## 2. Clock and time zone

The bot books at 5:30 AM Pacific, so this matters.

    timedatectl set-timezone America/Los_Angeles
    timedatectl

You should see `Time zone: America/Los_Angeles` and `System clock synchronized: yes`.

A container takes its clock from the Proxmox host, so `NTP service: inactive` in that output is normal.
If it says `System clock synchronized: no`, the fix is on the Proxmox host, not in here. Stop and tell
the planner.

## 3. Install Docker and git

    apt update
    apt install -y curl git ca-certificates
    curl -fsSL https://get.docker.com | sh
    docker run --rm hello-world

The last command should print `Hello from Docker!`. If it fails with a permission error, check step 1.3.

## 4. A Mosquitto user for the bot

Not used until the bot talks to Home Assistant (M4), but it is quick to do now.

1. In Home Assistant: **Settings**, **People**, **Users**, **Add user**.
2. Name `Golf Bot`, username `golfbot`, a password of your choice. Tick **Can only log in from the local
   network**. Leave **Administrator** off.

The Mosquitto add-on accepts every Home Assistant user as an MQTT login, so nothing has to be restarted.
You put this password into `.env` in step 6.

## 5. Get the code

    cd /root
    git clone https://github.com/willsulli2004/GolfBot.git
    cd GolfBot
    git fetch
    git checkout origin/m1-capture

Git says `HEAD is now at ...` and something about a "detached HEAD". That is expected.

Every command from here on is run in `/root/GolfBot`.

## 6. Write `.env`

    cp .env.example .env
    chmod 600 .env
    nano .env

Fill in:

| Line | Value |
|---|---|
| `CLUB_USERNAME` | the club login you and your dad share |
| `CLUB_PASSWORD` | its password |
| `HEADLESS` | leave at `1` |
| `CLUB_URL` | leave as it is |
| `MQTT_HOST` | the address of Home Assistant |
| `MQTT_PASSWORD` | the password from step 4 |

Save with Ctrl+O, Enter, then Ctrl+X.

`.env` stays on this container. Don't paste it or its contents anywhere, and not into a chat with Claude.
Git ignores it, so it cannot end up on GitHub.

## 7. Build

    docker compose build

This takes a few minutes the first time: it downloads Chrome. Near the end it prints two lines such as
`Chrome: Google Chrome 159...` and `Driver: ChromeDriver 159...`, and it finishes with `Image golfbot Built`.

## 8. Capture: the walk

`walk` logs in, searches, opens the first tee time listed and stops at the checkout page. It saves every
page on the way. It cannot click the buy button.

Pick a date that is already open for booking (inside the next 14 days) and still has free times.

    docker compose run --rm golfbot python -m golfbot.capture walk --date <YYYY-MM-DD> --players 4 --course Mountain

Then the same for the other course:

    docker compose run --rm golfbot python -m golfbot.capture walk --date <YYYY-MM-DD> --players 4 --course Arroyo

Each run prints a line for every page it saves, then a table of the old bot's selectors as `found` or
`MISSED`, and ends with a `Result:` line.

| Result | What it means | What to do |
|---|---|---|
| `stopped at checkout` | It got all the way. This is the goal | Go on |
| `stopped: blocked or CAPTCHA` | The site did not let the browser in | Set `HEADLESS=0` in `.env` and run the same command once more. Still blocked: stop here and tell the planner |
| `stopped: page not recognised` | The page has changed since the old bot | Fine. The page is saved. Go on to the recording |
| `stopped: '...' is not on the ... page` | One field or button has changed | Fine. The page is saved. Go on to the recording |
| `stopped: still on the login page after signing in` | The login was not accepted | Check the two login lines in `.env`. Don't retry more than twice: the site may lock the account |

A walk that reaches checkout leaves a tee time in the cart of a session that is then closed. It books
nothing. If that time looks held on the club site for a while afterwards, tell the planner how long.

Any result other than the first is still useful: the walk is built from what the old bot knew, and the
pages it saved show what has changed. Run each walk once, not over and over.

## 9. Capture: the recording

`record` logs in and then hands the browser to you. It saves every page you open, so that the pages
after the buy button get captured too. You make one real booking by hand and cancel it afterwards.

1. Start it. Note the extra `-p 6080:6080`:

       docker compose run --rm -p 6080:6080 golfbot python -m golfbot.capture record

2. On your own computer, open `http://<LXC address>:6080/vnc.html` and click **Connect**. You see the
   Chrome window that runs in the container, and your mouse and keyboard work in it. Clicks arrive a
   little late.
3. If the browser is still on the login page, sign in by hand in that window.
4. Go to the tee time booking and book one time, slowly, waiting two seconds on each page before the
   next click. That gives the tool time to save it.
   - **Before the buy click:** check that it is a time you can cancel and that the price shown is zero.
5. Go on to the confirmation page and wait there a few seconds.
6. Close the tab with the small **x** on the tab itself, at the top left. If the site opened more tabs,
   close them all. Chrome fills the whole screen there and has no window buttons at the top right. Or
   press Ctrl+C in the console instead. The tool prints the pages it saved and a `Result:` line.
7. On the club site, from your own browser, check that the booking is under your reservations. Then
   cancel it, and check that it is gone.

The recording stops by itself after 30 minutes. For longer, add `--minutes 60`.

The page on port 6080 has no password and shows a logged-in club session. It exists only while `record`
runs, and only on your home network. Don't forward that port in your router.

## 10. Check what was captured, and pack it

    docker compose run --rm golfbot python -m golfbot.capture list captures

You should see one folder for each walk and one for the recording, each with pairs of `.html` and `.png`
files and a `report.json`. A real page is tens of kilobytes or more: a tiny one probably did not load.

    docker compose run --rm golfbot python -m golfbot.capture pack captures

It prints `/app/captures/captures.zip`. On the container that file is `/root/GolfBot/captures/captures.zip`.

## 11. Get the zip to the planner

The zip holds pages with your name, your member number and possibly other members' names. It goes to
the planner and nowhere else: not on GitHub, not in an email.

1. Serve the folder for a moment:

       docker compose run --rm -p 8000:8000 golfbot python -m http.server 8000 --directory captures

2. On your own computer, open `http://<LXC address>:8000/` and click `captures.zip` to download it.
3. Back in the console, press Ctrl+C to stop serving.
4. Upload the zip in a planner session. The planner saves it in `projects/golf-bot/sources/`.

If you would rather not serve it: on the Proxmox host's shell, `pct pull <container id>
/root/GolfBot/captures/captures.zip /root/captures.zip` copies it to the host.

## If something goes wrong

- A command prints a Python error instead of a `Result:` line: copy the last twenty lines to the
  planner. Read them first and make sure the login is not in them.
- `docker compose build` fails at `chromedriver ... does not match Chrome`: Google has released a Chrome
  whose driver is not out yet. Try again the next day.
- To start over with empty captures: `rm -rf captures`.
- To remove everything: stop and delete the container in Proxmox. Nothing else on the mini PC is touched
  by any step here.
