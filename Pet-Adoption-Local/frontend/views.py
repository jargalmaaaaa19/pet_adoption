from datetime import datetime, timedelta, timezone
from html import escape
from urllib.parse import urlencode

from backend.database import KINDS, SPECIES, STATUS


def h(value):
    return escape(str(value if value is not None else ""), quote=True)


def option_set(values, current="", empty=None):
    placeholder = f'<option value="">{h(empty)}</option>' if empty else ""
    return placeholder + "".join(
        f'<option value="{h(key)}"{" selected" if key == current else ""}>{h(label)}</option>'
        for key, label in values.items()
    )


def input_field(label, name, value="", kind="text", attrs=""):
    return f'<label class="field">{h(label)}<input name="{name}" type="{kind}" value="{h(value)}" {attrs}></label>'


def form(action, csrf, inner, attrs=""):
    return f'<form method="post" action="{action}" {attrs}><input type="hidden" name="_csrf" value="{h(csrf)}">{inner}</form>'


def button(label, style=""):
    return f'<button class="btn {style or "btn-primary"}" type="submit">{h(label)}</button>'


def nav_link(path, label, active, extra=""):
    current = ' aria-current="page"' if active == path else ""
    css = f' class="{extra}"' if extra else ""
    return f'<a href="{h(path)}"{css}{current}>{h(label)}</a>'


def layout(title, body, user=None, csrf="", message="", active="/"):
    auth = active in {"/login", "/register"}
    nav = ""
    if not auth:
        nav = nav_link("/", "Нүүр", active)
        nav += nav_link("/pets", "Бүх зар", active)
        nav += nav_link("/adopt", "Үрчлүүлэх", active)
        nav += nav_link("/lost", "Алга болсон", active)
        nav += nav_link("/found", "Олдсон", active)
        current = ' aria-current="page"' if active == "/favorites" else ""
        nav += f'<a href="/favorites"{current}>Таалагдсан амьтад <span class="favorite-count" data-favorite-count hidden></span></a>'
    if user:
        unread = user["unread_count"] if "unread_count" in user.keys() else 0
        badge = (f'<span class="notification-count" aria-label="{unread} уншаагүй мэдэгдэл">{unread}</span>'
                 if unread else "")
        notification_current = ' aria-current="page"' if active == "/notifications" else ""
        nav += f'<a href="/notifications"{notification_current}>Мэдэгдэл{badge}</a>'
        nav += nav_link("/desk", "Ажлын хэсэг", active)
        account = nav_link("/profile", "Профайл", active)
        account += nav_link("/profile/logins", "Нэвтрэлтийн түүх", active)
        if user["role"] == "admin":
            account += nav_link("/admin", "Модерац", active)
            account += nav_link("/admin/requests", "Хүсэлтийн хяналт", active)
            account += nav_link("/admin/logins", "Бүх нэвтрэлт", active)
        account += form("/logout", csrf, button("Гарах", "ghost"), 'class="inline"')
        actions = nav_link("/new", "+ Зар нэмэх", active, "btn btn-primary")
        actions += f'<details class="account"><summary>Профайл</summary><div class="account-links">{account}</div></details>'
    else:
        actions = "" if auth else (
            nav_link("/login", "Нэвтрэх", active, "btn ghost")
            + nav_link("/register", "Бүртгүүлэх", active, "btn btn-primary")
        )
    alert = f'<p class="notice" role="status">{h(message)}</p>' if message else ""
    menu_toggle = '<button type="button" class="btn ghost menu-toggle" aria-expanded="false" aria-controls="header-menu" hidden>Цэс</button>' if not auth else ""
    action_group = f'<div class="header-actions">{actions}</div>' if actions else ""
    auth_return = '<a class="btn ghost auth-return" href="/pets">← Зар үзэх</a>' if auth else ""
    header_menu = "" if auth else f'<div class="header-menu" id="header-menu"><nav aria-label="Үндсэн цэс">{nav}</nav>{action_group}</div>'
    return f"""<!doctype html><html lang="mn"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{h(title)} · Үрчилье</title><meta name="csrf-token" content="{h(csrf)}"><link rel="icon" href="/pets.svg" type="image/svg+xml"><link rel="stylesheet" href="/site.css"><script src="/site.js" defer></script></head>
<body class="site" data-user-id="{user['id'] if user else ''}"><a class="skip" href="#main">Үндсэн хэсэг рүү алгасах</a>
<header class="site-header"><div class="header-inner{ ' header-auth' if auth else '' }">
<a class="wordmark" href="/"><span class="brand-mark" aria-hidden="true"><svg viewBox="0 0 24 24"><circle cx="7" cy="8" r="2"/><circle cx="12" cy="6" r="2"/><circle cx="17" cy="8" r="2"/><circle cx="5" cy="12" r="1.7"/><path d="M12 11c-2.7 0-5.5 2.8-5.5 5.2 0 2.1 2.2 2.8 5.5 1.3 3.3 1.5 5.5.8 5.5-1.3C17.5 13.8 14.7 11 12 11Z"/></svg></span>Үрчилье</a>
{auth_return}{menu_toggle}{header_menu}</div></header>
<main class="content" id="main" tabindex="-1"><p class="notice error favorite-sync-status" data-favorite-sync-status role="status" hidden></p>
<div class="favorite-toast" data-favorite-feedback role="status" aria-live="polite" hidden>
<span data-favorite-message></span><button class="btn ghost" type="button" data-favorite-undo hidden>Буцаах</button></div>
{alert}{body}</main>
<footer class="site-footer"><div class="footer-brand"><strong>Үрчилье</strong><span>Үрчлүүлэх, төөрсөн болон олдсон амьтдын зарын платформ.</span></div>
<nav aria-label="Нэмэлт мэдээлэл">{nav_link("/about", "Бидний тухай", active)}{nav_link("/faq", "Түгээмэл асуулт", active)}
{nav_link("/adopt", "Үрчлүүлэх", active)}{nav_link("/lost", "Алга болсон", active)}{nav_link("/found", "Олдсон", active)}</nav></footer></body></html>"""


