"""A local stand-in for the club site, for tests only.

Its pages carry the ids, names and classes that v1 (golfbot.py at the tag v1)
looked for, and nothing from the real site: every name, number and time here
is invented. It keeps a list of every request it gets, so a test can prove
that the buy action was never asked for.

Run it by hand:  python -m tests.fakesite --port 8099 [--tour]
"""
import argparse
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

USERNAME = "fakeuser"
PASSWORD = "fakepass"

TIMES = {
    "Mountain": ["7:00 AM", "7:10 AM", "7:20 AM"],  # 10 minutes apart
    "Arroyo": ["7:04 AM", "7:12 AM"],  # 8 minutes apart
}

LOGIN = """<html><head><title>Fake Club - Sign in</title></head><body>
<h1>Member sign in</h1>{error}
<form name="loginForm" method="post" action="/login.aspx">
  <input id="lgUserName" name="user" type="text">
  <input id="lgPassword" name="pass" type="password">
  <button id="lgLoginButton" type="submit">Log in</button>
</form></body></html>"""

MEMBER = """<html><head><title>Fake Club - Members</title>
<style>#it41 .drop {{ display: none }} #it41:hover .drop {{ display: table }}</style>
</head><body>
<div id="it69">Welcome, Pat Example</div>
<div id="it41">Golf
  <table class="drop"><tbody>
    <tr id="it64"><td><a href="/teetimes">Make a Tee Time</a></td></tr>
  </tbody></table>
</div>{tour}</body></html>"""

TOUR = "<script>setTimeout(function () { location.href = '/teetimes' }, 2500)</script>"

# The nesting matches v1's absolute XPath to the search button:
# /html/body/div[3]/div[2]/div[2]/ui-view/div/div/div/div[2]/div[2]/form/div/div/div/button
FORM = """<html><head><title>Fake Club - Tee Times</title></head><body>
<div>header</div><div>nav</div>
<div><div>side</div><div><div>crumbs</div><div><ui-view><div><div><div>
  <div>Book a tee time</div>
  <div><div>Search</div><div>
    <form name="preSearchForm" method="get" action="/teetimes/search">
      <fieldset><legend>Players</legend>
        <select id="pc" name="pc">
          <option>1</option><option>2</option><option>3</option><option>4</option>
        </select>
      </fieldset>
      <fieldset><legend>Date</legend>
        <input id="dateInput" name="date" type="text" value="">
      </fieldset>
      <fieldset><legend>Courses</legend><div>
        <label><input type="checkbox" name="course" value="Mountain"> Fake CC - Mountain</label>
        <label><input type="checkbox" name="course" value="Arroyo"> Fake CC - Arroyo</label>
      </div></fieldset>
      <div><div><div><button type="submit">Search</button></div></div></div>
    </form>
  </div></div>
</div></div></div></ui-view></div></div></div>
</body></html>"""

SEARCH = """<html><head><title>Fake Club - Available times</title></head><body>
<div class="search-result-data">{rows}</div>
<script>
function view(t) {{
  var m = document.createElement('div');
  m.className = 'select-pricing-modal';
  m.innerHTML = '<h2>Choose Option(s)</h2><button id="addToCartBtn">Continue</button>';
  document.body.appendChild(m);
  document.getElementById('addToCartBtn').onclick = function () {{
    location.href = '/teetimes/checkout?time=' + encodeURIComponent(t);
  }};
}}
</script></body></html>"""

ROW = (
    '<div class="row"><span class="time">{t}</span> {course} '
    "<button class=\"primary-btn\" onclick=\"view('{t}')\">View</button></div>"
)

CHECKOUT = """<html><head><title>Fake Club - Checkout</title></head><body>
<h1>Checkout</h1><p>Total: $0.00</p>
<button id="buyTeeTime" onclick="buy()">Complete purchase</button>
<script>
function buy() {
  fetch('/teetimes/buy', {method: 'POST'}).then(function () {
    location.href = '/teetimes/confirmation';
  });
}
</script></body></html>"""

CONFIRMATION = """<html><head><title>Fake Club - Confirmation</title></head><body>
<h1>Reservation confirmed</h1><button id="bottomFinishBtn">Finish</button>
</body></html>"""

BLOCKED = """<html><head><title>Just a moment...</title></head><body>
<form id="challenge-form">Checking your browser before accessing the site.</form>
</body></html>"""

OTHER = """<html><head><title>Fake Club - News</title></head><body>
<h1>Club news</h1><p>Nothing a bot knows.</p></body></html>"""


class FakeSite:
    """`missing` names ids to leave out of every page, as if the site changed."""

    def __init__(self, port=0, missing=(), tour=False, blocked=False):
        self.missing = set(missing)
        self.tour = tour
        self.blocked = blocked
        self.requests = []  # (method, path, fields)
        site = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                site.handle(self, "GET")

            def do_POST(self):
                site.handle(self, "POST")

        self.server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        self.url = "http://127.0.0.1:%d" % self.server.server_address[1]
        self.login_url = self.url + "/login.aspx"

    def __enter__(self):
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()

    def paths(self, method=None):
        return [p for m, p, _ in self.requests if method in (None, m)]

    def handle(self, h, method):
        parts = urlsplit(h.path)
        fields = {k: v[-1] for k, v in parse_qs(parts.query).items()}
        if method == "POST":
            body = h.rfile.read(int(h.headers.get("Content-Length") or 0)).decode()
            fields.update({k: v[-1] for k, v in parse_qs(body).items()})
        path = parts.path
        self.requests.append((method, path, fields))

        if path == "/favicon.ico":
            return self.send(h, "", status=404)
        if self.blocked:
            return self.send(h, BLOCKED, status=403)
        if path == "/login.aspx" and method == "POST":
            if fields.get("user") == USERNAME and fields.get("pass") == PASSWORD:
                return self.redirect(h, "/member.aspx")
            return self.send(h, LOGIN.format(error="<p class='error'>Invalid login</p>"))
        if path == "/login.aspx":
            return self.send(h, LOGIN.format(error=""))
        if path == "/member.aspx":
            return self.send(h, MEMBER.format(tour=TOUR if self.tour else ""))
        if path == "/teetimes":
            return self.send(h, FORM)
        if path == "/teetimes/search":
            course = fields.get("course", "Mountain")
            rows = "".join(ROW.format(t=t, course=course) for t in TIMES[course])
            return self.send(h, SEARCH.format(rows=rows))
        if path == "/teetimes/checkout":
            return self.send(h, CHECKOUT)
        if path == "/teetimes/buy":
            return self.send(h, "ok")
        if path == "/teetimes/confirmation":
            return self.send(h, CONFIRMATION)
        if path == "/news":
            return self.send(h, OTHER)
        return self.send(h, "not found", status=404)

    def send(self, h, html, status=200):
        for name in self.missing:
            html = html.replace('id="%s"' % name, 'id="%s-gone"' % name)
        data = html.encode()
        h.send_response(status)
        h.send_header("Content-Type", "text/html; charset=utf-8")
        h.send_header("Content-Length", str(len(data)))
        h.end_headers()
        h.wfile.write(data)

    def redirect(self, h, to):
        h.send_response(302)
        h.send_header("Location", to)
        h.send_header("Content-Length", "0")
        h.end_headers()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=8099)
    parser.add_argument("--tour", action="store_true",
                        help="the member page moves on to the booking form by itself")
    args = parser.parse_args()
    with FakeSite(port=args.port, tour=args.tour) as site:
        print("fake site at %s" % site.login_url, flush=True)
        threading.Event().wait()


if __name__ == "__main__":
    main()
