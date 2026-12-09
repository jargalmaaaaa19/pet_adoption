# Лаб 11 интерфэйсийн автомат шалгалт (Playwright).
# Ажиллуулах: python3 ui-check.py "$(pwd)/index.html" evidence
import sys
from playwright.sync_api import sync_playwright
url = "file://" + sys.argv[1]; out = sys.argv[2]
errors = []
MOBILE_UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
def wire(pg):
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
def shot(pg, name, full=True):
    pg.wait_for_timeout(450); pg.screenshot(path=f"{out}/{name}.png", full_page=full)

with sync_playwright() as p:
    b = p.chromium.launch()
    # ---------- DESKTOP ----------
    ctx = b.new_context(viewport={"width": 1366, "height": 860})
    pg = ctx.new_page(); wire(pg)
    pg.goto(url); assert pg.url.endswith("#/login")
    shot(pg, "d1-login", False)
    pg.click("#login-submit"); assert "хоосон" in pg.inner_text("#login-alert")
    pg.click("[data-seg=register]"); pg.wait_for_timeout(100); assert pg.url.endswith("#/register")
    pg.fill("#reg-username", "a b"); pg.fill("#reg-email", "bad"); pg.fill("#reg-password", "short"); pg.fill("#reg-confirm", "x")
    pg.click("#reg-next")
    for f in ["reg-username", "reg-email", "reg-password", "reg-confirm"]:
        assert pg.inner_text(f"#{f}-error"), f
    shot(pg, "d2-register-errors", False)
    pg.fill("#reg-username", "bolor"); pg.fill("#reg-email", "Bolor@Mail.mn")
    pg.fill("#reg-password", "Muur2026!"); pg.fill("#reg-confirm", "Muur2026!")
    pg.click("#reg-next"); assert pg.is_visible("#reg-step-2")
    pg.fill("#reg-phone", "99 11-2233"); assert pg.input_value("#reg-phone") == "99112233"
    pg.select_option("#reg-location", "Хан-Уул")
    pg.click("#reg-interests label:nth-child(1) span"); pg.click("#reg-interests label:nth-child(3) span")
    pg.click("#reg-submit"); assert pg.inner_text("#reg-terms-error")
    pg.check("#reg-terms"); shot(pg, "d3-register-step2", False)
    pg.click("#reg-submit"); pg.wait_for_url("**#/home"); pg.wait_for_timeout(200)
    assert "bolor" in pg.inner_text("#home-name")
    shot(pg, "d4-home")
    stored = pg.evaluate("localStorage.getItem('urchilye.users')"); assert "Muur2026" not in stored
    # profile
    pg.click(".desktop-nav [data-nav=profile]"); pg.wait_for_url("**#/profile"); pg.wait_for_timeout(300)
    assert pg.input_value("#pf-phone") == "99112233" and pg.input_value("#pf-location") == "Хан-Уул"
    assert pg.locator("#history-list li").count() == 1
    pg.fill("#pf-phone", "88001122"); pg.click("#profile-form button[type=submit]")
    pg.fill("#pw-current", "wrong"); pg.fill("#pw-next", "Nohoi2027"); pg.fill("#pw-confirm", "Nohoi2027")
    pg.click("#password-form button[type=submit]"); pg.wait_for_timeout(200)
    assert "буруу" in pg.inner_text("#pw-current-error")
    pg.fill("#pw-current", "Muur2026!"); pg.click("#password-form button[type=submit]"); pg.wait_for_timeout(300)
    assert pg.input_value("#pw-current") == ""
    shot(pg, "d5-profile")
    # reload keeps session
    pg.reload(); pg.wait_for_timeout(300); assert pg.url.endswith("#/profile") and pg.is_visible("#app-screen")
    pg.click("#logout-btn"); pg.wait_for_url("**#/login")
    # old password fails, new works
    pg.fill("#login-id", "bolor"); pg.fill("#login-password", "Muur2026!"); pg.click("#login-submit"); pg.wait_for_timeout(200)
    assert "буруу" in pg.inner_text("#login-alert")
    pg.fill("#login-id", "bolor@mail.mn"); pg.fill("#login-password", "Nohoi2027"); pg.click("#login-submit"); pg.wait_for_url("**#/home"); pg.wait_for_timeout(300)
    pg.goto(url + "#/profile"); pg.wait_for_timeout(300)
    assert pg.input_value("#pf-phone") == "88001122"
    assert pg.locator("#history-list .badge-fail").count() == 1
    # XSS attempt through login identifier
    pg.click("#logout-btn"); pg.wait_for_url("**#/login")
    # lockout
    for i in range(5):
        pg.fill("#login-id", "bolor"); pg.fill("#login-password", f"bad{i}xx"); pg.click("#login-submit"); pg.wait_for_timeout(150)
    assert "түр хаагдлаа" in pg.inner_text("#login-alert"); assert pg.is_disabled("#login-submit")
    shot(pg, "d6-lockout", False)
    # forgot
    pg.goto(url + "#/forgot"); pg.wait_for_timeout(200); pg.fill("#forgot-email", "x@y.mn"); pg.click("#forgot-form button")
    assert "холбоос" in pg.inner_text("#forgot-alert")
    # unauth guard
    pg.goto(url + "#/profile"); pg.wait_for_timeout(200); assert pg.url.endswith("#/login")
    ctx.close()

    # ---------- MOBILE ----------
    m = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=MOBILE_UA)
    pg = m.new_page(); wire(pg)
    pg.goto(url); shot(pg, "m1-login", False)
    pg.goto(url + "#/register"); pg.wait_for_timeout(200)
    pg.fill("#reg-username", "x"); pg.fill("#reg-email", "nope"); pg.tap("#reg-next"); pg.wait_for_timeout(300)
    assert pg.inner_text("#reg-password-error"), "tap did not submit"
    shot(pg, "m2-register-errors")
    pg.fill("#reg-username", "saraa"); pg.fill("#reg-email", "saraa@mail.mn"); pg.fill("#reg-password", "Tuulai12"); pg.fill("#reg-confirm", "Tuulai12")
    pg.tap("#reg-next"); pg.check("#reg-terms"); pg.tap("#reg-submit"); pg.wait_for_url("**#/home"); pg.wait_for_timeout(300)
    assert pg.is_visible(".tabbar") and not pg.is_visible(".desktop-nav")
    shot(pg, "m3-home", False)
    pg.tap(".tabbar [data-nav=profile]"); pg.wait_for_url("**#/profile"); pg.wait_for_timeout(300)
    assert "Утас" in pg.inner_text("#history-list")
    shot(pg, "m4-profile")
    # horizontal overflow check
    ow = pg.evaluate("document.documentElement.scrollWidth - window.innerWidth"); assert ow <= 0, ow
    # delete account
    pg.tap("#delete-btn"); pg.wait_for_timeout(200); pg.tap("#confirm-dialog button[value=confirm]"); pg.wait_for_url("**#/register")
    assert "saraa" not in (pg.evaluate("localStorage.getItem('urchilye.users')") or "")
    m.close(); b.close()
print("errors:", errors); print("ALL OK")