def auth_view(mode, csrf, error="", submitted=None):
    submitted = submitted or {}
    register = mode == "register"
    title = "Бүртгэл үүсгэх" if register else "Тавтай морил"
    if register:
        fields = input_field("Таны нэр", "name", submitted.get("name", "")[:80], attrs="required maxlength=80 autocomplete=name")
        fields += input_field("Хэрэглэгчийн нэр", "username", submitted.get("username", "")[:32], attrs="required minlength=3 maxlength=32 autocomplete=username")
        fields += input_field("Имэйл", "email", submitted.get("email", "")[:128], "email", "required maxlength=128 autocomplete=email")
        fields += ('<div class="password-field">' +
                   input_field("Нууц үг", "password", kind="password",
                               attrs='id="register-password" required minlength=10 maxlength=128 autocomplete=new-password') +
                   '<button type="button" class="btn ghost reveal-password" aria-controls="register-password" aria-pressed="false">Харах</button></div>')
        fields += '<p class="form-hint">Нууц үг дор хаяж 10 тэмдэгт байна. Том, жижиг үсэг, тоо, тэмдэг хольж хэрэглээрэй.</p>'
        fields += '<p class="password-strength" data-password-strength role="status"></p>'
        fields += ('<div class="password-field">' +
                   input_field("Нууц үгээ давтах", "confirm", kind="password",
                               attrs='id="register-confirm" required minlength=10 maxlength=128 autocomplete=new-password') +
                   '<button type="button" class="btn ghost reveal-password" aria-controls="register-confirm" aria-pressed="false">Харах</button></div>')
    else:
        fields = input_field("Хэрэглэгчийн нэр эсвэл имэйл", "identity", submitted.get("identity", "")[:128], attrs="required maxlength=128 autocomplete=username")
        fields += ('<div class="password-field"><label class="field">Нууц үг'
                   '<input id="login-password" name="password" type="password" required maxlength="128" autocomplete="current-password"></label>'
                   '<button type="button" class="btn ghost reveal-password" aria-controls="login-password" aria-pressed="false">Харах</button></div>')
        checked = " checked" if submitted.get("remember") == "1" else ""
        fields += f'<label class="check"><input type="checkbox" name="remember" value="1"{checked}><span>Энэ төхөөрөмж дээр намайг сана</span></label>'
    warning = f'<p class="notice error" role="alert">{h(error)}</p>' if error else ""
    tabs = nav_link("/login", "Нэвтрэх", "/" + mode, "segmented-item")
    tabs += nav_link("/register", "Бүртгүүлэх", "/" + mode, "segmented-item")
    return f"""<div class="auth-layout">
<section class="auth-panel"><nav class="segmented" aria-label="Бүртгэлийн цэс">{tabs}</nav>
<h1 class="view-title">{title}</h1>{warning}
{form('/' + mode, csrf, fields + button('Бүртгүүлэх' if register else 'Нэвтрэх', 'btn-primary btn-block'))}</section>
<aside class="auth-story"><img src="/pets.svg" width="280" height="187" alt="">
<p class="auth-story-title">Амьтан бүрт гэр хэрэгтэй.</p>
<p>Зарлалаа нийтэлж, үрчлүүлэх хүсэлтүүдээ нэг дор удирдаарай.</p></aside></div>"""


def photo(listing):
    if listing["has_photo"]:
        src = f'/photo/{listing["id"]}'
    elif listing["demo_photo"]:
        src = f'/demo-photos/{listing["demo_photo"]}'
    else:
        label = SPECIES[listing["species"]]
        return f'<div class="pet-placeholder" role="img" aria-label="{h(label)}">{h(label)}</div>'
    return f'<img loading="lazy" decoding="async" class="pet-photo" src="{h(src)}" alt="{h(listing["title"])}">'


def facts(listing):
    age = f' · {listing["age"]} настай' if listing["age"] is not None else ""
    breed = f' · {h(listing["breed"])}' if listing["breed"] else ""
    return f'{h(SPECIES[listing["species"]])}{breed}{age} · {h(listing["location"])}'


def detail_facts(listing):
    icons = {
        "species": '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="7" cy="8" r="2"/><circle cx="12" cy="6" r="2"/><circle cx="17" cy="8" r="2"/><path d="M12 11c-2.7 0-5.5 2.8-5.5 5.2 0 2.1 2.2 2.8 5.5 1.3 3.3 1.5 5.5.8 5.5-1.3C17.5 13.8 14.7 11 12 11Z"/></svg>',
        "breed": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 13 11 22l-9-9V2h11l7 7a3 3 0 0 1 0 4Z"/><circle cx="7" cy="7" r="1"/></svg>',
        "age": '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
        "location": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.5"/></svg>',
        "date": '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18"/></svg>',
    }
    values = [
        ("species", "Төрөл", SPECIES[listing["species"]]),
        ("breed", "Үүлдэр", listing["breed"] or "Тодорхойгүй"),
        ("age", "Нас", f'{listing["age"]} настай' if listing["age"] is not None else "Тодорхойгүй"),
        ("location", "Байршил", listing["location"]),
    ]
    if listing["event_date"]:
        label = "Алга болсон өдөр" if listing["kind"] == "lost" else "Олдсон өдөр"
        values.append(("date", label, listing["event_date"]))
    items = "".join(
        f'<div class="detail-fact"><dt>{icons[key]}<span>{h(label)}</span></dt><dd>{h(value)}</dd></div>'
        for key, label, value in values
    )
    return f'<dl class="detail-facts">{items}</dl>'


def favorite_button(row):
    return (f'<button class="favorite-toggle" type="button" data-favorite-toggle '
            f'data-listing-id="{row["id"]}" data-listing-title="{h(row["title"])}" aria-pressed="false" '
            f'aria-label="{h(row["title"])} зарыг дуртайд хадгалах">'
            '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1.1-1.1a5.5 5.5 0 0 0-7.8 7.8l1.1 1.1L12 21l7.8-7.5 1.1-1.1a5.5 5.5 0 0 0-.1-7.8Z"/></svg>'
            '<span class="sr-only">Дуртайд хадгалах</span></button>')


def listing_card(row, removable=False, return_to="/pets"):
    identity = f' data-favorite-id="{row["id"]}"' if removable else ""
    detail_url = f'/listing/{row["id"]}?{urlencode({"next": return_to})}'
    link = (f'<a class="listing-link" data-listing-link data-return-target="{h(return_to)}" href="{h(detail_url)}" '
            f'aria-label="{h(row["title"])} зарлалыг үзэх">Зар үзэх <span aria-hidden="true">→</span></a>')
    if removable:
        link = (f'<div class="favorite-actions">{link}<button class="btn ghost" type="button" data-remove-favorite '
                f'aria-label="{h(row["title"])} зарыг хадгалснаас хасах">Хасах</button></div>')
    favorite = "" if removable else favorite_button(row)
    demo = '<span class="tag demo-tag">Жишээ зар</span>' if row["owner_id"] is None else ""
    badges = (f'<div class="listing-badges"><span class="tag kind-tag" data-kind="{row["kind"]}">{h(KINDS[row["kind"]])}</span>'
              f'{demo}</div>')
    return (f'<article class="listing"{identity}>{favorite}{photo(row)}<div class="listing-info">{badges}'
            f'<h3>{h(row["title"])}</h3><p>{facts(row)}</p>'
            f'{link}</div></article>')


