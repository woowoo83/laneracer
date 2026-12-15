"""Smoke test for Baanracer.

Start a local server in the repo root first:
    python3 -m http.server 8765
Then run:
    python3 tools/smoke_test.py [url]

Plays a short stretch of each stroke (and the start of a medley) in a headless phone-sized browser and
fails if the page throws a JavaScript error. Screenshots go to /tmp/baanracer-*.png.
"""
import sys
from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8765/index.html"
BOTH = ("()=>{const o={bubbles:true};"
        "document.getElementById('bL').dispatchEvent(new PointerEvent('pointerdown',o));"
        "document.getElementById('bR').dispatchEvent(new PointerEvent('pointerdown',o))}")


def tap(pg, sel):
    pg.dispatch_event(sel, "pointerdown")


def wait_for_start(pg):
    # The start text is 'START!' (Dutch build). Adjust if the language changes.
    for _ in range(200):
        if pg.inner_text("#count").strip() in ("START!", "GO!"):
            return
        pg.wait_for_timeout(100)
    raise SystemExit("start signal never appeared")


def race(pg, stroke):
    pg.goto(URL)
    pg.wait_for_timeout(300)
    pg.click("#pRace")                  # opening screen -> Baanracer menu
    pg.click(f"#stk button[data-s={stroke}]")
    if stroke == "im":
        assert pg.is_disabled('#dst button[data-d="50"]'), "medley must disable 50 m"
    pg.click("#start")
    wait_for_start(pg)
    tap(pg, "#bL")                      # dive / push off
    pg.wait_for_timeout(300)
    if stroke == "breast":
        tap(pg, "#bT"); pg.wait_for_timeout(400)          # one dolphin kick
        pg.evaluate(BOTH); pg.wait_for_timeout(400)       # pullout
        tap(pg, "#bT"); pg.wait_for_timeout(300)          # frog kick up
        for _ in range(8):
            pg.evaluate(BOTH); pg.wait_for_timeout(250)
            tap(pg, "#bT"); pg.wait_for_timeout(400)
    else:
        for _ in range(4):
            tap(pg, "#bT"); pg.wait_for_timeout(330)      # underwater kicks
        for i in range(12):
            if stroke in ("fly", "im"):   # medley starts with butterfly
                pg.evaluate(BOTH); pg.wait_for_timeout(280)
                tap(pg, "#bT"); pg.wait_for_timeout(280)
            else:
                tap(pg, "#bL" if i % 2 else "#bR"); pg.wait_for_timeout(250)
    pg.screenshot(path=f"/tmp/baanracer-{stroke}.png")
    return pg.inner_text("#tm"), pg.inner_text("#pl"), pg.inner_text("#rw")


def blok(pg):
    """Blokkenbad: drag a few pieces from the tray onto the board."""
    base = URL.rsplit("/", 1)[0]
    pg.goto(base + "/blok.html")
    pg.evaluate("localStorage.removeItem('blokkenbad.v1')")
    pg.reload()
    pg.wait_for_timeout(400)
    box = pg.locator("#cv").bounding_box()
    for i in range(9):
        slot = i % 3
        pg.mouse.move(box["x"] + box["width"] * (slot + .5) / 3, box["y"] + box["height"] * .85)
        pg.mouse.down()
        pg.mouse.move(box["x"] + box["width"] * (.2 + .3 * (i % 3)),
                      box["y"] + box["height"] * (.3 + .15 * (i // 3)), steps=5)
        pg.mouse.up()
        pg.wait_for_timeout(80)
    pg.screenshot(path="/tmp/baanracer-blok.png")
    return pg.inner_text("#sc"), pg.inner_text("#bs")


def duik(pg):
    """Duikbrevet: start level 1 and hold a finger deep in the pool for a while."""
    base = URL.rsplit("/", 1)[0]
    pg.goto(base + "/duik.html")
    pg.wait_for_timeout(300)
    pg.click("#goBtn")
    box = pg.locator("#cv").bounding_box()
    pg.mouse.move(box["x"] + box["width"] * .3, box["y"] + box["height"] * .9)
    pg.mouse.down()
    pg.wait_for_timeout(2500)
    pg.mouse.up()
    pg.screenshot(path="/tmp/baanracer-duik.png")
    return pg.inner_text("#cnt"), pg.inner_text("#lvT")


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 390, "height": 760})
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        for stroke in ("free", "fly", "breast", "back", "im"):
            print(stroke, *race(pg, stroke))
        print("blok", *blok(pg))
        print("duik", *duik(pg))
        b.close()
    if errors:
        print("JS errors:", *errors, sep="\n  ")
        sys.exit(1)
    print("OK")


if __name__ == "__main__":
    main()