def favorites():
    return """<section class="favorites" aria-labelledby="favorites-title" data-favorites>
<header class="favorites-heading"><h1 id="favorites-title" tabindex="-1">Таалагдсан амьтад</h1></header>
<p class="notice" data-favorites-message role="status" hidden></p>
<div class="favorites-empty" data-favorites-empty hidden>
<img src="/pets.svg" width="160" height="107" alt="">
<h2>Одоогоор хадгалсан амьтан алга</h2>
<p>Таалагдсан зарын зүрхийг сонгоод эндээс дахин үзээрэй.</p>
<a class="btn btn-primary" href="/pets">Зар үзэх</a></div>
<div class="grid" data-favorite-cards></div>
<noscript><p class="notice">Хадгалсан амьтдаа үзэхийн тулд JavaScript-ийг асаана уу.</p></noscript>
</section>"""


def about_page():
    return """<section class="panel content-page"><span class="tag">Үрчилье</span>
<h1>Амьтан бүрт гэр олоход тусалъя</h1>
<p>Үрчилье нь үрчлүүлэх, алга болсон, олдсон амьтдын зарлалыг нэг дороос үзэж,
эзэн болон үрчлэгчийг холбох орон нутгийн платформ юм.</p>
<h2>Хэрхэн ажилладаг вэ?</h2>
<ol class="steps">
<li><strong>Хайж үзэх</strong><span>Амьтны төрөл, байршил болон бусад шүүлтүүрээр заруудаас сонгоно.</span></li>
<li><strong>Танилцах</strong><span>Зарын мэдээллийг нягталж, эзэмшигчийн зөвшөөрсөн холбоо барих мэдээллийг ашиглана.</span></li>
<li><strong>Хүсэлт илгээх</strong><span>Үрчлүүлэх зар дээр нэвтэрч хүсэлт илгээгээд, явцыг ажлын хэсгээсээ хянана.</span></li>
</ol><a class="btn btn-primary" href="/">Зар үзэх</a></section>"""


def faq_page():
    questions = (
        ("Үрчлүүлэх хүсэлтээ яаж илгээх вэ?",
         "Нэвтэрч, үрчлүүлэх зарын дэлгэрэнгүйг нээгээд хүсэлтийн маягтыг илгээнэ. Хариуг ажлын хэсгийн мэдэгдэл болон хүсэлтийн төлөвөөс харна."),
        ("Хүсэлтээ засаж эсвэл буцааж болох уу?",
         "Зөвхөн зар нээлттэй, хүсэлт хүлээгдэж байгаа үед илгээсэн зурвасаа засах эсвэл хүсэлтээ буцааж болно."),
        ("Зарлалын эзэнтэй яаж холбогдох вэ?",
         "Эзэмшигч зар дээрээ нийтэд харуулахыг зөвшөөрсөн холбоо барих мэдээлэл оруулсан бол дэлгэрэнгүй хэсэгт харагдана. Үрчлүүлэх хүсэлт нь мөн платформоор дамжин очно."),
        ("Алга болсон, олдсон амьтны мэдээлэл яаж оруулах вэ?",
         "Нэвтэрч “Зар нэмэх”-ийг сонгоод зарын төрлөө тохируулна. Алга болсон зарлалд огноо шаардлагатай."),
        ("Нууц үгээ мартсан бол яах вэ?",
         "Имэйлээр аюулгүй сэргээх үйлчилгээ тохируулагдаагүй тул хуурамч сэргээх холбоос үзүүлэхгүй. Нэвтэрсэн үедээ профайлаас нууц үгээ сольж болно; нэвтэрч чадахгүй бол админтай өөр сувгаар холбогдоно уу."),
    )
    items = "".join(f'<details class="faq-item"><summary>{h(question)}</summary><p>{h(answer)}</p></details>'
                    for question, answer in questions)
    return f'<section class="panel content-page"><span class="tag">Тусламж</span><h1>Түгээмэл асуулт</h1>{items}</section>'


def notifications(rows, csrf):
    local_zone = timezone(timedelta(hours=8))
    items = []
    for row in rows:
        when = datetime.fromtimestamp(row["created_at"], local_zone).strftime("%Y-%m-%d %H:%M")
        status = "Уншаагүй" if row["read_at"] is None else "Уншсан"
        item_class = "notification-item unread" if row["read_at"] is None else "notification-item"
        action = form(f'/notifications/{row["id"]}/open', csrf,
                      button("Дэлгэрэнгүй", "ghost"), 'class="inline"')
        items.append(f'<li class="{item_class}"><div><p>{h(row["message"])}</p>'
                     f'<small>{when} · {status}</small></div>{action}</li>')
    controls = (form("/notifications/read-all", csrf, button("Бүгдийг уншсан гэж тэмдэглэх", "ghost"),
                     'class="inline"') if any(row["read_at"] is None for row in rows) else "")
    content = "".join(items) or '<li class="empty">Одоогоор мэдэгдэл алга.</li>'
    return f'<section class="panel content-page"><header class="favorites-heading"><h1>Мэдэгдэл</h1>{controls}</header><ul class="entries notification-list">{content}</ul></section>'


def featured_deck(listings):
    if not listings:
        return ""
    cards = []
    for index, row in enumerate(listings):
        hidden = " hidden" if index else ""
        demo = '<span class="tag demo-tag">Жишээ зар</span>' if row["owner_id"] is None else ""
        cards.append(f'''<article class="pet-deck-card" data-pet-id="{row["id"]}"{hidden}>
<div class="pet-deck-photo">{photo(row)}
<span class="pet-deck-swipe pet-deck-swipe-left" aria-hidden="true">Дараах</span>
<span class="pet-deck-swipe pet-deck-swipe-right" aria-hidden="true">Хадгалах</span></div>
<div class="pet-deck-info"><div class="pet-deck-badges"><span class="tag kind-tag" data-kind="{row["kind"]}">{h(KINDS[row["kind"]])}</span>{demo}</div><h3>{h(row["title"])}</h3>
<p>{facts(row)}</p><a data-listing-link data-return-target="/" href="/listing/{row["id"]}?{urlencode({"next": "/"})}">Зар үзэх <span aria-hidden="true">→</span></a></div>
</article>''')
    return f'''<section class="pet-deck" aria-labelledby="featured-title" tabindex="0" aria-keyshortcuts="ArrowLeft ArrowRight Z">
<div class="pet-deck-copy">
<h2 id="featured-title">Гэр хайж буй амьтад</h2>
<p class="pet-deck-instructions" hidden>Зүүн тийш шударч алгасна. Баруун тийш шударч хадгална.</p>
</div>
<div class="pet-deck-play">
<div class="pet-deck-stack">{"".join(cards)}</div>
<div class="pet-deck-controls" hidden>
<button class="btn ghost deck-action" type="button" data-deck-undo aria-label="Буцаах" title="Буцаах" disabled>
<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 14 4 9l5-5M4 9h9a7 7 0 0 1 0 14h-2"/></svg></button>
<button class="btn ghost deck-action" type="button" data-deck-next aria-label="Алгасах" title="Алгасах">
<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18"/></svg></button>
<span class="pet-deck-progress" aria-live="polite">1 / {len(listings)}</span>
<button class="btn btn-primary deck-action" type="button" data-deck-save aria-label="Хадгалах" title="Хадгалах">
<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1.1-1.1a5.5 5.5 0 0 0-7.8 7.8l1.1 1.1L12 21l7.8-7.5 1.1-1.1a5.5 5.5 0 0 0-.1-7.8Z"/></svg></button>
<button class="btn ghost deck-action deck-restart" type="button" data-deck-restart aria-label="Дахин эхлүүлэх" title="Дахин эхлүүлэх" hidden>
<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 7v5h-5M4 17v-5h5"/><path d="M5.6 9a7 7 0 0 1 11.6-2L20 12M4 12l2.8 5a7 7 0 0 0 11.6-2"/></svg></button>
</div>
<p class="deck-finished" data-deck-finished hidden>Бүх амьтантай танилцлаа. Дахин эхлүүлэх эсвэл дуртай заруудаа үзээрэй.</p>
<details class="pet-deck-settings"><summary>Хөдөлгөөний тохиргоо</summary>
<label class="pet-deck-motion"><input type="checkbox" data-deck-motion> Картын хөдөлгөөн</label>
<p>Төхөөрөмжийн хөдөлгөөний тохиргоог дагаж, хүсвэл энд өөрчилнө.</p></details>
<a class="btn ghost pet-deck-favorites" href="/favorites">Таалагдсан амьтад <span class="favorite-count" data-favorite-count hidden></span></a>
<p class="sr-only" role="status" data-deck-status></p>
</div>
</section>'''


def quick_search(species="", location="", action="/pets", query="", home=False):
    class_name = "quick-search home-search" if home else "quick-search"
    return f"""<form class="{class_name}" action="{h(action)}" method="get" aria-label="Амьтан хайх">
{input_field('Нэрээр хайх', 'q', query, attrs='maxlength="80" placeholder="Жишээ нь: Хасар"')}
<label class="field">Амьтны төрөл<select name="species">{option_set(SPECIES, species, 'Бүгд')}</select></label>
{input_field('Байршил', 'location', location, attrs='maxlength="60" placeholder="Хот, дүүрэг"')}
<button class="btn btn-primary" type="submit">Хайх</button>
</form>"""


def homepage(preview, featured, open_count):
    preview_first = preview[0]["id"] if preview else None
    featured_first = featured[0]["id"] if featured else None
    hero_pet = next((row for row in (*featured, *preview)
                     if row["id"] not in (preview_first, featured_first)), None)
    if hero_pet is None:
        hero_pet = next((row for row in (*featured, *preview)
                         if row["id"] != featured_first), None)
    if hero_pet is None:
        hero_pet = featured[0] if featured else (preview[0] if preview else None)
    hero_media = (f'<figure class="hero-visual">{photo(hero_pet)}<figcaption>{h(hero_pet["title"])} · '
                  f'{h(KINDS[hero_pet["kind"]])}{" · Жишээ зар" if hero_pet["owner_id"] is None else ""}</figcaption></figure>'
                  if hero_pet else '<img src="/pets.svg" width="280" height="187" alt="">')
    cards = "".join(listing_card(row, return_to="/") for row in preview)
    return f"""<section class="hero home-hero"><div><span class="hero-eyebrow">Үрчилье · Шинэ найз тань энд байна</span>
    <h1>Шинэ найзаа олоорой</h1>
    <p>Үрчлүүлэх, төөрсөн, олдсон амьтдын зар нэг дор.</p>
<a class="btn hero-link" href="/adopt">Үрчлүүлэх амьтад</a></div>{hero_media}</section>
{quick_search(home=True)}
<nav class="home-shortcuts" aria-label="Зарлалын ангилал">
<a href="/pets">Бүх зар <span>{open_count}</span></a>
<a href="/adopt">Үрчлүүлэх</a><a href="/lost">Алга болсон</a><a href="/found">Олдсон</a>
<a href="/new">Зар нэмэх</a></nav>
{featured_deck(featured)}
<section class="home-preview" aria-labelledby="preview-title"><header class="section-heading">
<div><span class="tag">Сонгомол зарууд</span><h2 id="preview-title">Шинэ найзуудаа танилцаарай</h2></div>
<a class="btn ghost" href="/pets">Бүх зарыг үзэх</a></header>
<div class="grid">{cards or '<p class="empty">Одоогоор нээлттэй зар алга.</p>'}</div></section>
<section class="adoption-steps" aria-labelledby="steps-title"><h2 id="steps-title">Үрчлэлтийн гурван алхам</h2>
<ol class="steps"><li><strong>Хайх</strong><span>Төрөл, нас, байршлаар сонгоно.</span></li>
<li><strong>Танилцах</strong><span>Зарын дэлгэрэнгүйг нягтална.</span></li>
<li><strong>Хүсэлт илгээх</strong><span>Эзэнтэй тохиролцож, явцаа хянана.</span></li></ol></section>"""


def catalog(listings, filters, page, total_pages, total_listings, route="/pets", error=""):
    heading = {"/adopt": "Үрчлүүлэх амьтад", "/lost": "Алга болсон амьтад",
               "/found": "Олдсон амьтад"}.get(route, "Амьтдын зар")
    intro = {
        "/adopt": "Шинэ гэр бүл хайж буй амьтад. Дэлгэрэнгүйтэй танилцаад эзэнд хүсэлт илгээнэ үү.",
        "/lost": "Алга болсон амьтны зарууд. Байршил, огноо болон тайлбарыг шүүж хайгаарай.",
        "/found": "Олдсон амьтны зарууд. Эзнийг нь олоход мэдээллийг нь нягтлаарай.",
    }.get(route, "Нээлттэй заруудыг төрөл, нэр, үүлдэр, нас, байршлаар хайж болно.")
    base = {key: value for key, value in filters.items()
            if value and key != "page" and not (key == "kind" and route in ("/adopt", "/lost", "/found"))}
    return_filters = dict(base)
    if page > 1:
        return_filters["page"] = page
    return_to = route + (("?" + urlencode(return_filters)) if return_filters else "")
    cards = "".join(listing_card(row, return_to=return_to) for row in listings)
    if not cards:
        cards = ('<div class="empty"><h3>Тохирох зар олдсонгүй</h3><p>Хайлтын үгээ өөрчлөх, эсвэл цөөн шүүлтүүрээр дахин хайж үзээрэй.</p>'
                 '<a class="btn ghost" href="/pets">Бүх зар харах</a></div>')

    kinds = {"": "Бүгд", **KINDS}
    category_links = []
    for kind, label in kinds.items():
        target = { "": "/pets", "adopt": "/adopt", "lost": "/lost", "found": "/found" }[kind]
        query = {key: value for key, value in base.items() if key != "kind"}
        if kind not in ("lost", "found"):
            query.pop("date_from", None)
            query.pop("date_to", None)
        href = target + (("?" + urlencode(query)) if query else "")
        current = (kind == filters["kind"] if kind else route == "/pets" and not filters["kind"])
        current_attr = ' aria-current="page"' if current else ""
        category_links.append(f'<a class="category" href="{h(href)}"{current_attr}>{h(label)}</a>')

    chips = []
    labels = {"q": "Нэр", "kind": "Төрөл", "species": "Амьтан", "breed": "Үүлдэр",
              "location": "Байршил", "min_age": "Доод нас", "max_age": "Дээд нас",
              "date_from": "Эхлэх өдөр", "date_to": "Дуусах өдөр"}
    for key, label in labels.items():
        if key == "kind" and route in ("/adopt", "/lost", "/found"):
            continue
        value = filters.get(key, "")
        if not value:
            continue
        remaining = {name: item for name, item in base.items() if name not in (key, "page")}
        clear_route = "/pets" if key == "kind" else route
        href = clear_route + (("?" + urlencode(remaining)) if remaining else "")
        display = KINDS.get(value, SPECIES.get(value, value))
        chips.append(f'<a class="filter-chip" href="{h(href)}">{h(label)}: {h(display)} <span aria-label="Шүүлтүүр арилгах">×</span></a>')

    page_links = []
    if total_pages > 1:
        if page > 1:
            page_links.append(f'<a class="btn ghost" rel="prev" href="{h(route + "?" + urlencode(dict(base, page=page - 1)))}#results">Өмнөх</a>')
        visible_pages = sorted({1, total_pages, *range(max(1, page - 2), min(total_pages, page + 2) + 1)})
        previous = 0
        for number in visible_pages:
            if previous and number > previous + 1:
                page_links.append('<span class="pager-ellipsis" aria-hidden="true">…</span>')
            href = route + "?" + urlencode(dict(base, page=number)) + "#results"
            if number == page:
                page_links.append(f'<span class="pager-current" aria-current="page" aria-label="Одоогийн хуудас {number}">{number}</span>')
            else:
                page_links.append(f'<a href="{h(href)}" aria-label="{number}-р хуудас">{number}</a>')
            previous = number
        if page < total_pages:
            page_links.append(f'<a class="btn ghost" rel="next" href="{h(route + "?" + urlencode(dict(base, page=page + 1)))}#results">Дараах</a>')
    pagination = f'<nav class="pager" aria-label="Зарлалын хуудсууд">{" ".join(page_links)}</nav>' if page_links else ""
    active_chips = f'<div class="active-filters" aria-label="Идэвхтэй шүүлтүүрүүд">{" ".join(chips)}</div>' if chips else ""
    breed_value = filters.get("breed", "")
    advanced_open = " open" if any(filters[key] for key in
                                   ("breed", "min_age", "max_age", "date_from", "date_to")) else ""
    filter_error = f'<p class="notice error filter-error" role="alert">{h(error)}</p>' if error else ""
    sort_options = {"new": "Шинэ нь эхэнд", "old": "Хуучин нь эхэнд", "young": "Залуу нь эхэнд"}
    event_catalog = route in ("/lost", "/found") or filters.get("kind") in ("lost", "found")
    date_fields = (input_field("Эхлэх өдөр", "date_from", filters.get("date_from", ""), "date")
                   + input_field("Дуусах өдөр", "date_to", filters.get("date_to", ""), "date")) if event_catalog else ""
    query_kind = (f'<input type="hidden" name="kind" value="{h(filters["kind"])}">'
                  if route == "/pets" and filters["kind"] else "")
    form = f"""<form id="catalog-filter-form" class="filters catalog-filters" action="{h(route)}" method="get" aria-label="Зарлал шүүх">
{query_kind}
{input_field('Нэрээр хайх', 'q', filters['q'], attrs='maxlength="80" placeholder="Амьтны нэр"')}
<label class="field">Амьтны төрөл<select name="species">{option_set(SPECIES, filters['species'], 'Бүгд')}</select></label>
{input_field('Байршил', 'location', filters['location'], attrs='maxlength="60" placeholder="Хот, дүүрэг"')}
<details class="advanced-filters"{advanced_open}><summary>Нарийвчилсан шүүлтүүр</summary><div class="advanced-fields">
{input_field('Үүлдэр', 'breed', breed_value, attrs='maxlength="60"')}
{input_field('Доод нас', 'min_age', filters['min_age'], 'number', 'min=0 max=50')}
{input_field('Дээд нас', 'max_age', filters['max_age'], 'number', 'min=0 max=50')}
{date_fields}
</div></details>
<div class="filter-actions"><button class="btn btn-primary" type="submit">Хайх</button><a class="btn ghost" href="{h(route)}">Цэвэрлэх</a></div>{filter_error}</form>"""
    results_sort = (f'<label class="results-sort">Эрэмбэ<select form="catalog-filter-form" name="sort" '
                    f'aria-label="Үр дүнг эрэмбэлэх">{option_set(sort_options, filters["sort"] or "new")}</select></label>')
    return f"""<section class="catalog-heading"><h1>{h(heading)}</h1><p>{h(intro)}</p></section>
<nav class="categories" aria-label="Зарын төрөл">{"".join(category_links)}</nav>{form}{active_chips}
<section id="results" aria-labelledby="results-title" tabindex="-1"><header class="section-heading"><h2 id="results-title">{total_listings} зар</h2>{results_sort}</header><div class="grid">{cards}</div></section>{pagination}"""


def new_listing(csrf, submitted=None, error="", listing=None):
    submitted = submitted or {}
    editing = listing is not None
    photo_value = submitted.get("photo", "")
    if not isinstance(photo_value, str) or not photo_value.startswith("data:image/") or len(photo_value) > 2_100_000:
        photo_value = ""
    has_existing_photo = editing and bool(listing["has_photo"] or listing["demo_photo"])
    removed_photo = editing and submitted.get("remove_photo") == "1"
    existing_photo = ""
    if has_existing_photo and not removed_photo:
        existing_photo = (f'/photo/{listing["id"]}' if listing["has_photo"]
                          else f'/demo-photos/{h(listing["demo_photo"])}')
    preview_src = photo_value or existing_photo
    preview = f'<img id="photo-preview" src="{h(preview_src)}" alt="Сонгосон зураг"{" hidden" if not preview_src else ""}>'
    photo = f"""
    <div class="photo-pane">
      <label class="photo-picker">
        <input id="photo" type="file" accept="image/jpeg,image/png,image/webp" aria-describedby="photo-error"{" required" if not editing else ""}>
        {preview}
        <svg width="48" height="48" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <rect x="5" y="9" width="36" height="33" rx="6"/><circle cx="16" cy="20" r="4"/>
          <path d="m6 36 9-8 6 5 10-12 10 11"/>
        </svg>
        <strong id="photo-label">{"Зураг солих" if preview_src else "Зураг сонгох"}</strong>
        <small>Зургаа энд чирэх эсвэл сонгох · JPEG, PNG, WebP · 1.5 MB хүртэл</small>
      </label>
      <input name="photo" type="hidden" value="{h(photo_value)}">
      <input name="remove_photo" type="hidden" value="{"1" if removed_photo else ""}">
      <button id="photo-remove" class="btn ghost" type="button"{" hidden" if not preview_src else ""}>Зургийг арилгах</button>
      <p id="photo-error" role="alert"></p>
    </div>"""
    selected_kind = submitted.get("kind", listing["kind"] if editing else "adopt")
    selected_species = submitted.get("species", listing["species"] if editing else "dog")
    fields = input_field("Амьтны нэр эсвэл гарчиг", "title", submitted.get("title", listing["title"] if editing else "")[:80], attrs="required maxlength=80")
    fields += f'<label class="field">Зарлалын төрөл<select name="kind" id="kind">{option_set(KINDS, selected_kind)}</select></label>'
    fields += f'<label class="field">Амьтны төрөл<select name="species">{option_set(SPECIES, selected_species)}</select></label>'
    fields += input_field("Үүлдэр", "breed", submitted.get("breed", listing["breed"] if editing else "")[:60], attrs="maxlength=60")
    age = submitted.get("age", str(listing["age"]) if editing and listing["age"] is not None else "")
    fields += input_field("Нас (жилээр)", "age", age[:2], kind="number", attrs="min=0 max=50")
    fields += input_field("Хот, дүүрэг эсвэл аймаг", "location", submitted.get("location", listing["location"] if editing else "")[:80], attrs="required maxlength=80")
    fields += '<div id="event-field" hidden>' + input_field("Огноо", "event_date", submitted.get("event_date", listing["event_date"] if editing else "")[:10], kind="date") + '</div>'
    fields += '<div id="contact-field" hidden>' + input_field("Утас эсвэл имэйл", "contact", submitted.get("contact", listing["contact"] if editing else "")[:128], attrs="maxlength=128")
    share_contact = submitted.get("share_contact") == "1" if submitted else bool(editing and listing["contact"])
    fields += f'<label class="check"><input type="checkbox" name="share_contact" value="1"{" checked" if share_contact else ""}><span>Холбоо барих мэдээллийг нийтэд харуулахыг зөвшөөрнө.</span></label></div>'
    description = submitted.get("description", listing["description"] if editing else "")
    fields += f'<label class="field">Дэлгэрэнгүй тайлбар<textarea name="description" required maxlength="2000" rows="2">{h(description[:2000])}</textarea></label>'
    warning = f'<p class="notice error listing-form-error" role="alert">{h(error)}</p>' if error else ""
    actions = ('<div class="listing-form-actions">' + button("Өөрчлөлт хадгалах" if editing else "Нийтлэх")
               + f'<a class="btn ghost" href="/listing/{listing["id"]}">Болих</a></div>' if editing
               else '<div class="listing-form-actions">' + button("Нийтлэх") + '<a class="btn ghost" href="/">Болих</a></div>')
    inner = warning + photo + '<div class="listing-fields">' + fields + actions + '</div>'
    action = f'/listing/{listing["id"]}/edit' if editing else "/new"
    title = "Зарлал засах" if editing else "Зарлал нэмэх"
    attrs = f'id="listing-form" data-editing="{"true" if editing else "false"}" data-has-photo="{"true" if has_existing_photo else "false"}"'
    return f'<section class="panel listing-editor"><h1>{title}</h1>' + form(action, csrf, inner, attrs) + "</section>"


def listing_page(row, user, csrf, existing, accepted, related=(), return_to="/pets"):
    row_id = row["id"]
    available = row["status"] == "open"
    owner = user and user["id"] == row["owner_id"]
    detail_photo = photo(row)
    if row["has_photo"]:
        detail_photo = (f'<a class="detail-photo-link" href="/photo/{row_id}" target="_blank" rel="noopener" '
                        f'aria-label="{h(row["title"])} зургийг томоор үзэх">{detail_photo}</a>')
    elif row["demo_photo"]:
        detail_photo = (f'<a class="detail-photo-link" href="/demo-photos/{h(row["demo_photo"])}" target="_blank" rel="noopener" '
                        f'aria-label="{h(row["title"])} зургийг томоор үзэх">{detail_photo}</a>')
    contact = ""
    if available and row["contact"] and row["kind"] in ("lost", "found"):
        contact = f'<p><strong>Нийтэд зөвшөөрсөн холбоо барих хаяг</strong><br>{h(row["contact"])}</p>'
    if row["owner_id"] is None:
        action = '<p class="notice">Энэ нь жишээ зарлал. Хүсэлт туршихдаа өөрийн бодит зарлал үүсгэнэ.</p>'
    elif not available:
        action = f'<p class="notice">{h(STATUS[row["status"]])} зарлал</p>'
    elif owner:
        action = '<a class="btn ghost" href="/desk">Зарлалаа удирдах</a>'
    elif existing:
        action = f'<p class="notice">Таны хүсэлт · {h(STATUS[existing["status"]])}</p>'
    elif accepted:
        action = '<p class="notice">Эзэн өөр хүсэлтийг зөвшөөрсөн байна.</p>'
    elif row["kind"] == "adopt" and user:
        action = form(f"/listing/{row_id}/request", csrf,
                      '<label class="field">Эзэнд өгөх мэдээлэл<textarea name="message" required maxlength="1000" rows="3"></textarea></label>'
                      + button("Үрчлүүлэх хүсэлт илгээх"))
    elif row["kind"] == "adopt":
        action = '<a class="btn btn-primary" href="/login">Нэвтэрч хүсэлт илгээх</a>'
    else:
        action = ""
    action += favorite_button(row)
    demo_badge = '<span class="tag demo-tag">Жишээ зар</span>' if row["owner_id"] is None else ""
    share = ('''<button class="btn ghost" type="button" data-share-listing>
<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"
stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="18" cy="5" r="3"/>
<circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 10.6 6.8-4.2m-6.8 7 6.8 4.2"/></svg>
Хуваалцах</button><p class="sr-only" role="status" data-share-status></p>''')
    related_section = (f'<section class="related-pets" aria-labelledby="related-title"><h2 id="related-title">Төстэй амьтад</h2>'
                       f'<div class="grid">{"".join(listing_card(item, return_to=return_to) for item in related)}</div></section>'
                       if related else "")
    return f"""<a class="back-link" href="{h(return_to)}">← Үр дүн рүү буцах</a>
<article class="detail">{detail_photo}<section class="panel"><div class="detail-badges">
<span class="tag kind-tag" data-kind="{row["kind"]}">{h(KINDS[row["kind"]])}</span>{demo_badge}</div>
<h1>{h(row["title"])}</h1>{detail_facts(row)}<p class="description">{h(row["description"])}</p>{contact}
<div class="detail-actions">{action}{share}</div></section></article>{related_section}"""


def dashboard(owned, incoming, outgoing, csrf):
    own_items = "".join(
        f'<li class="listing-entry"><div><a href="/listing/{r["id"]}">{h(r["title"])}</a> <span class="tag">{h(STATUS[r["status"]])}</span></div><div class="entry-actions">'
        + (f'<a class="btn ghost" href="/listing/{r["id"]}/edit">Засах</a>' if r["status"] != "hidden" else "")
        + (form(f'/listing/{r["id"]}/close', csrf, button("Хаах", "ghost"), 'class="inline" data-confirm-close') if r["status"] == "open" else "")
        + (form(f'/listing/{r["id"]}/delete', csrf,
                button("Устгах", "danger") + '<input type="hidden" name="confirm" value="1">',
                'class="inline" data-confirm-delete') if not r["has_accepted"] else "")
        + '</div></li>'
        for r in owned
    )
    def render_requests(rows, can_decide):
        parts = []
        for r in rows:
            controls = ""
            if can_decide and r["status"] == "pending" and r["listing_status"] == "open":
                controls = form(f'/requests/{r["id"]}/decision', csrf,
                    '<button class="btn btn-primary" name="decision" value="accepted">Зөвшөөрөх</button> '
                    '<button class="btn ghost" name="decision" value="denied">Татгалзах</button>', 'class="inline"')
            elif not can_decide and r["status"] == "pending" and r["listing_status"] == "open":
                controls = (f'<div class="entry-actions"><a class="btn ghost" href="/requests/{r["id"]}/edit">Засах</a>'
                            + form(f'/requests/{r["id"]}/delete', csrf,
                                   button("Хүсэлт буцаах", "danger") + '<input type="hidden" name="confirm" value="1">',
                                   'class="inline" data-confirm-request-delete') + '</div>')
            parts.append(f'<li><div><strong><a href="/listing/{r["listing_id"]}">{h(r["title"])}</a></strong> · {h(STATUS[r["status"]])}'
                         f'<p>{h(r["person"])} · {h(r["message"])}</p>{controls}</div></li>')
        return "".join(parts) or '<li>Хүсэлт алга.</li>'
    return f"""<h1>Миний зарлал ба хүсэлт</h1><div class="dash-grid">
<section class="panel"><h2>Миний зарлал</h2><ul class="entries">{own_items or '<li>Зарлал алга.</li>'}</ul><a class="btn ghost" href="/new">Шинэ зарлал</a></section>
<section class="panel"><h2>Ирсэн хүсэлт</h2><ul class="entries">{render_requests(incoming, True)}</ul></section>
<section class="panel"><h2>Илгээсэн хүсэлт</h2><ul class="entries">{render_requests(outgoing, False)}</ul></section></div>"""


def request_editor(request, csrf, message=None, error=""):
    value = request["message"] if message is None else message
    warning = f'<p class="notice error" role="alert">{h(error)}</p>' if error else ""
    field = f'<label class="field">Эзэнд илгээх мэдээлэл<textarea name="message" required maxlength="1000" rows="5">{h(value)}</textarea></label>'
    return (f'<a class="back-link" href="/desk">← Ажлын хэсэг</a><section class="panel narrow">'
            f'<h1>Үрчлүүлэх хүсэлт засах</h1><p>{h(request["title"])}</p>{warning}'
            + form(f'/requests/{request["id"]}/edit', csrf, field + button("Өөрчлөлт хадгалах"))
            + '</section>')


def login_table(history, admin=False):
    if not history:
        return '<p class="empty">Хадгалагдсан нэвтрэлт алга.</p>'
    local_zone = timezone(timedelta(hours=8))
    rows = []
    for event in history:
        when = datetime.fromtimestamp(event["occurred_at"], local_zone).strftime("%Y-%m-%d %H:%M:%S")
        who = f'<td>{h(event["username"])} · {h(event["name"])}</td>' if admin else ""
        rows.append(f'<tr>{who}<td>{when}</td><td>{h(event["browser"])}</td><td>{h(event["platform"])}</td></tr>')
    who_header = '<th scope="col">Хэрэглэгч</th>' if admin else ""
    return (
        '<div class="history-scroll" tabindex="0" role="region" aria-label="Нэвтрэлтийн хүснэгт"><table class="history-table"><thead><tr>' + who_header
        + '<th scope="col">Цаг (Улаанбаатар)</th><th scope="col">Хөтөч</th><th scope="col">Төхөөрөмжийн орчин</th>'
        + '</tr></thead><tbody>' + "".join(rows) + '</tbody></table></div>'
    )


def admin_login_history(history):
    return ('<a class="back-link" href="/admin">← Модерац</a><section class="panel">'
            '<h1>Нэвтрэлтийн түүх</h1><p>Сүүлийн 100 амжилттай нэвтрэлт.</p>'
            + login_table(history, True) + '</section>')


def personal_login_history(history):
    return ('<a class="back-link" href="/profile">← Профайл</a><section class="panel">'
            '<h1>Миний нэвтрэлтийн түүх</h1><p>Таны сүүлийн 100 амжилттай нэвтрэлт.</p>'
            + login_table(history) + '</section>')


def profile(user, csrf, history):
    details = input_field("Таны нэр", "name", user["name"], attrs="required maxlength=80")
    details += input_field("Имэйл", "email", user["email"], "email", "required maxlength=128")
    details += input_field("Баталгаажуулах нууц үг", "password", kind="password", attrs="required maxlength=128 autocomplete=current-password")
    delete = input_field("Одоогийн нууц үг", "password", kind="password", attrs="required maxlength=128 autocomplete=current-password")
    delete += '<label class="check"><input name="confirm" type="checkbox" value="1" required><span>Бүртгэл, зарлал, хүсэлт устахыг зөвшөөрч байна.</span></label>'
    change = input_field("Одоогийн нууц үг", "password", kind="password", attrs="required maxlength=128 autocomplete=current-password")
    change += input_field("Шинэ нууц үг", "new_password", kind="password", attrs="required minlength=10 maxlength=128 autocomplete=new-password")
    return (
        f'<h1>Профайл · {h(user["username"])}</h1>'
        + '<section class="panel login-history"><h2>Сүүлийн 5 нэвтрэлт</h2>'
        + login_table(history)
        + '<a class="back-link" href="/profile/logins">Нэвтрэлтийн түүх дэлгэрэнгүй →</a></section>'
        + '<div class="dash-grid"><section class="panel"><h2>Хувийн мэдээлэл</h2>'
        + form("/profile", csrf, details + button("Хадгалах"))
        + '</section><section class="panel"><h2>Нууц үг солих</h2>'
        + form("/profile/password", csrf, change + button("Шинэчлэх"))
        + '</section><section class="panel"><h2>Бүртгэл устгах</h2>'
        + form("/profile/delete", csrf, delete + button("Бүртгэл устгах", "danger")) + '</section></div>'
    )


def admin_page(listings, events, csrf, filters=None, stats=None):
    filters = filters or {"q": "", "kind": ""}
    stats = stats or {"users": 0, "listings": 0, "requests": 0}
    items = "".join(
        f'<li><div><strong><a href="/listing/{r["id"]}">{h(r["title"])}</a></strong> · {h(r["location"])} · {h(KINDS[r["kind"]])}'
        + form(f'/admin/{r["id"]}/hide', csrf,
               input_field("Буух шалтгаан", "reason", attrs="required minlength=5 maxlength=500") + button("Зарлал буулгах", "danger"),
               'data-confirm-hide')
        + '</div></li>' for r in listings
    ) or '<li>Идэвхтэй хэрэглэгчийн зарлал алга.</li>'
    logs = "".join(
        f'<li>{h(r["listing_title"])} · {h(r["admin_name"])} · {h(r["reason"])} · {h(r["at"])} UTC</li>'
        for r in events
    ) or '<li>Бүртгэл алга.</li>'
    search = f"""<form class="filters admin-filters" action="/admin" method="get" aria-label="Зар шүүх">
{input_field("Гарчиг эсвэл байршил", "q", filters["q"], attrs="maxlength=80")}
<label class="field">Зарын төрөл<select name="kind">{option_set(KINDS, filters["kind"], "Бүгд")}</select></label>
<div class="filter-actions"><button class="btn btn-primary" type="submit">Шүүх</button><a class="btn ghost" href="/admin">Цэвэрлэх</a></div></form>"""
    return f"""<h1>Удирдлагын самбар</h1>
<nav class="admin-links" aria-label="Удирдлагын хэсэг"><a class="btn ghost" href="/admin/users">Хэрэглэгчид удирдах</a>
<a class="btn ghost" href="/admin/requests">Үрчлүүлэх хүсэлтүүд</a><a class="btn ghost" href="/admin/logins">Нэвтрэлтийн түүх</a></nav>
<div class="admin-stats" aria-label="Системийн үзүүлэлт">
<article class="panel"><strong>{stats["users"]}</strong><span>Хэрэглэгч</span></article>
<article class="panel"><strong>{stats["listings"]}</strong><span>Идэвхтэй зар</span></article>
<article class="panel"><strong>{stats["requests"]}</strong><span>Хүлээгдэж буй хүсэлт</span></article></div>
<div class="dash-grid"><section class="panel"><h2>Идэвхтэй зарлал</h2>{search}<ul class="entries">{items}</ul></section>
<section class="panel"><h2>Үйлдлийн бүртгэл</h2><ul class="entries">{logs}</ul></section></div>"""


def admin_users(users, csrf, filters):
    rows = "".join(
        f'<li class="user-entry"><div><strong>{h(user["name"])}</strong><p>@{h(user["username"])} · {h(user["email"])}</p>'
        f'<small>{user["listing_count"]} зар · {user["request_count"]} хүсэлт</small></div>'
        f'<span class="tag">{"Админ" if user["role"] == "admin" else "Хэрэглэгч"}</span>'
        + (form(f'/admin/users/{user["id"]}/role', csrf,
                f'<input type="hidden" name="role" value="{"member" if user["role"] == "admin" else "admin"}">'
                + button("Админ эрх цуцлах" if user["role"] == "admin" else "Админ болгох", "ghost"),
                'data-confirm-role')
           if user["id"] != int(filters["current_user_id"]) else '<span class="muted">Та өөрийн эрхийг өөрчлөх боломжгүй</span>')
        + '</li>' for user in users
    ) or '<li>Хайлтад тохирох хэрэглэгч алга.</li>'
    search = f"""<form class="filters admin-filters" action="/admin/users" method="get" aria-label="Хэрэглэгч шүүх">
{input_field("Нэр, нэвтрэх нэр эсвэл имэйл", "q", filters["q"], attrs="maxlength=80")}
<label class="field">Эрх<select name="role">{option_set({"": "Бүгд", "member": "Хэрэглэгч", "admin": "Админ"}, filters["role"])}</select></label>
<div class="filter-actions"><button class="btn btn-primary" type="submit">Хайх</button><a class="btn ghost" href="/admin/users">Цэвэрлэх</a></div></form>"""
    return f'<a class="back-link" href="/admin">← Удирдлагын самбар</a><section class="panel"><h1>Хэрэглэгчид</h1>{search}<ul class="entries user-list">{rows}</ul></section>'


def admin_requests(requests, filters):
    rows = []
    zone = timezone(timedelta(hours=8))
    for request in requests:
        when = datetime.fromtimestamp(request["created_at"], zone).strftime("%Y-%m-%d %H:%M")
        rows.append(
            f'<li class="admin-request"><div><strong><a href="/listing/{request["listing_id"]}">{h(request["title"])}</a></strong>'
            f'<p>Хүсэлт гаргасан: {h(request["requester_name"])} · @{h(request["requester_username"])}</p>'
            f'<p>Зарын эзэн: {h(request["owner_name"] or "Бүртгэлгүй")}</p>'
            f'<blockquote>{h(request["message"])}</blockquote><small>{when}</small></div>'
            f'<span class="tag">{h(STATUS[request["status"]])}</span></li>'
        )
    search = f"""<form class="filters admin-filters" action="/admin/requests" method="get" aria-label="Хүсэлт шүүх">
{input_field("Зарын нэр эсвэл хэрэглэгч", "q", filters["q"], attrs="maxlength=80")}
<label class="field">Төлөв<select name="status">{option_set({"pending": "Хүлээгдэж байна", "accepted": "Зөвшөөрсөн", "denied": "Татгалзсан"}, filters["status"], "Бүгд")}</select></label>
<div class="filter-actions"><button class="btn btn-primary" type="submit">Шүүх</button><a class="btn ghost" href="/admin/requests">Цэвэрлэх</a></div></form>"""
    content = "".join(rows) or '<li class="empty">Шүүлтүүрт тохирох хүсэлт алга.</li>'
    return f'<a class="back-link" href="/admin">← Удирдлагын самбар</a><section class="panel"><h1>Үрчлүүлэх хүсэлтийн хяналт</h1>{search}<ul class="entries admin-request-list">{content}</ul></section>'
