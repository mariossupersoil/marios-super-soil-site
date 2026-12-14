#!/usr/bin/env python3
"""Generate the static site from data/site.json and data/products.json.

Run from the repo root:  python3 tools/build.py
Hostinger serves the repo files as-is (no build step), so the generated HTML is committed.
Edit the data files (or this template), rebuild, then commit everything.
"""
import hashlib, html, json, pathlib, datetime, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = json.loads((ROOT / "data/site.json").read_text())
PRODUCTS = json.loads((ROOT / "data/products.json").read_text())
HASH_FILE = ROOT / "data/.page-hashes.json"
TODAY = datetime.date.today().isoformat()
BASE = SITE["base_url"].rstrip("/")


def esc(s):
    return html.escape(str(s), quote=True)


def npk_text(p):
    """Mineral amendments with negligible N-P-K carry an npk_label (e.g. "Soil amendment") instead of numbers."""
    return p.get("npk_label") or " - ".join(str(x) for x in p["npk"])


def npk_dash(p):
    return "" if p.get("npk_label") else "-".join(str(x) for x in p["npk"])


def name_html(p):
    return f'<b>{esc(p["a"])}</b>' + (f' <i>{esc(p["b"])}</i>' if p.get("b") else "")


def plain_name(p):
    return f'{p["a"]} {p.get("b", "")}'.strip()


def full_name(p):
    return f"{plain_name(p)} {npk_dash(p)}".strip()


def abs_url(path):
    return BASE + path


# ---------------------------------------------------------------- shared pieces
def head(title, description, path, og_image="/img/og-image.jpg?v=3", jsonld=None, noindex=False):
    robots = '<meta name="robots" content="noindex, nofollow">\n' if (SITE["staging"] or noindex) else ""
    ld = ""
    for obj in (jsonld or []):
        ld += '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + "</script>\n"
    return f"""<!doctype html>
<html lang="en-CA">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
{robots}<link rel="canonical" href="{esc(abs_url(path))}">
<meta name="theme-color" content="#0e0e0f">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(SITE['name'])}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(abs_url(path))}">
<meta property="og:image" content="{esc(abs_url(og_image))}">
<meta property="og:locale" content="en_CA">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" sizes="32x32" href="/img/favicon-32.png?v=3">
<link rel="apple-touch-icon" href="/img/apple-touch-icon.png?v=3">
<link rel="preload" href="/assets/fonts/anton-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/oswald-latin-300-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/style.css?v=81">
{ld}</head>
<body id="top">
"""


def bar_fg(hexc):
    """Dark text on light accents, light text on dark ones, for the top banner."""
    h = hexc.lstrip("#"); r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    lin = lambda c: c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4
    return "#0e0e0f" if .2126 * lin(r) + .7152 * lin(g) + .0722 * lin(b) > .2 else "#f5f4f0"


def header(accent=None, cycle=False):
    gu = (SITE.get("google_review_url") or "").strip()
    gl = f'<a class="tb-g" href="{esc(gu)}" target="_blank" rel="noopener">&#9733; Review us on Google</a>' if gu else ""
    if accent:
        tb = f'<div class="topbar" style="background:{accent};--tbfg:{bar_fg(accent)}">'
    elif cycle:
        cols = [p["accent"] for p in PRODUCTS]
        tb = f'<div class="topbar" data-colors="{",".join(cols)}" data-fgs="{",".join(bar_fg(c) for c in cols)}">'
    else:
        tb = '<div class="topbar">'
    return f"""{tb}<div class="wrap"><span>Free 2 lb Level Up or Flower Power on orders over $120</span><a href="/wholesale/">Wholesale</a><a href="/account/">My account</a>{gl}<a class="tb-s" href="#signup">&#9993; Sign up for deals</a></div></div>
<header>
  <div class="wrap">
    <a class="brand" href="/"><img src="/img/logo.png?v=3" width="54" height="54" alt="Mario's Super Soil logo"><span>Mario's Super Soil</span></a>
    <form class="hsearch" role="search" action="/#products" autocomplete="off">
      <label class="sr" for="hs-q">Search products</label>
      <input id="hs-q" type="search" placeholder="Search products, e.g. bone meal, calcium, tomatoes" maxlength="60" role="combobox" aria-expanded="false" aria-controls="hs-list" aria-autocomplete="list">
      <button type="submit" aria-label="Search"><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5" fill="none" stroke="currentColor" stroke-width="2.4"/><path d="M15.5 15.5 21 21" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg></button>
      <ul id="hs-list" class="hs-list" role="listbox" hidden></ul>
    </form>
    <nav aria-label="Main">
      <a href="/#products">Products</a>
      <a href="/#buy">Where to buy</a>
      <a href="/plant-drmario/">Plant Dr. Mario</a>
      <a href="/soil-calculator/">Calculator</a>
      <a href="/guides/">Guides</a>
      <a href="/wholesale/">Wholesale</a>
      <a href="/#faq">FAQ</a>
      <a href="/#mission">About</a>
      <a href="/#contact">Contact</a>
    </nav>
    <a class="cartlink" href="/cart/" aria-label="Shopping cart">Cart <span id="cart-n" class="cartn">0</span></a>
    <a class="btn solid" href="/#products">Shop online</a>
  </div>
</header>
<main>
"""


def google_review(cls="gr"):
    u = (SITE.get("google_review_url") or "").strip()
    if not u:
        return ""
    return (f'<div class="{cls}"><p><strong>Happy with your soil?</strong> A quick Google review helps other Canadian gardeners find us.</p>'
            f'<p><a class="btn" href="{esc(u)}" target="_blank" rel="noopener">Review us on Google</a></p></div>')


def footer():
    L = SITE["links"]
    GR_FOOT = ('      <a href="' + esc(SITE["google_review_url"]) + '" target="_blank" rel="noopener">Review us on Google</a>\n') if (SITE.get("google_review_url") or "").strip() else ""
    return f"""</main>
<footer>
  <div class="wrap">
    <div class="sigbox" id="signup">
      <h2>Get deals and restock reminders</h2>
      <p>Sale alerts, planting tips and restock reminders from Mario&rsquo;s Super Soil. No spam, and you can unsubscribe any time.</p>
      <form class="pop-form" id="sigform" novalidate>
        <label class="sr" for="sig-email">Email address</label>
        <input type="email" id="sig-email" placeholder="you@example.com" autocomplete="email" required maxlength="120">
        <input type="text" id="sig-hp" class="pop-hp" tabindex="-1" autocomplete="off" aria-hidden="true">
        <button class="btn solid" type="submit">Sign me up</button>
      </form>
      <p class="pop-msg" id="sig-msg" role="status"></p>
    </div>
    <strong>A Canadian company, Mississauga, Ontario</strong>
    <p>Store in a cool, dry place, away from moisture. <span lang="fr">Conserver dans un endroit frais et sec, à l'abri de l'humidité.</span></p>
    <p>Dust hazard. Wear an appropriate dust mask when handling.</p>
    <nav class="flinks" aria-label="More from Mario's Super Soil">
      <a href="#signup">Sign up for deals</a>
      <a href="/guides/">Guides</a>
      <a href="/wholesale/">Wholesale</a>
      <a href="/contact/">Contact</a>
      <a href="/account/">My account</a>
      <a href="/prices/">Prices</a>
      <a href="/shipping-returns/">Shipping &amp; returns</a>
{GR_FOOT}      <a href="/blog/">Blog</a>
      <a href="/shipping-returns/">Refund policy</a>
      <a href="/privacy/">Privacy policy</a>
    </nav>
  </div>
</footer>
<script src="/assets/app.js" defer></script>
<script src="/assets/webmcp.js" defer></script>
<script src="/assets/ring.js?v=8" defer></script>
<script src="/assets/room.js?v=1" defer></script>
<script src="/assets/guide.js?v=1" defer></script>
<script src="/assets/rail.js?v=1" defer></script>
<script src="/assets/cart.js?v=17" defer></script>
<script src="/assets/social.js?v=1" defer></script>
<script src="/assets/signup.js?v=1" defer></script>
<script src="/assets/plants.js?v=4" defer></script>
<script src="/assets/promo.js?v=2" defer></script>
<script src="/assets/popup.js?v=7" defer></script>
<script src="/assets/chat.js?v=2" defer></script>
<script src="/assets/search.js?v=2" defer></script>
</body>
</html>
"""


def size_key(label):
    return re.sub(r"\s+", "", label.split("(")[0].strip().lower())


def default_kg(label):
    """Shipping weight guess: lb sizes by weight; gallon/litre sizes use the heavy end (5 lb per gallon). Editable in api/prices.json."""
    m = re.match(r"([\d.]+)\s*(lb|gallons?|l)\b", label.strip().lower())
    n, u = float(m.group(1)), m.group(2)
    if u == "lb": return round(n * 0.4536, 2)
    if u == "l": return round(n * 0.6, 2)
    return round(n * 2.27, 2)


def sync_prices():
    """api/prices.json holds the real prices (edit by hand). This keeps its structure in step with products.json
    and never invents or overwrites a price. null = no price yet, so the item can't be bought."""
    f = ROOT / "api/prices.json"
    old = json.loads(f.read_text()) if f.exists() else {}
    oldp = old.get("products", {})
    prods = {}
    for p in PRODUCTS:
        sizes = {}
        for lab in p["sizes"]:
            k = size_key(lab)
            o = oldp.get(p["slug"], {}).get("sizes", {}).get(k, {})
            sizes[k] = {"label": lab, "price": o.get("price"), "weight_kg": o.get("weight_kg", default_kg(lab))}
            if o.get("coming_soon"): sizes[k]["coming_soon"] = True
            m = re.match(r"(\d+) lb \(.*= (\d+) x 5 lb", lab)
            if m:  # packed as several 5 lb bags: stock comes from the 5lb size; the price is set by hand (bulk discount)
                sizes[k]["pack_of"] = int(m.group(2)); sizes[k]["pack_from"] = "5lb"
        prods[p["slug"]] = {"name": full_name(p), "img": f"/img/{p['f']}-front.webp?v=2", "sizes": sizes}
    kit = next((b for b in SITE["blends"] if b["id"] == "starter-pack"), None)
    if kit and kit.get("kit_sizes"):
        ks = {}
        for z in kit["kit_sizes"]:
            o = oldp.get("super-starter-pack", {}).get("sizes", {}).get(z["key"], {})
            ks[z["key"]] = {"label": z["label"], "price": o.get("price", z["price"]), "weight_kg": o.get("weight_kg", z["weight_kg"])}
            if o.get("coming_soon"): ks[z["key"]]["coming_soon"] = True
        prods["super-starter-pack"] = {"name": "Super Starter Pack", "img": "/img/starter-kit.webp", "sizes": ks}
    out = {"currency": "CAD", "note": "Prices in Canadian dollars before tax and shipping, for example 24.99. null means no price yet.", "products": prods}
    f.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")


_PRICES = None


def price_rows(slug, kg=False):
    """Effective list prices from api/prices.json: [(short label, price)]."""
    global _PRICES
    if _PRICES is None:
        _PRICES = json.loads((ROOT / "api/prices.json").read_text())["products"]
    sizes = _PRICES.get(slug, {}).get("sizes", {})
    out = []
    for k, z in sizes.items():
        if z.get("coming_soon") or sizes.get(z.get("pack_from"), {}).get("coming_soon"):
            continue
        pr = z.get("price")
        if z.get("pack_of") and z.get("pack_from") and not pr:
            base = sizes.get(z["pack_from"], {}).get("price")
            pr = round(base * z["pack_of"], 2) if base else None
        if pr:
            out.append((z["label"].split(" =")[0] if kg else z["label"].split(" (")[0], pr))
    return out


def soon_labels(slug):
    """Short labels of sizes marked coming_soon in api/prices.json, e.g. ['5 lb', '10 lb', '20 lb'] (a 2 lb bag stays on sale)."""
    global _PRICES
    price_rows(slug)
    sizes = _PRICES.get(slug, {}).get("sizes", {})
    return [z["label"].split(" (")[0].replace(" kit", "") for z in sizes.values() if z.get("coming_soon") or sizes.get(z.get("pack_from"), {}).get("coming_soon")]


def any_soon():
    price_rows("level-up")
    return any(z.get("coming_soon") for p in _PRICES.values() for z in p["sizes"].values())


def kit_label(sp):
    rows = price_rows("super-starter-pack")
    if not rows: return sp.get("price_label") or "From $%.2f" % sp["from"]
    return " · ".join([f"{l.replace(' kit','')}: ${v:,.2f}" for l, v in rows] + [f"{l}: coming soon" for l in soon_labels("super-starter-pack")])


def soon_note(slug):
    s = soon_labels(slug)
    return f'<span class="soon">{esc(" · ".join(s))}: coming soon</span>' if s else ""


def price_line(p):
    rows = price_rows(p["slug"], kg=True)
    soon = soon_labels(p["slug"])
    if not rows:
        txt = " · ".join(soon) + ": coming soon" if soon else "Price coming soon"
        return f'<p class="pricefrom" id="price-from" data-slug="{p["slug"]}"><span>{esc(txt)}</span></p>'
    low = min(x[1] for x in rows)
    each = " · ".join(f"{esc(l)} ${v:,.2f}" for l, v in rows)
    if soon: each += " · " + " · ".join(soon) + ": coming soon"
    return (f'<p class="pricefrom" id="price-from" data-slug="{p["slug"]}"><strong>From ${low:,.2f} CAD</strong> '
            f'<span>{each}</span></p>')


def soon_band():
    c = SITE.get("coming_soon")
    if not c: return ""
    return (f'<div class="soonband"><span class="soonlbl">{esc(c["label"])}</span><h3>{esc(c["title"])}</h3>'
            f'<p>{esc(c["text"])}</p><a class="btn" href="#contact">Ask about a product</a></div>')


def sizes_text(p):
    return " · ".join(p["sizes"])


CATS = [("blends", "Blends"), ("meals", "Meals"), ("minerals", "Rock dusts & minerals"), ("soil", "Castings & compost")]


def rail_html():
    """One slowly drifting row of every product, grouped by category. rail.js adds the motion; without it this is a plain swipeable row."""
    chips = "".join(f'<button type="button" class="chip" data-go="{k}">{esc(l)}</button>' for k, l in CATS)
    groups = ""
    for k, l in CATS:
        items = "".join(picker_item(p, eager=True) for p in PRODUCTS if p.get("cat") == k)
        if items:
            groups += f'<div class="rgroup" data-cat="{k}"><h3 class="rlabel">{esc(l)}</h3><ul class="railrow">{items}</ul></div>'
    return f"""<div class="rail" id="rail">
        <div class="railbar"><div class="chips" role="group" aria-label="Jump to a product type">{chips}</div>
          <div class="railbtns"><button type="button" class="rbtn" data-dir="-1" aria-label="Scroll products left">&#8592;</button><button type="button" class="rbtn" data-dir="1" aria-label="Scroll products right">&#8594;</button></div></div>
        <div class="railtrack" tabindex="0" aria-label="Our products. Scroll sideways to see more.">{groups}</div>
        <p class="railhint">Moves on its own. Hover or touch to stop it, or swipe.</p>
      </div>"""


def blend_cards():
    """Big featured cards for the blends and the starter kit."""
    cards = ""
    for b in SITE["blends"]:
        if b["id"] not in ("level-up", "flower-power", "starter-pack"):
            continue
        prod = next((q for q in PRODUCTS if q["slug"] == b["id"]), None)
        if prod:
            rows = price_rows(prod["slug"])
            fr = f'<span class="from">From ${min(x[1] for x in rows):,.2f}</span>' if rows else ""
            cards += (f'<a class="bcard" href="/products/{prod["slug"]}/" style="--accent:{b["accent"]}"><span class="pair" aria-hidden="true"><img class="pb" src="/img/{prod["f"]}-back.webp?v=2" width="170" height="220" alt=""><img class="pf" src="/img/{prod["f"]}-front.webp?v=2" width="170" height="220" alt=""></span><span class="sr">{esc(full_name(prod))} natural dry amendment pouch, front and back</span>'
                      f'<span class="bt"><span class="nm"><b>{esc(b["a"])}</b> <i>{esc(b["b"])}</i></span><span class="bsub">{esc(b["tagline"])}</span>{fr}<span class="btn solid">See the bag</span></span></a>')
        else:
            fr = (f'<span class="from">{esc(b["price_label"])}</span>' if b.get("price_label") else f'<span class="from">From ${b["from"]:,.2f}</span>' if b.get("from") else "")
            if b["id"] == "starter-pack":
                kr = price_rows("super-starter-pack")
                if kr:
                    fr = '<span class="from">' + " · ".join([f"{l}: ${v:,.2f}" for l, v in kr] + [f"{l} kit: coming soon" for l in soon_labels("super-starter-pack")]) + "</span>"
                bags = ""
                for sl in ("level-up", "flower-power", "kelp-meal", "alfalfa-meal", "compost-blend", "worm-castings"):
                    q = next(x for x in PRODUCTS if x["slug"] == sl)
                    bags += (f'<li style="--i:{len(bags.split("<li")) - 1};--accent:{q["accent"]}"><a href="/products/{sl}/"><img src="/img/{q["f"]}-front.webp?v=2" width="90" height="117" loading="lazy" alt="{esc(full_name(q))} bag">'
                             f'<span>{esc(full_name(q))}</span></a></li>')
                cards += (f'<div class="bcard kit" style="--accent:{b["accent"]}"><span class="bt"><a class="nm kitname" href="/products/super-starter-pack/"><b>{esc(b["a"])}</b> <i>{esc(b["b"])}</i></a>'
                          f'<span class="bsub">{esc(b["tagline"])} Six bags in one kit:</span></span><div class="kitwrap kitwrap6"><span class="kbox kbb" aria-hidden="true"><span class="kglow"></span><span class="kb-back"></span></span><ul class="kitbags">{bags}</ul><span class="kbox kbf" aria-hidden="true"><span class="kbeam"></span><span class="kb-lid l1"></span><span class="kb-lid l2"></span><span class="kb-front"><b>Super Starter</b> Pack</span></span></div>'
                          f'<span class="bt">{fr}<a class="btn" href="/products/super-starter-pack/">See the kit</a></span></div>')
            else:
                cards += (f'<a class="bcard noimg" href="/#contact" style="--accent:{b["accent"]}"><span class="bt"><span class="nm"><b>{esc(b["a"])}</b> <i>{esc(b["b"])}</i></span>'
                          f'<span class="bsub">{esc(b["tagline"])}</span>{fr}<span class="btn">Ask us about it</span></span></a>')
    return cards


def room_html():
    """The product wall: bags hang on a rail in a dark room. Drag sideways to slide along it, tap a bag to take it down (room.js)."""
    groups, details = "", ""
    for k, l in CATS:
        bags = ""
        for n, p in enumerate(q for q in PRODUCTS if q.get("cat") == k):
            bags += (f'<li class="rbag" style="--accent:{p["accent"]};--k:{(0.8 + (len(groups) + n * 7) % 5 * 0.1):.1f}"><button type="button" data-slug="{p["slug"]}" aria-label="Take down {esc(full_name(p))}">'
                     f'<span class="hook" aria-hidden="true"></span><img src="/img/{p["f"]}-front.webp?v=2" width="230" height="298" loading="eager" alt="">'
                     f'<span class="rn">{name_html(p)}</span></button></li>')
            rows = price_rows(p["slug"])
            fr = f'From ${min(x[1] for x in rows):,.2f}' if rows else ""
            chips = "".join(f"<li>{esc(x)}</li>" for x in p["ben"])
            chip = "" if p.get("npk_label") else f'<span class="gk">{esc(npk_dash(p))}</span>'
            details += (f'<div class="dtpl" data-slug="{p["slug"]}" hidden style="--accent:{p["accent"]}"><img src="/img/{p["f"]}-front.webp?v=2" width="380" height="492" alt="{esc(full_name(p))} pouch, front">'
                        f'<div class="dbody"><h3 class="nm">{name_html(p)} {chip}</h3><p class="dline">{esc(p.get("use", ""))}</p><ul class="dchips">{chips}</ul>'
                        f'<p class="dprice">{esc(fr)}</p><p class="dact"><a class="btn solid" href="/products/{p["slug"]}/">View and buy</a></p></div></div>')
        if bags:
            groups += f'<div class="rg"><div class="rplaque"><span>{esc(l)}</span></div><ul class="rrow">{bags}</ul></div>'
    return f"""<div class="roomsec" id="room">
        <div class="bcards">{blend_cards()}</div>
        <div class="room" aria-label="Product wall. Drag sideways to slide along the rail, tap a bag to take it down.">
          <div class="roomwall" aria-hidden="true"></div><div class="roomlight" aria-hidden="true"></div>
          <div class="rrail" aria-hidden="true"></div>
          <div class="roomtrack" tabindex="0"><div class="rtrack">{groups}</div></div>
          <div class="roomfloor" aria-hidden="true"></div>
        </div>
        <div class="roomctl"><button type="button" class="rbtn" data-dir="-1" aria-label="Slide the rail left">&#8592;</button><button type="button" class="rbtn" data-dir="1" aria-label="Slide the rail right">&#8594;</button><button type="button" class="rbtn playbtn" aria-label="Pause sliding" aria-pressed="false">&#10074;&#10074;</button>
          <span class="railhint">Drag to slide along the rail. Tap a bag to take it down.</span></div>
        <div class="roomdetail" id="roomdetail" aria-live="polite" hidden></div>
        <div class="dstore" hidden>{details}</div>
      </div>"""


def ring_html():
    """Blends as two big static cards, then tabs; each tab holds a slowly turning ring of bags (ring.js). Without JS it is a plain row."""
    cards = blend_cards()
    tabs, panels = "", ""
    cats = [(k, l) for k, l in CATS if k != "blends" and any(p.get("cat") == k for p in PRODUCTS)]
    for n, (k, l) in enumerate(cats):
        sel = "true" if n == 0 else "false"
        tabs += f'<button type="button" role="tab" class="chip" id="tab-{k}" aria-controls="ring-{k}" aria-selected="{sel}" data-cat="{k}" style="--tc:var(--c{n + 2})">{esc(l)} <span class="chipn">{sum(1 for p in PRODUCTS if p.get("cat") == k)}</span></button>'
        items = "".join(f'<li class="rit">{picker_item(p, eager=True)[4:-5]}</li>' for p in PRODUCTS if p.get("cat") == k)
        panels += (f'<div class="ringpanel" role="tabpanel" id="ring-{k}" aria-labelledby="tab-{k}"{"" if n == 0 else " hidden"}>'
                   f'<div class="ringstage"><ul class="ringlist">{items}</ul></div>'
                   f'<input class="ringbar" type="range" min="0" max="{sum(1 for p in PRODUCTS if p.get("cat") == k) - 1}" value="0" step="1" aria-label="Slide through {esc(l)}">'
                   f'<div class="ringnav"><button type="button" class="rbtn" data-dir="-1" aria-label="Previous product">&#8592;</button><button type="button" class="rbtn" data-dir="1" aria-label="Next product">&#8594;</button><button type="button" class="rbtn playbtn" aria-label="Pause turning" aria-pressed="false">&#10074;&#10074;</button></div></div>')
    return f"""<div class="ringsec" id="ring">
        <div class="bcards">{cards}</div>
        <p class="chipask">Tap a type to see more products <span aria-hidden="true">&#8595;</span></p>
        <div class="chips" role="tablist" aria-label="Product types">{tabs}</div>
        {panels}
        <p class="railhint">Turns on its own. Hover or touch to stop it, or use the pause button. Tap a bag to bring it to the front.</p>
      </div>"""


def picker_item(p, eager=False):
    load = "" if eager else ' loading="lazy"'
    return (f'<li><a class="pick" data-slug="{p["slug"]}" href="/products/{p["slug"]}/" style="--accent:{p["accent"]}">'
            f'<img src="/img/{p["f"]}-front.webp?v=2" width="170" height="250"{load} alt="{esc(full_name(p))} natural dry amendment stand-up pouch">'
            f'<span class="nm">{name_html(p)}</span><span class="npk">{esc(npk_text(p))}</span>'
            + (f'<span class="from">From ${min(x[1] for x in price_rows(p["slug"])):,.2f}</span>' if price_rows(p["slug"]) else '')
            + '</a></li>')


def org_ld():
    a = SITE["address"]
    return {
        "@context": "https://schema.org", "@type": "Organization",
        "name": SITE["name"], "url": BASE + "/", "logo": abs_url("/img/logo.png?v=3"),
        "email": SITE["email"], "telephone": "+1-" + SITE["phone"],
        "@id": BASE + "/#organization",
        "description": "Canadian company in Mississauga, Ontario making natural dry soil amendments: meals, rock dusts, worm castings, compost and blends. Ships across Canada.",
        "slogan": "Grow great plants. Skip the guesswork.",
        "areaServed": {"@type": "Country", "name": "Canada"},
        "knowsAbout": ["natural dry amendments", "natural soil amendments", "bone meal", "crab meal", "feather meal", "kelp meal", "alfalfa meal", "worm castings", "NPK", "natural gardening in Canada"],
        "contactPoint": [{"@type": "ContactPoint", "contactType": "customer service", "telephone": "+1-" + SITE["phone"], "email": SITE["email"], "areaServed": "CA", "availableLanguage": ["English", "French"]}],
        "foundingDate": "2019",
        "address": {"@type": "PostalAddress", **({"streetAddress": a["street"]} if a.get("street", "").strip() else {}),
                    "addressLocality": a["city"], "addressRegion": a["region"], "addressCountry": a["country"]},
        "sameAs": [u for _, u in SITE["social"]],
    }


# ---------------------------------------------------------------- home
def item_ld(q):
    rows = price_rows(q["slug"])
    it = {"@type": "Product", "name": full_name(q), "url": abs_url(f"/products/{q['slug']}/"), "brand": {"@type": "Brand", "name": SITE["name"]}}
    if rows:
        it["offers"] = {"@type": "AggregateOffer", "priceCurrency": "CAD", "lowPrice": f"{min(x[1] for x in rows):.2f}", "highPrice": f"{max(x[1] for x in rows):.2f}", "offerCount": len(rows), "availability": "https://schema.org/InStock"}
    return it


def build_home():
    H = SITE["home"]
    ld = [org_ld(),
          {"@context": "https://schema.org", "@type": "WebSite", "name": SITE["name"], "url": BASE + "/", "inLanguage": "en-CA", "publisher": {"@id": BASE + "/#organization"}},
          {"@context": "https://schema.org", "@type": "ItemList", "name": "Natural dry amendments", "itemListElement": [
              {"@type": "ListItem", "position": i + 1, "name": full_name(q), "url": abs_url(f"/products/{q['slug']}/"), "item": item_ld(q)} for i, q in enumerate(PRODUCTS)]},
          {"@context": "https://schema.org", "@type": "FAQPage",
           "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in SITE["faq"]]}]
    out = head(H["title"], H["description"], "/", jsonld=ld)
    out += header(cycle=True)
    # hero
    out += f"""  <section class="hero">
    <div class="wrap">
      <div class="hero-top">
        <div>
          <h1>{H['h1']}</h1>
          <span class="tag">Premium quality, packaged in Mississauga, Ontario</span>
        </div>
        <div>
          <p class="lede">{esc(H['lede'])}</p>
          <div class="ctas">
            <a class="btn solid" href="/#products">Shop online</a>
            <a class="btn" href="/#buy">Find a store</a>
          </div>
        </div>
      </div>
      {room_html() if SITE.get('home_style', 'room') == 'room' else ring_html() if SITE.get('home_style') == 'ring' else rail_html()}
    </div>
  </section>
"""
    # simple guide: grouped by what the grower wants to achieve (a bag can appear under more than one goal)
    GUIDE = [
        ("All-in-one blends", "A balanced mix, ready to use", ["level-up", "flower-power"]),
        ("Nitrogen (N)", "For green, leafy growth", ["blood-meal", "feather-meal", "crab-meal", "alfalfa-meal"]),
        ("Phosphorus (P)", "For strong roots, blooms and fruit", ["bone-meal", "soft-rock-phosphate"]),
        ("Potassium (K)", "For plant strength and fruit quality", ["kelp-meal", "alfalfa-meal"]),
        ("Calcium, magnesium and trace minerals", "For soil structure, pH and plant health", ["oyster-shell-flour", "dolomite-lime", "gypsum", "basalt-rock-dust"]),
        ("Living soil", "Live biology and organic matter", ["worm-castings", "compost-blend"]),
    ]
    byslug = {p["slug"]: p for p in PRODUCTS}
    blocks = ""
    for title, desc, slugs in GUIDE:
        lis = ""
        for sl in slugs:
            p = byslug.get(sl)
            if not p:
                continue
            rows = price_rows(p["slug"])
            fr = f'<span class="gp">From ${min(x[1] for x in rows):,.2f}</span>' if rows else ""
            chip = "" if p.get("npk_label") else f'<span class="gk">{esc(npk_dash(p))}</span>'
            lis += (f'<li><a href="/products/{p["slug"]}/" style="--accent:{p["accent"]}"><span class="gd" aria-hidden="true"></span>'
                    f'<span class="gn"><span class="nm">{name_html(p)} {chip}</span><span class="gu">{esc(p.get("use", ""))}</span></span>{fr}</a></li>')
        if lis:
            blocks += f'<div class="gblock"><h3>{esc(title)}</h3><p class="gdesc">{esc(desc)}</p><ul>{lis}</ul></div>'
    sp = next((b for b in SITE["blends"] if b["id"] == "starter-pack"), None)
    if sp:
        kit = [("Level Up 3-3-3", "level-up"), ("Flower Power 2-6-4", "flower-power"), ("Kelp Meal", "kelp-meal"), ("Alfalfa Meal", "alfalfa-meal"), ("Compost", "compost-blend"), ("Worm Castings", "worm-castings")]
        items = "".join((f'<li><a href="/products/{sl}/">{esc(n)}</a></li>' if sl else f"<li>{esc(n)}</li>") for n, sl in kit)
        kitblock = (f'<div class="gblock"><h3>Starter kit</h3><p class="gdesc">Everything in one box, for new gardeners</p><ul>'
                    f'<li><a href="/products/super-starter-pack/" style="--accent:{sp["accent"]}"><span class="gd" aria-hidden="true"></span><span class="gn"><span class="nm"><b>Super Starter</b> <i>Pack</i></span>'
                    f'<span class="gu">{esc(sp["tagline"])} Kit sizes: 2 lb{" now, 5 lb coming soon" if soon_labels("super-starter-pack") else " and 5 lb"}.</span></span><span class="gp">{esc(kit_label(sp))}</span></a></li>'
                    f'<li class="kitin"><span class="gu">What comes in the kit</span><ul class="kitlist">{items}</ul></li></ul></div>')
        i = blocks.index('<div class="gblock"><h3>Nitrogen')
        blocks = blocks[:i] + kitblock + blocks[i:]
    out += f"""  <section id="deal" class="sec dealsec" hidden></section>
  <section id="products" class="sec">
    <div class="wrap">
      <h2>What do you want to achieve?</h2>
      <p class="lede">Pick the goal, then tap a bag to see the dose, ingredients and price. The numbers after a name are its nitrogen, phosphorus and potassium.</p>
      <div class="guide">{blocks}</div>
      {soon_band()}
    </div>
  </section>
"""
    # feeding calculator (the blends themselves are shown in the featured cards above)
    out += f"""  <section id="feed" class="sec">
    <div class="wrap">
      <div class="calc" id="calc">
        <h2>Feeding calculator</h2>
        <p class="lede">Works out how much of each blend to mix in for your pot. It scales the 1 tablespoon per gallon rate and the 5 gallon example from our product pages.</p>
        <div class="crow">
          <label for="gal">Pot size in gallons</label>
          <input id="gal" type="number" min="1" max="100" step="1" value="5" inputmode="numeric">
          <div class="langs" role="group" aria-label="Growth stage">
            <button type="button" id="st-veg" aria-pressed="true">Vegetative</button>
            <button type="button" id="st-flo" aria-pressed="false">Flowering</button>
          </div>
        </div>
        <div class="cout" aria-live="polite">
          <div><span class="big" id="c-lu">3</span><span>tbsp Level Up 3-3-3</span></div>
          <div><span class="big" id="c-fp">2</span><span>tbsp Flower Power 2-6-4</span></div>
        </div>
        <p class="store">Mix into the soil and water in. <a href="/soil-calculator/">Open the full product calculator</a></p>
      </div>
    </div>
  </section>
"""
    # buy
    PROV = ["Ontario", "British Columbia", "Alberta", "Saskatchewan", "Manitoba", "Quebec", "New Brunswick", "Nova Scotia", "Prince Edward Island", "Newfoundland and Labrador", "Yukon", "Northwest Territories", "Nunavut"]
    byprov = {}
    for s_ in SITE["stores"]:
        byprov.setdefault(s_.get("province", "Ontario"), []).append(s_)
    stores = ""
    for pv in sorted(byprov, key=lambda x: PROV.index(x) if x in PROV else 99):
        cards = ""
        for s_ in sorted(byprov[pv], key=lambda x: x["name"]):
            host = re.sub(r"^https?://(www\.)?|/.*$", "", s_["url"]) if s_.get("url") else ""
            extra = (f'<span class="sx">Hours: {esc(s_["hours"])}</span>' if s_.get("hours") else "") + (f'<span class="sx">Carries: {esc(s_["carries"])}</span>' if s_.get("carries") else "")
            name = (f'<a class="sname" href="{esc(s_["url"])}" target="_blank" rel="noopener">{esc(s_["name"])}</a>' if s_.get("url") else f'<span class="sname">{esc(s_["name"])}</span>')
            tel = f'<a class="stel" href="tel:{re.sub(r"[^0-9+]", "", s_["phone"])}">{esc(s_["phone"])}</a>' if s_.get("phone") else ""
            go = f'<span class="sgo" aria-hidden="true">Visit {esc(host)} &#8594;</span>' if host else ""
            cards += f'<li class="scard"><strong>{name}</strong><span class="sx">{esc(s_["address"])}</span>{extra}{tel}{go}</li>'
        stores += f'<div class="prov"><h4>{esc(pv)}</h4><ul class="stores">{cards}</ul></div>'
    out += f"""  <section id="buy" class="sec">
    <div class="wrap buy">
      <div>
        <h2>Where to buy</h2>
        <p class="lede">Order online and we ship within Canada. You can also pick up from a local shop.</p>
        <p class="ctas"><a class="btn solid" href="/#products">Shop online</a></p>
      </div>
      <div>
        <h3 class="subh">Local shops by province</h3>
        {stores}
        <p class="store">Want to stock Mario's Super Soil? Email {esc(SITE['email'])}.</p>
      </div>
    </div>
  </section>
"""
    # about
    def _rv_card(q, c, r=None):
        g = '<span class="rv-g">Google review</span>' if "Google review" in c else '<span class="rv-g">Customer</span>'
        who = esc(c.replace(", Google review", ""))
        stars = (f'<span class="rv-stars" role="img" aria-label="{r} out of 5 stars">' + "\u2605" * r + "</span>") if r else ""
        body = f'<blockquote><p>{esc(q)}</p></blockquote>' if q else ""
        return f'<li><figure class="rv-card{" rv-bare" if not q else ""}">{g}{body}{stars}<figcaption>{who}</figcaption></figure></li>'
    _rv_set = "".join(_rv_card(*x) for x in SITE["quotes"])
    _gr = SITE.get("google_reviews")
    _rv_sum = (f'<p class="rv-sum"><span class="rv-stars" aria-hidden="true">\u2605\u2605\u2605\u2605\u2605</span> {esc(str(_gr["rating"]))} out of 5 from {_gr["count"]} Google reviews</p>' if _gr else "")
    quotes = (f'<div class="rail rvrail" id="rvrail">'
              f'<div class="railbar"><div><h3 class="rv-h">What customers say</h3>{_rv_sum}</div>'
              f'<div class="railbtns"><a class="btn rv-gbtn" href="https://g.page/r/CecEG2eLNfmfEAE/review" target="_blank" rel="noopener">Review us on Google</a>'
              f'<button type="button" class="rbtn" data-dir="-1" aria-label="Scroll reviews left">&#8592;</button><button type="button" class="rbtn" data-dir="1" aria-label="Scroll reviews right">&#8594;</button></div></div>'
              f'<div class="railtrack rvtrack" tabindex="0" aria-label="Customer reviews. Scroll sideways to see more."><ul class="rvrow">{_rv_set}</ul></div>'
              f'<p class="railhint">Moves on its own. Hover or touch to stop it, or swipe.</p></div>'
              f'<script src="/assets/quotes.js?v=1" defer></script>')
    out += f"""  <section id="mission" class="sec">
    <div class="wrap">
      <div class="mission">
        <h2>Our story</h2>
        <div>
          <p>Mario's Super Soil started in 2019 as a basement operation in Mississauga, Ontario. We began by experimenting with synthetic nutrients for growing cannabis, then moved to natural gardening because it fit our values better.</p>
          <p>We found that high costs and limited availability kept natural dry amendments out of reach for many growers, so we set out to make them accessible, affordable and effective. We also want to encourage younger people to take up gardening as a life skill.</p>
          <p>We believe nature provides the best path to plant health, helping gardeners of all levels cultivate a vibrant, sustainable future, one garden at a time.</p>
          <ul class="pledges">
            <li>100% natural, no synthetic chemicals</li>
            <li>Low usage rates: 1 tablespoon per gallon for Level Up and Flower Power</li>
            <li>Reusable bags</li>
            <li>Used by home gardeners and commercial farmers</li>
          </ul>
        </div>
      </div>
      <div class="rv-wrap">{quotes}</div>
    </div>
  </section>
"""
    # social: follow links, plus a live Instagram feed once a feed id is set in data/site.json
    fid = (SITE.get("instagram_feed_id") or "").strip()
    follow = "".join(f'<a class="btn" href="{esc(u)}" target="_blank" rel="noopener">{esc(n)}</a>' for n, u in SITE["social"])
    feed = (f'<div class="igfeed" id="igfeed" data-feed="{esc(fid)}"><noscript><p><a href="{esc(SITE["social"][0][1])}">See our posts on Instagram</a></p></noscript></div>' if fid else "")
    out += f"""  <section id="social" class="sec">
    <div class="wrap">
      <h2>Follow along</h2>
      <p class="lede">Grow tips, new products and what is happening at Mario's Super Soil.</p>
      {feed}
      <p class="ctas" style="margin-top:20px">{follow}</p>
    </div>
  </section>
"""
    # guides
    out += """  <section id="guides" class="sec">
    <div class="wrap">
      <h2>Learn before you grow</h2>
      <p class="lede">Plain-language guides to natural dry amendments in Canada.</p>
      <ul class="gl">""" + "".join(f'<li><a href="/guides/{g["slug"]}/"><strong>{esc(g["h1"][0])} {esc(g["h1"][1])}</strong></a><br>{esc(g["short"])}</li>' for g in guides()) + """</ul>
      <p>Latest from the blog: """ + "".join(f'<a href="/blog/{b["slug"]}/">{esc(b["h1"][0])} {esc(b["h1"][1])}</a>' for b in blog_posts()[:1]) + """. <a href="/blog/">See all posts</a>.</p>
    </div>
  </section>
"""
    # faq
    faq = "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in SITE["faq"])
    out += f"""  <section id="faq" class="sec">
    <div class="wrap">
      <h2>Questions</h2>
      <div class="faq">{faq}</div>
    </div>
  </section>
"""
    # contact
    hours = "".join(f"<dt>{esc(d)}</dt><dd>{esc(t)}</dd>" for d, t in SITE["hours"])
    social = "".join(f'<li><a href="{esc(u)}" target="_blank" rel="noopener">{esc(n)}</a></li>' for n, u in SITE["social"])
    a = SITE["address"]
    out += f"""  <section id="contact" class="sec contact">
    <div class="wrap cgrid">
      <div>
        <h2>Contact</h2>
        <p class="lede">Questions about which product to use, or how much? Get in touch.</p>
        <div class="row">
          <span class="mail" id="mail">{esc(SITE['email'])}</span>
          <button class="btn" type="button" id="copy">Copy email</button>
        </div>
        <p class="site">{esc(SITE['phone'])}<br>{(esc(a['street']) + ', ') if a.get('street', '').strip() else ''}{esc(a['city'])}, Ontario</p>
        <p class="site">Local pickup in Mississauga is by arrangement. Call or email us to set it up.</p>
      </div>
      <div>
        <h3 class="subh">Hours</h3>
        <dl class="hours">{hours}</dl>
        <h3 class="subh">Follow along</h3>
        <ul class="social">{social}</ul>
        <p class="store"><a href="{esc(SITE['links']['newsletter'])}" target="_blank" rel="noopener">Sign up for deals and gardening tips</a></p>
      </div>
    </div>
  </section>
"""
    out += footer()
    return out


# ---------------------------------------------------------------- product page
def _num_value(v):
    """Keep only analysis values that are real numbers; 'about 4%' is shown as a minimum, '4%'."""
    v = re.sub(r"^about\s+", "", str(v).strip(), flags=re.I)
    return v if re.match(r"^\d", v) else ""

def analysis_html(p):
    """Typical analysis (switch heading to Guaranteed Analysis (minimum) once lab results are in): full nutrient names, no 0% lines, no un-numbered nutrients."""
    n, ph, k = p["npk"]
    rows = []
    def row(en, fr, val, sub=False):
        rows.append(f'<dt>{esc(en)} <small lang="fr">{esc(fr)}</small></dt><dd>{esc(val)}</dd>')
    if not p.get("macro_note"):
        if n: row("Total Nitrogen (N)", "Azote total (N)", f"{n}%")
        if ph: row("Available Phosphoric Acid (P\u2082O\u2085)", "Acide phosphorique assimilable (P\u2082O\u2085)", f"{ph}%")
        if k: row("Soluble Potash (K\u2082O)", "Potasse soluble (K\u2082O)", f"{k}%")
    micro = [(en, fr, _num_value(val)) for en, fr, val in p["micro"]]
    micro = [m for m in micro if m[2]]
    names = {"Calcium (Ca)": "Calcium (Ca)", "Magnesium (Mg)": "Magnesium (Mg)", "Sulfur (S)": "Sulphur (S)"}
    for key in ("Calcium (Ca)", "Magnesium (Mg)", "Sulfur (S)"):
        for en, fr, val in micro:
            if en == key: row(names[key], fr, val)
    micro = [m for m in micro if m[0] not in names]
    minerals = [m for m in micro if m[0] in ("Silicon (Si)", "Potassium (K)")]
    trace = [m for m in micro if m not in minerals]
    if trace:
        rows.append('<dt class="sub">Micronutrients <small lang="fr">Micronutriments</small></dt><dd class="sub"></dd>')
        for en, fr, val in trace: row(en, fr, val)
    if minerals:
        rows.append('<dt class="sub">Other minerals <small lang="fr">Autres min\u00e9raux</small></dt><dd class="sub"></dd>')
        for en, fr, val in minerals: row(en, fr, val)
    if not rows:
        rows.append('<dt>No nutrient guarantee <small lang="fr">Aucune garantie d\u2019\u00e9l\u00e9ments nutritifs</small></dt><dd></dd>')
    derived = ""
    if p.get("derived"):
        derived = f'<p class="store">Derived from: {esc(p["derived"][0])} <small lang="fr">D\u00e9riv\u00e9 de : {esc(p["derived"][1])}</small></p>'
    warn = ""
    if p.get("warn"):
        warn = f'<p class="store"><strong>Warning:</strong> {esc(p["warn"][0])}</p><p class="store" lang="fr"><strong>Avertissement :</strong> {esc(p["warn"][1])}</p>'
    return "".join(rows), derived, warn


def build_product(p):
    path = f"/products/{p['slug']}/"
    others = [q for q in PRODUCTS if q["slug"] != p["slug"]]
    rows = price_rows(p["slug"])
    offers = ({"@type": "AggregateOffer", "priceCurrency": "CAD", "lowPrice": f"{min(x[1] for x in rows):.2f}",
               "highPrice": f"{max(x[1] for x in rows):.2f}", "offerCount": len(rows), "url": abs_url(path)} if rows else None)
    ld = [org_ld(),
          {"@context": "https://schema.org", "@type": "Product", **({"offers": offers} if offers else {}),
           "name": full_name(p), "description": p["meta"], "url": abs_url(path),
           "image": [abs_url(f"/img/{p['f']}-front.webp?v=2"), abs_url(f"/img/{p['f']}-back.webp?v=2")],
           "brand": {"@type": "Brand", "name": SITE["name"]}, "category": "Natural dry amendment",
           "size": ", ".join(p["sizes"]),
           "countryOfOrigin": {"@type": "Country", "name": "Canada"}},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
              {"@type": "ListItem", "position": 2, "name": "Products", "item": BASE + "/#products"},
              {"@type": "ListItem", "position": 3, "name": plain_name(p), "item": abs_url(path)}]}]
    size_opts = ''.join(f'<option value="{esc(size_key(x))}">{esc(x)}</option>' for x in p['sizes'])
    out = head(p["title"], p["meta"], path, og_image=f"/img/{p['f']}-front.webp?v=2", jsonld=ld)
    out += header(accent=p["accent"])
    ben = "".join(f'<li><img src="/img/ic-{p["f"]}-{i + 1}.webp" alt="" width="60" height="60" loading="lazy"><span>{esc(t)}</span></li>'
                  for i, t in enumerate(p["ben"]))
    desc = "".join(f"<p>{esc(d)}</p>" for d in p["desc"])
    ing, derived_html, warn_html = analysis_html(p)
    more = "".join(picker_item(q) for q in others)
    out += f"""  <section class="pdp" style="--accent:{p['accent']}">
    <div class="wrap">
      <nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> / <a href="/#products">Products</a> / <span aria-current="page">{esc(plain_name(p))}</span></nav>
      <div class="viewer">
        <div class="stage">
          <div class="glow"><div class="pair">
            <img src="/img/{p['f']}-front.webp?v=2" width="380" height="560" alt="{esc(full_name(p))} natural dry amendment stand-up pouch, front">
            <img src="/img/{p['f']}-back.webp?v=2" width="380" height="560" loading="lazy" alt="Back of the {esc(plain_name(p))} pouch with ingredients and directions">
          </div></div>
        </div>
        <div class="info">
          <h1 class="nm">{name_html(p)}</h1>
          <span class="pq">Premium quality</span>
          <div class="npkline"><span class="big{" lab" if p.get("npk_label") else ""}">{esc(npk_text(p))}</span><span class="net">Sizes: {esc(sizes_text(p))}</span></div>
          {price_line(p)}
          {('<p class="store">' + esc(p['size_note']) + '</p>') if p.get('size_note') else ''}
          <div class="desc">{desc}</div>
          <ul class="benefits">{ben}</ul>
          <div class="facts">
            <div><h2>Typical Analysis <small lang="fr">Analyse typique</small></h2><dl>{ing}</dl>{derived_html}</div>
            <div><h2>How to use <small lang="fr">Comment utiliser</small></h2><p>{esc(p['how_en'])}</p><p lang="fr">{esc(p['how_fr'])}</p></div>
          </div>
          {warn_html}<p class="store">Store in a cool, dry place, away from moisture.</p>
          <div class="shopbox" id="buy-box" data-slug="{esc(p['slug'])}">
            <div class="buyrow">
              <div><label for="buy-size">Size</label><select id="buy-size">{size_opts}</select></div>
              <div><label for="buy-qty">Quantity</label><input id="buy-qty" type="number" min="1" max="20" value="1" inputmode="numeric"></div>
            </div>
            <p class="buyprice" id="buy-price" aria-live="polite">Choose a size</p>
            <button class="btn solid" type="button" id="buy-add">Add to cart</button>
            <p class="buymsg" id="buy-msg" role="status" aria-live="polite"></p>
          </div>
          <p class="ctas"><a class="btn" href="/#buy">Find a local shop</a></p>
        </div>
      </div>
    </div>
  </section>
  <section class="sec" id="reviews" data-slug="{esc(p['slug'])}">
    <div class="wrap">
      <h2>Customer reviews</h2>
      <p id="rv-summary" aria-live="polite">Loading reviews...</p>
      <div id="rv-list"></div>
      <p><button class="btn" type="button" id="rv-open">Write a review</button></p>
      <div class="rvgate" id="rv-gate" hidden></div>
      <form class="rvform" id="rv-form" hidden>
        <div><label for="rv-name">Your name</label><input id="rv-name" type="text" maxlength="40" required autocomplete="given-name"></div>
        <div><label for="rv-rating">Rating</label><select id="rv-rating" name="rating" required><option value="">Choose</option><option value="5">5 stars - Excellent</option><option value="4">4 stars - Good</option><option value="3">3 stars - Okay</option><option value="2">2 stars - Poor</option><option value="1">1 star - Bad</option></select></div>
        <div><label for="rv-title">Headline (optional)</label><input id="rv-title" type="text" maxlength="80"></div>
        <div><label for="rv-text">Your review</label><textarea id="rv-text" maxlength="1000" required></textarea></div>
        <input class="hp" id="rv-hp" type="text" tabindex="-1" autocomplete="off" aria-hidden="true">
        <div><button class="btn solid" type="submit">Send review</button></div>
      </form>
      {google_review()}
      <p class="rv-msg" id="rv-msg" role="status"></p>
    </div>
  </section>
  <script src="/assets/reviews.js?v=3" defer></script>
  <section class="sec">
    <div class="wrap">
      <h2>More from Mario's Super Soil</h2>
      <p>New to natural dry amendments? Read our <a href="/guides/organic-soil-amendments-canada/">Canadian guide</a> or <a href="/guides/npk-organic-gardening/">NPK explained</a>.</p>
      <ul class="picker five" aria-label="Other products">{more}</ul>
    </div>
  </section>
"""
    out += footer()
    return out


def build_calculator():
    title = "Natural Amendment Calculator for Gardens | Mario's Super Soil"
    desc = "Free natural amendment calculator. Pick your plant, bed size or pot size and growing zone to get amounts of Mario's Super Soil amendments to use."
    path = "/soil-calculator/"
    ld = [{"@context": "https://schema.org", "@type": "WebApplication", "name": "Soil Amendment Calculator",
           "url": abs_url(path), "description": desc, "applicationCategory": "LifestyleApplication",
           "operatingSystem": "Any", "inLanguage": "en-CA",
           "publisher": {"@type": "Organization", "name": SITE["name"], "url": BASE}},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
              {"@type": "ListItem", "position": 2, "name": "Soil amendment calculator", "item": abs_url(path)}]}]
    out = head(title, desc, path, jsonld=ld).replace('<link rel="stylesheet" href="/assets/style.css?v=81">', '<link rel="stylesheet" href="/assets/style.css?v=18">\n<link rel="stylesheet" href="/assets/calculator.css">')
    out += header()
    body = (ROOT / "data/calculator-body.inc").read_text()
    out += f"""  <section class="sec"><div class="wrap">
    <h1 class="nm" style="font-size:clamp(40px,7vw,88px)"><b>Soil amendment</b> <i>calculator</i></h1>
    <p class="lede" style="margin-bottom:32px">Tell us what you are growing, the size of your bed or pot and where you are in Canada. The calculator shows how much of each Mario's Super Soil natural amendment to use, with a planting and feeding calendar for your zone.</p>
    <div class="calc-panel">
{body}    </div>
    <p class="lede" style="margin-top:28px">Amounts are a guide based on the label rates. Read the bag for full directions. Worm castings and compost are sold in litres, not by weight, because the weight changes with moisture (the 2.5 L bag is about 3.5 lb). Every product is also on the <a href="/#products">products list</a>.</p>
  </div></section>
<script src="/assets/calculator.js" defer></script>
"""
    out += footer()
    return out


def build_drmario():
    title = "Plant Dr. Mario: Free Plant Problem Diagnosis from a Photo"
    desc = "Upload a photo of your plant and get a free AI diagnosis of yellow leaves, spots and other problems, with natural amendments that may help."
    path = "/plant-drmario/"
    ld = [{"@context": "https://schema.org", "@type": "WebApplication", "name": "Plant Dr. Mario",
           "url": abs_url(path), "description": desc, "applicationCategory": "LifestyleApplication",
           "operatingSystem": "Any", "inLanguage": "en-CA",
           "publisher": {"@type": "Organization", "name": SITE["name"], "url": BASE}},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
              {"@type": "ListItem", "position": 2, "name": "Plant Dr. Mario", "item": abs_url(path)}]}]
    out = head(title, desc, path, jsonld=ld).replace('<link rel="stylesheet" href="/assets/style.css?v=81">', '<link rel="stylesheet" href="/assets/style.css?v=18">\n<link rel="stylesheet" href="/assets/drmario.css?v=1">')
    out += header()
    out += """  <section class="sec"><div class="wrap">
    <h1 class="nm" style="font-size:clamp(40px,7vw,88px)"><b>Plant</b> <i>Dr. Mario</i></h1>
    <p class="lede" style="margin-bottom:32px">Yellow leaves? Spots? Drooping? Take a photo of your plant and Dr. Mario will tell you what is most likely wrong and which Mario's Super Soil natural amendments may help. Free, and it works on phones and computers.</p>
    <div class="dm" id="dm"><div class="dm-card">
      <div id="dm-form">
        <div class="dm-drop" id="dm-drop">
          <div class="dm-big">Add a photo of your plant</div>
          <p>Show the whole plant, plus a close-up of the leaves that look wrong. Up to 3 photos.</p>
          <div class="dm-actions">
            <button class="btn solid" type="button" id="dm-btn-cam">Take a photo</button>
            <button class="btn" type="button" id="dm-btn-pick">Choose from files</button>
          </div>
          <p style="margin-top:14px;font-size:14px">On a computer you can also drag photos here.</p>
          <input class="dm-file" type="file" id="dm-camera" accept="image/*" capture="environment" tabindex="-1" aria-hidden="true">
          <input class="dm-file" type="file" id="dm-files" accept="image/*,.heic,.heif" multiple tabindex="-1" aria-hidden="true">
        </div>
        <ul class="dm-thumbs" id="dm-thumbs" aria-label="Your photos"></ul>
        <div class="dm-fields">
          <div class="dm-row">
            <div><label for="dm-plant">Plant (optional)</label><input id="dm-plant" type="text" maxlength="80" placeholder="For example: tomato, monstera, rose" autocomplete="off"></div>
            <div><label for="dm-where">Where is it growing? (optional)</label><select id="dm-where"><option value="">Not sure</option><option value="outdoor">Outdoor garden</option><option value="container">Outdoor pot or planter</option><option value="indoor">Indoors</option><option value="greenhouse">Greenhouse</option></select></div>
          </div>
          <div><label for="dm-note">What have you noticed? (optional)</label><textarea id="dm-note" maxlength="600" placeholder="For example: lower leaves turning yellow for two weeks, watering every 3 days"></textarea></div>
        </div>
        <div class="dm-msg" id="dm-msg" role="alert"></div>
        <div class="dm-go"><button class="btn solid" type="button" id="dm-go" disabled>Diagnose my plant</button></div>
      </div>
      <div class="dm-busy" id="dm-busy" role="status" aria-live="polite"><div class="dm-spin"></div><p class="lede" style="margin:0 auto">Dr. Mario is looking at your plant. This takes about 15 seconds.</p></div>
      <div class="dm-res" id="dm-res" aria-live="polite"></div>
    </div></div>
    <p class="lede" style="margin-top:28px">Photos are sent to an AI service to get your diagnosis and are not saved on this site. For amounts, follow the bag or use the <a href="/soil-calculator/">soil amendment calculator</a>.</p>
  </div></section>
<script src="/assets/drmario.js?v=1" defer></script>
"""
    out += footer()
    return out


def build_cart():
    out = head("Your cart | Mario's Super Soil", "Review your Mario's Super Soil order and check out securely.", "/cart/", noindex=True)
    out += header()
    out += """  <section class="sec"><div class="wrap">
    <h1 class="nm" style="font-size:clamp(40px,7vw,88px)"><b>Your</b> <i>cart</i></h1>
    <div id="cart-root" class="cartbox"><p class="lede">Loading your cart...</p></div>
    <p class="lede" style="margin-top:24px">Prices are in Canadian dollars. Shipping and tax are shown at checkout. Delivery takes 2 to 10 business days. Payment is handled securely by Stripe; we never see your card number. See our <a href="/shipping-returns/">shipping and returns</a> policy.</p>
  </div></section>
"""
    out += footer()
    return out


def build_order_complete():
    out = head("Order received | Mario's Super Soil", "Thank you for your Mario's Super Soil order.", "/order-complete/", noindex=True)
    out += header()
    out += """  <section class="sec"><div class="wrap">
    <h1 class="nm" style="font-size:clamp(40px,7vw,88px)"><b>Thank</b> <i>you</i></h1>
    <p class="lede" id="order-done">Your order has been received. Stripe will email your receipt. Questions? Email <a href="mailto:__EMAIL__">__EMAIL__</a> or call __PHONE__.</p>
    <p class="ctas" style="margin-top:28px"><a class="btn solid" href="/">Back to the home page</a></p>
    __GR__
  </div></section>
<script>try{if(/[?&]pickup=1/.test(location.search)){var d=document.getElementById('order-done');if(d)d.textContent='Your pickup order has been received. Stripe will email your receipt, and we will email you the pickup address and times when your order is ready. Questions? Call __PHONE__ or email __EMAIL__.';}}catch(e){}</script>
""".replace("__GR__", google_review()).replace("__EMAIL__", SITE["email"]).replace("__PHONE__", SITE["phone"])
    out += footer()
    return out


def build_partner():
    out = head("Partner login | Mario's Super Soil", "Partners: see how many orders your code has brought in and what you have earned.", "/partner/", noindex=True)
    out += header()
    out += """  <section class="sec"><div class="wrap">
    <h1 class="nm" style="font-size:clamp(40px,7vw,88px)"><b>Partner</b> <i>login</i></h1>
    <style>.acct-order{border:1px solid var(--line);border-radius:14px;padding:18px 20px;margin:14px 0;max-width:720px}.acct-head{display:flex;flex-wrap:wrap;gap:8px 16px;justify-content:space-between;align-items:center}.acct-pill{border:1px solid var(--line);border-radius:99px;padding:2px 12px;font-size:13px}.acct-pill.ok{border-color:#2f7d32;color:#2f7d32}.acct-track{margin:8px 0 0;font-size:15px}.pt-stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px;margin:14px 0}.pt-stat{border:1px solid var(--line);border-radius:10px;padding:10px 12px}.pt-stat span{display:block;font-size:12px;letter-spacing:.08em;text-transform:uppercase;opacity:.75}.pt-stat strong{font-size:22px}.pt-row{display:flex;flex-wrap:wrap;justify-content:space-between;gap:4px 12px;padding:10px 0;border-top:1px solid var(--line);font-size:15px}.pt-row div{display:flex;flex-direction:column;gap:2px}.pt-r{text-align:right}.acct-links{display:flex;flex-wrap:wrap;gap:10px}</style>
    <div id="pt-login">
      <p class="lede">For people who share a Mario&rsquo;s Super Soil code. See how many orders your code has brought in and what you have earned. There is no password: we email you a 6-digit code. Use the email address we have set up for your code.</p>
      <form class="wsform" id="pt-form-email">
        <div><label for="pt-email">Your partner email</label><input id="pt-email" type="email" maxlength="120" required autocomplete="email"></div>
        <div><button class="btn solid" type="submit">Email me a code</button></div>
        <p class="ws-note" style="font-size:14px;opacity:.8;max-width:520px">By logging in you are automatically added to our email list for sale alerts, planting tips and restock reminders. You can unsubscribe at any time with the link in every email.</p>
      </form>
      <form class="wsform" id="pt-form-code" hidden>
        <div><label for="pt-code">6-digit code from your email</label><input id="pt-code" type="text" inputmode="numeric" pattern="[0-9]{6}" maxlength="6" required autocomplete="one-time-code"></div>
        <div class="acct-links"><button class="btn solid" type="submit">Log in</button><button class="btn" type="button" id="pt-resend">Send a new code</button><button class="btn" type="button" id="pt-change">Use a different email</button></div>
      </form>
    </div>
    <div id="pt-box" hidden>
      <div id="pt-list"></div>
      <p class="ctas" style="margin-top:24px"><button class="btn" type="button" id="pt-logout">Log out</button></p>
      <p style="margin-top:14px;font-size:14px;opacity:.8">Sales are what customers paid for products after the discount, not shipping or tax. Refunded amounts come off. We do not show customer names or details.</p>
    </div>
    <p class="ws-msg" id="pt-msg" role="status"></p>
    <p style="margin-top:18px">Questions? Email <a href="mailto:__EMAIL__">__EMAIL__</a>.</p>
  </div></section>
<script src="/assets/partner.js?v=3" defer></script>
""".replace("__EMAIL__", SITE["email"])
    out += footer()
    return out


def build_account():
    out = head("My account | Mario's Super Soil", "Log in to see your past Mario's Super Soil orders.", "/account/", noindex=True)
    out += header()
    out += """  <section class="sec"><div class="wrap">
    <h1 class="nm" style="font-size:clamp(40px,7vw,88px)"><b>My</b> <i>account</i></h1>
    <style>.acct-order{border:1px solid var(--line);border-radius:14px;padding:18px 20px;margin:14px 0;max-width:720px}.acct-head{display:flex;flex-wrap:wrap;gap:8px 16px;justify-content:space-between;align-items:center}.acct-pill{font:500 13px/1 var(--text);letter-spacing:.06em;text-transform:uppercase;padding:6px 10px;border-radius:99px;border:1px solid var(--line);color:var(--muted)}.acct-pill.ok{color:var(--leaf);border-color:var(--leaf)}.acct-items{margin:12px 0 8px;padding-left:20px}.acct-total,.acct-track{margin:6px 0}.acct-reward{max-width:720px;padding:12px 16px;border:1px solid var(--leaf);border-radius:12px}.acct-tiernote{margin:8px 0}.acct-bar{height:10px;border-radius:99px;border:1px solid var(--line);overflow:hidden;margin:8px 0}.acct-bar span{display:block;height:100%;background:var(--leaf)}.acct-tiers{margin:10px 0;padding-left:20px}.acct-tiers .on{font-weight:700;color:var(--leaf)}#acct-list{margin-top:18px}.acct-links{display:flex;flex-wrap:wrap;gap:12px;margin-top:6px}.acct-refer{border:1px solid var(--line);border-radius:14px;padding:18px 20px;margin:18px 0;max-width:720px}.acct-store{border:2px solid #8be36c;background:rgba(139,227,108,.08);border-radius:14px;padding:20px 22px;margin:18px 0;max-width:720px}.acct-store .big{display:block;font-family:Anton,sans-serif;font-size:1.7rem;letter-spacing:.02em;text-transform:uppercase;color:#8be36c;line-height:1.1;margin-bottom:6px}.acct-store .rc{display:inline-block;font-family:Anton,sans-serif;font-size:1.4rem;letter-spacing:.08em;border:1px dashed #8be36c;border-radius:8px;padding:6px 14px;margin:4px 0 8px}.acct-store .step{margin:4px 0}.acct-refer .rc{display:inline-block;font:700 28px/1 Oswald,sans-serif;letter-spacing:.08em;padding:10px 16px;border:2px dashed #8be36c;border-radius:10px;margin:8px 0}.acct-refer p{margin:6px 0}</style>
    <div id="acct-login">
      <p class="lede">Log in to get your personal friend code and see your orders and tracking. No order needed and no password: we email you a 6-digit code, and your account is created the first time you log in.</p>
      <form class="wsform" id="acct-form-email">
        <div><label for="acct-email">Your email</label><input id="acct-email" type="email" maxlength="120" required autocomplete="email"></div>
        <div><button class="btn solid" type="submit">Email me a code</button></div>
      </form>
      <form class="wsform" id="acct-form-code" hidden>
        <div><label for="acct-code">6-digit code from your email</label><input id="acct-code" type="text" inputmode="numeric" pattern="[0-9]{6}" maxlength="6" required autocomplete="one-time-code"></div>
        <div class="acct-links"><button class="btn solid" type="submit">Log in</button><button class="btn" type="button" id="acct-resend">Send a new code</button><button class="btn" type="button" id="acct-change">Use a different email</button></div>
      </form>
    </div>
    <div id="acct-orders" hidden>
      <p class="lede" id="acct-hello"></p>
      <p id="acct-count"></p>
      <p class="acct-reward" id="acct-reward" hidden></p>
      <div class="acct-store" id="acct-store" hidden></div>
      <div class="acct-refer" id="acct-refer" hidden></div>
      <div id="acct-list"></div>
      <p class="ctas" style="margin-top:24px"><button class="btn" type="button" id="acct-logout">Log out</button> <a class="btn solid" href="/#products">Shop again</a></p>
    </div>
    <p class="ws-msg" id="acct-msg" role="status"></p>
    <p style="margin-top:18px">Questions about an order? Email <a href="mailto:__EMAIL__">__EMAIL__</a> or call __PHONE__.</p>
  </div></section>
<script src="/assets/account.js?v=10" defer></script>
""".replace("__EMAIL__", SITE["email"]).replace("__PHONE__", SITE["phone"])
    out += footer()
    return out


def build_admin():
    out = head("Owner admin | Mario's Super Soil", "Owner admin page.", "/admin/", noindex=True).replace('<link rel="stylesheet" href="/assets/style.css?v=81">', '<link rel="stylesheet" href="/assets/style.css?v=18">\n<link rel="stylesheet" href="/assets/owner.css?v=2">')
    out = out.replace('<meta name="robots" content="noindex, nofollow">\n', '').replace('<meta name="viewport"', '<meta name="robots" content="noindex, nofollow">\n<meta name="viewport"', 1) if 'noindex' not in out else out
    out += header()
    out += """  <section class="sec"><div class="wrap">
    <h1 class="nm" style="font-size:clamp(36px,6vw,72px)"><b>Owner</b> <i>admin</i></h1>
    <p id="own-ver" style="color:#a7a7a3;font:14px sans-serif;margin:6px 0">Admin page build 16</p>
    <div class="own" id="own-root"><p class="lede">Loading...</p>
    <form id="own-static" style="display:none;max-width:420px;padding:22px;border:2px solid #d8c98b;border-radius:14px;background:#1b1b1d;color:#fff">
      <h2 style="margin:0 0 12px;font:700 28px sans-serif;color:#fff">Owner login</h2>
      <label for="own-pw" style="display:block;margin-bottom:6px;color:#fff;font:600 16px sans-serif">Password</label>
      <input id="own-pw" type="password" autocomplete="current-password" placeholder="Type your password here" style="display:block;width:100%;box-sizing:border-box;padding:12px;font-size:18px;background:#fff;color:#000;border:2px solid #d8c98b;border-radius:8px">
      <button id="own-go" type="submit" style="margin-top:14px;padding:12px 22px;font-size:18px;font-weight:700;background:#7fc66a;color:#000;border:0;border-radius:6px;cursor:pointer">Log in</button>
      <p id="own-msg" style="color:#ffb4a8;margin:10px 0 0;font:16px sans-serif"></p>
    </form></div>
  </div></section>
<script src="/assets/owner-app.js?v=17" defer></script>
"""
    out += footer()
    return out


def contact_block():
    a = SITE["address"]
    hrs = "".join(f"<li>{esc(d)}: {esc(h)}</li>" for d, h in SITE["hours"])
    return f"""<p>Email <a href="mailto:{esc(SITE['email'])}">{esc(SITE['email'])}</a> or call <a href="tel:{esc(SITE['phone'].replace('-', ''))}">{esc(SITE['phone'])}</a>.</p><ul>{hrs}</ul>"""


def build_contact():
    title = "Contact Mario's Super Soil | Mississauga, Ontario"
    desc = "Contact Mario's Super Soil in Mississauga, Ontario. Phone, email, hours and social links for questions about natural soil amendments, orders and wholesale."
    path = "/contact/"
    ld = [{"@context": "https://schema.org", "@type": "ContactPage", "name": "Contact Mario's Super Soil", "url": abs_url(path), "mainEntity": {"@id": BASE + "/#organization"}},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
              {"@type": "ListItem", "position": 2, "name": "Contact", "item": abs_url(path)}]}]
    out = head(title, desc, path, jsonld=ld) + header()
    out += f"""  <section class="sec"><div class="wrap policy">
    <h1 class="nm" style="font-size:clamp(40px,7vw,88px)"><b>Contact</b> <i>us</i></h1>
    <p>Questions about which product to use, an order, or wholesale? Call or email and we will help.</p>
    {contact_block()}
    </div></section>
"""
    out += footer()
    return out


def build_prices():
    title = "Prices | Natural Soil Amendments in CAD | Mario's Super Soil"
    desc = "Current prices in Canadian dollars for every Mario's Super Soil natural dry amendment, by bag size. Tax and shipping are shown at checkout."
    path = "/prices/"
    rows = ""
    for k, l in CATS:
        for p in PRODUCTS:
            if p.get("cat") != k: continue
            pr = price_rows(p["slug"], kg=True); soon = soon_labels(p["slug"])
            cells = " &middot; ".join([f"{esc(a)}: <strong>${v:,.2f}</strong>" for a, v in pr] + [f"{esc(s)}: coming soon" for s in soon]) or "Price coming soon"
            rows += f'<tr><td><a href="/products/{p["slug"]}/">{esc(full_name(p))}</a></td><td>{esc(l)}</td><td>{cells}</td></tr>\n'
    ld = [{"@context": "https://schema.org", "@type": "ItemList", "name": "Mario's Super Soil prices (CAD)", "itemListElement": [
              {"@type": "ListItem", "position": i + 1, "name": full_name(q), "url": abs_url(f"/products/{q['slug']}/"), "item": item_ld(q)} for i, q in enumerate(PRODUCTS)]},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
              {"@type": "ListItem", "position": 2, "name": "Prices", "item": abs_url(path)}]}]
    out = head(title, desc, path, jsonld=ld) + header()
    out += f"""  <section class="sec"><div class="wrap policy">
    <h1 class="nm" style="font-size:clamp(40px,7vw,88px)"><b>Prices</b> <i>(CAD)</i></h1>
    <p>All prices are in Canadian dollars. Tax and shipping are worked out at checkout. More products are coming soon.</p>
    <div style="overflow-x:auto"><table class="ptable"><thead><tr><th>Product</th><th>Type</th><th>Price by size</th></tr></thead><tbody>
{rows}</tbody></table></div>
    <p><a class="btn solid" href="/#products">Shop online</a></p>
    </div></section>
"""
    out += footer()
    return out


def build_privacy():
    title = "Privacy Policy | Mario's Super Soil"
    desc = "How Mario's Super Soil collects, uses and protects your personal information when you shop, sign up for emails, use Plant Dr. Mario or apply for wholesale."
    path = "/privacy/"
    ld = [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
              {"@type": "ListItem", "position": 2, "name": "Privacy policy", "item": abs_url(path)}]}]
    out = head(title, desc, path, jsonld=ld) + header()
    out += f"""  <section class="sec"><div class="wrap policy">
    <h1 class="nm" style="font-size:clamp(40px,7vw,88px)"><b>Privacy</b> <i>policy</i></h1>
    <p>Last updated: November 8, 2026</p>
    <p>Mario&rsquo;s Super Soil is a Canadian company based in Mississauga, Ontario. This policy explains what personal information we collect on this website, why we collect it, who we share it with and what choices you have. We keep it to what we need to run the shop. We never sell your information.</p>

    <h2>What we collect and why</h2>
    <ul>
      <li><strong>When you place an order:</strong> your name, email address, phone number, shipping address and what you ordered. We use it to take payment, pack and ship your order, send receipts and shipping updates, handle returns and keep our business and tax records.</li>
      <li><strong>When you sign up for emails</strong> (the sign-up box or pop-up): your email address. We use it to send you deals, planting tips and restock news, only because you asked us to.</li>
      <li><strong>After you order:</strong> we send one restock reminder email about two months later, suggesting you reorder what you bought. Every one of these emails has an unsubscribe link.</li>
      <li><strong>When you leave a review:</strong> the name, rating and comment you submit, and your email if you give it. Reviews are checked by us before they appear on the site.</li>
      <li><strong>When you log in to see your orders:</strong> your email address. We email you a one-time 6-digit code (valid for 10 minutes) and keep a login cookie in your browser for up to 14 days so you stay logged in. Your orders page shows the items, totals and shipping status of orders placed with that email. It never shows your full address. Log out any time on that page.</li>
      <li><strong>When you apply for wholesale:</strong> your business name, contact name, email, phone and the details you give about your business. We use it to reply to you and set up an account.</li>
      <li><strong>When you use Plant Dr. Mario:</strong> the plant photos and the notes you send. They are sent to an AI service to produce the diagnosis you see on screen. We do not save your photos on our website.</li>
      <li><strong>When you contact us:</strong> whatever you send us by email or phone, so we can answer you.</li>
      <li><strong>Technical information:</strong> like most websites, our hosting company keeps basic server logs (such as your IP address, browser and the pages requested) for security and to keep the site running. We also use your IP address in a scrambled form to limit how often forms and Plant Dr. Mario can be used, so that nobody can flood them.</li>
    </ul>

    <h2>Payments</h2>
    <p>Payments are handled by Stripe. You enter your card details on Stripe&rsquo;s secure page, and we never see or store your full card number. Stripe gives us your name, email, phone, address and the order total so we can fulfil your order. Stripe&rsquo;s own privacy policy explains how it handles your information.</p>

    <h2>Cookies and browser storage</h2>
    <p>We do not use advertising or tracking cookies, and we do not run analytics tools on this site. We store a few things in your own browser so the site works: your shopping cart, a discount code you were given, whether you have closed the sign-up pop-up or the deal tab, and your choice of free gift. These stay on your device and you can clear them any time in your browser settings. The owner&rsquo;s admin page uses a login cookie that is only for the owner.</p>
    <p>The Instagram feed on our home page is provided by Behold and shows posts from Instagram. It loads only when you scroll down to it, and those services may set their own cookies or collect information as described in their policies. If you follow a link to Instagram, Facebook, Google or another site, that site&rsquo;s own policy applies.</p>

    <h2>Who we share information with</h2>
    <p>We share information only with the services that help us run the shop, and only what they need:</p>
    <ul>
      <li>Stripe, to take payments.</li>
      <li>Shipping carriers such as Canada Post, Purolator, Canpar or UPS, who receive your name, address and phone number so they can deliver your order.</li>
      <li>Our website hosting company (Hostinger), which stores the site and our order records.</li>
      <li>Our email provider (Google), which sends and receives our emails.</li>
      <li>The AI service that analyses plant photos for Plant Dr. Mario (Anthropic), which receives only the photos and notes you send.</li>
      <li>Behold, which supplies the Instagram feed.</li>
      <li>The authorities, if the law requires it.</li>
    </ul>
    <p>Some of these providers process information outside Canada, including in the United States, so your information may be subject to the laws of those places.</p>

    <h2>How long we keep it</h2>
    <ul>
      <li>Order records: as long as we need them for accounting, tax and legal reasons. Canadian tax rules generally require businesses to keep records for six years.</li>
      <li>Email list: until you unsubscribe.</li>
      <li>Reviews: until you ask us to remove them or we take them down.</li>
      <li>Wholesale applications: as long as we need them to deal with your application and any account that follows.</li>
      <li>Plant photos: we do not keep them.</li>
    </ul>

    <h2>Your choices and rights</h2>
    <ul>
      <li><strong>Unsubscribe:</strong> use the link at the bottom of any marketing email, or email us and we will remove you.</li>
      <li><strong>See or fix your information:</strong> ask us what we hold about you, and we will tell you and correct anything that is wrong.</li>
      <li><strong>Delete your information:</strong> ask us to delete it. We will do so unless we need to keep some of it for tax, accounting or legal reasons.</li>
      <li><strong>Withdraw consent:</strong> you can change your mind about emails or other uses at any time.</li>
    </ul>
    <p>If you are not happy with how we handled your information, you can contact us first. You can also contact the Office of the Privacy Commissioner of Canada at priv.gc.ca.</p>

    <h2>Keeping your information safe</h2>
    <p>Our site uses HTTPS, orders and admin access are protected by a password, and card payments stay with Stripe. No website is completely risk free, but we take reasonable steps to protect what you give us and we only collect what we need.</p>

    <h2>Children</h2>
    <p>This website is for adults and is not meant for children. We do not knowingly collect information from children.</p>

    <h2>Changes to this policy</h2>
    <p>If we change how we handle your information, we will update this page and the date at the top.</p>

    <h2>Contact us</h2>
    <p>For any privacy question or request, contact our privacy contact, Mario, at:</p>
    {contact_block()}
    <hr style="border:0;border-top:1px solid var(--line);margin:48px 0 8px">
    </div></section>
"""
    out += footer()
    return out


def build_policy():
    title = "Shipping and Returns Policy | Mario's Super Soil"
    desc = "Shipping rates, delivery and return policy for Mario's Super Soil orders within Canada: 30 day returns, refunds and exchanges, and who to contact."
    path = "/shipping-returns/"
    ld = [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
              {"@type": "ListItem", "position": 2, "name": "Shipping and returns", "item": abs_url(path)}]}]
    out = head(title, desc, path, jsonld=ld) + header()
    out += f"""  <section class="sec"><div class="wrap policy">
    <h1 class="nm" style="font-size:clamp(40px,7vw,88px)"><b>Shipping</b> <i>and returns</i></h1>
    <h2>Shipping</h2>
    <ul>
      <li>We ship across Canada from Mississauga, Ontario. We do not ship outside Canada at this time.</li>
      <li>Orders of $120 or more include a free 2 lb bag of Level Up 3-3-3 or Flower Power 2-6-4. You choose which one in your cart.</li>
      <li>Shipping is a flat rate based on the total weight of your order. You see the exact amount in your cart before you pay, and again at checkout.</li>
      <li>Sales tax is worked out at checkout from your shipping address.</li>
      <li>Most orders arrive in 2 to 3 business days. Please allow 2 to 10 business days, because delivery depends on the carrier, the weather and where you live. If you want to know where your order is, email or call us and we will help.</li>
      <li>If an order is too heavy for online checkout, email us and we will arrange the shipping with you.</li>
    </ul>
    <h2>Returns and refunds</h2>
    <ul>
      <li>You have 30 days after you receive your order to ask for a return.</li>
      <li>Items must be unused, in the same condition you received them and in the original packaging. Please keep your receipt or order email as proof of purchase.</li>
      <li>Email us before you send anything back. Returns sent without our approval cannot be accepted.</li>
      <li>You pay the shipping to send an item back, because shipping costs are high for heavy products.</li>
      <li>Once we receive and inspect your return, we will email you to say whether it is approved. Approved refunds go back to the original payment method. How long it takes to show up depends on your bank or card company.</li>
    </ul>
    <h2>Damaged, defective or wrong items</h2>
    <p>Please check your order as soon as it arrives. If something is damaged, defective or not what you ordered, contact us right away. Photos help us sort it out quickly, and we will work with you to fix it.</p>
    <h2>Items we cannot take back</h2>
    <ul>
      <li>Perishable goods</li>
      <li>Custom or special-order products</li>
      <li>Clearance items, which are final sale</li>
      <li>Hazardous materials</li>
    </ul>
    <p>Not sure whether something qualifies? Ask us.</p>
    <h2>Exchanges</h2>
    <p>The fastest way to exchange an item is to start a return for it. Once the return is accepted, place a new order for the item you want.</p>
    <h2>Warranty</h2>
    <p>If you have a warranty question, contact us and we will help work out the next step. Some manufacturers ask you to deal with them directly. Clearance items are final sale and cannot be returned, exchanged or refunded.</p>
    <h2>Contact us</h2>
    {contact_block()}
    <hr style="border:0;border-top:1px solid var(--line);margin:48px 0 8px">
    <div lang="fr">
    <h2>Livraison et retours</h2>
    <p><strong>Livraison.</strong> Nous livrons partout au Canada depuis Mississauga, en Ontario. Les frais d'expédition sont un tarif fixe selon le poids total de votre commande. Vous voyez le montant exact dans votre panier avant de payer, puis à la caisse. Les taxes de vente sont calculées à la caisse selon votre adresse de livraison. Le délai de livraison dépend du transporteur et de votre région. Si une commande est trop lourde pour la caisse en ligne, écrivez-nous et nous organiserons l'expédition avec vous.</p>
    <p><strong>Retours et remboursements.</strong> Vous avez 30 jours après la réception de votre commande pour demander un retour. Les articles doivent être inutilisés, dans le même état qu'à la réception et dans leur emballage d'origine. Conservez votre reçu ou votre courriel de commande comme preuve d'achat. Écrivez-nous avant de renvoyer quoi que ce soit : les retours envoyés sans notre autorisation ne peuvent pas être acceptés. Les frais de retour sont à votre charge. Une fois le retour reçu et inspecté, nous vous écrirons pour confirmer s'il est approuvé. Les remboursements approuvés sont versés au mode de paiement d'origine; le délai dépend de votre banque ou de votre émetteur de carte.</p>
    <p><strong>Articles endommagés, défectueux ou erronés.</strong> Vérifiez votre commande dès son arrivée. Si un article est endommagé, défectueux ou différent de ce que vous avez commandé, communiquez avec nous tout de suite. Des photos nous aident à régler le problème rapidement.</p>
    <p><strong>Articles non retournables.</strong> Denrées périssables, produits sur mesure ou commandes spéciales, articles en liquidation (vente finale) et matières dangereuses. En cas de doute, posez-nous la question.</p>
    <p><strong>Échanges.</strong> Le plus simple est de demander le retour de l'article. Une fois le retour accepté, passez une nouvelle commande pour l'article souhaité.</p>
    <p><strong>Garantie.</strong> Pour toute question de garantie, communiquez avec nous. Certains fabricants demandent que vous les contactiez directement. Les articles en liquidation sont en vente finale et ne peuvent être ni retournés, ni échangés, ni remboursés.</p>
    <p><strong>Nous joindre.</strong> {esc(SITE['email'])} ou {esc(SITE['phone'])}.</p>
    </div>
  </div></section>
"""
    return out + footer()


def build_wholesale():
    title = "Wholesale Natural Dry Amendments for Stores | Mario's Super Soil"
    desc = "Stock Mario's Super Soil natural dry amendments in your garden centre or store. Volume pricing from a Canadian maker. Apply online."
    path = "/wholesale/"
    ld = [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
              {"@type": "ListItem", "position": 2, "name": "Wholesale", "item": abs_url(path)}]}]
    out = head(title, desc, path, jsonld=ld) + header()
    out += """  <section class="sec"><div class="wrap">
    <h1 class="nm" style="font-size:clamp(40px,7vw,88px)"><b>Wholesale</b> <i>for stores</i></h1>
    <p class="lede">Run a garden centre, hydroponics shop, feed store or independent retailer? Mario's Super Soil makes natural dry amendments in Mississauga, Ontario, and we would like to hear from you.</p>
    <ul class="perks">
      <li><strong>Packaged in Ontario</strong><br>Packaged in Mississauga, Ontario.</li>
      <li><strong>Volume pricing</strong><br>Wholesale pricing that improves as your order size grows, with minimum order quantities per tier.</li>
      <li><strong>Direct from the maker</strong><br>Order straight from us in Mississauga, Ontario, and talk to a real person.</li>
      <li><strong>Retail-ready bags</strong><br>Stand-up pouches with clear directions in English and French, in 2 lb and 5 lb sizes. Bulk sacks are available on request.</li>
    </ul>
    <h2>Refer a store, stock up for free</h2>
    <p class="lede">Know a store that should carry Mario's Super Soil? Tell them to name your store on their application. When their first order is $300 or more, <strong>you each get 6 free 2 lb bags</strong> (3 Level Up and 3 Flower Power) with your orders. Refer as many stores as you like. Customers can refer a store too: log in at <a href="/account/">My account</a> to get your code, and when the store you send pays a first order of $300 or more you get a free 2 lb Super Starter Pack.</p>
    <h2>Apply for a wholesale account</h2>
    <p class="lede">Tell us about your store. We will review your application and contact you by email or phone with the price list and next steps.</p>
    <form class="wsform" id="ws-form">
      <div class="wsgrid">
        <div><label for="ws-business">Business name</label><input id="ws-business" name="business" type="text" maxlength="100" required autocomplete="organization"></div>
        <div><label for="ws-contact">Your name</label><input id="ws-contact" name="contact" type="text" maxlength="80" required autocomplete="name"></div>
        <div><label for="ws-email">Email</label><input id="ws-email" name="email" type="email" maxlength="120" required autocomplete="email"></div>
        <div><label for="ws-phone">Phone</label><input id="ws-phone" name="phone" type="tel" maxlength="30" required autocomplete="tel"></div>
        <div><label for="ws-city">City and province</label><input id="ws-city" name="city" type="text" maxlength="80" autocomplete="address-level2"></div>
        <div><label for="ws-site">Website (optional)</label><input id="ws-site" name="site" type="text" maxlength="120"></div>
        <div><label for="ws-type">Type of store</label><select id="ws-type" name="type"><option value="">Choose</option><option>Garden centre</option><option>Hydroponics shop</option><option>Farm or feed store</option><option>Hardware or general store</option><option>Online retailer</option><option>Other</option></select></div>
        <div><label for="ws-volume">Expected order size</label><select id="ws-volume" name="volume"><option value="">Choose</option><option>Not sure yet</option><option>1 to 24 units</option><option>25 to 75 units</option><option>More than 75 units</option></select></div>
      </div>
      <div><label for="ws-referrer">Referred by a store we work with, or a friend code like GROW-XXXXX? (optional)</label><input id="ws-referrer" name="referred_by" type="text" maxlength="100"></div>
      <div><label for="ws-message">Anything else we should know? (optional)</label><textarea id="ws-message" name="message" maxlength="1500"></textarea></div>
      <input class="hp" name="website" type="text" tabindex="-1" autocomplete="off" aria-hidden="true">
      <div><button class="btn solid" type="submit">Send application</button></div>
    </form>
    <p class="ws-msg" id="ws-msg" role="status"></p>
  </div></section>
<script src="/assets/wholesale.js?v=2" defer></script>
"""
    return out + footer()


def build_404():
    out = head("Page not found | Mario's Super Soil", "This page could not be found.", "/404.html", noindex=True)
    out += header()
    out += """  <section class="sec"><div class="wrap"><h1 class="nm" style="font-size:clamp(44px,8vw,96px)"><b>Page</b> <i>not found</i></h1>
  <p class="lede">The page you are looking for does not exist. Start from the <a href="/">home page</a> or browse the <a href="/#products">products</a>.</p></div></section>
"""
    out += footer()
    return out



KIT_SLUGS = ["level-up", "flower-power", "kelp-meal", "alfalfa-meal", "compost-blend", "worm-castings"]
KIT_PATH = "/products/super-starter-pack/"


def build_kit_page():
    sp = next(b for b in SITE["blends"] if b["id"] == "starter-pack")
    prods = [next(q for q in PRODUCTS if q["slug"] == k) for k in KIT_SLUGS]
    title = "Super Starter Pack: Natural Gardening Kit | Mario's Super Soil"
    meta = "The Super Starter Pack is a six-bag natural gardening kit: Level Up, Flower Power, Kelp Meal, Alfalfa Meal, Compost and Worm Castings. 2 lb and 5 lb kits."
    kp = price_rows("super-starter-pack") or [(z["short"], z["price"]) for z in sp["kit_sizes"] if z["short"].replace(" kit", "") not in soon_labels("super-starter-pack")] or [(sp["kit_sizes"][0]["short"], sp["kit_sizes"][0]["price"])]
    lo = min(v for _, v in kp); hi = max(v for _, v in kp)
    ld = [org_ld(),
          {"@context": "https://schema.org", "@type": "Product", "name": "Super Starter Pack", "description": meta, "url": abs_url(KIT_PATH),
           "image": [abs_url("/img/starter-kit.webp")] + [abs_url(f"/img/{q['f']}-front.webp?v=2") for q in prods],
           "brand": {"@type": "Brand", "name": SITE["name"]}, "category": "Natural dry amendment kit",
           "countryOfOrigin": {"@type": "Country", "name": "Canada"},
           "offers": {"@type": "AggregateOffer", "priceCurrency": "CAD", "lowPrice": f"{lo:.2f}", "highPrice": f"{hi:.2f}", "offerCount": len(kp), "url": abs_url(KIT_PATH)}},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
              {"@type": "ListItem", "position": 2, "name": "Products", "item": BASE + "/#products"},
              {"@type": "ListItem", "position": 3, "name": "Super Starter Pack", "item": abs_url(KIT_PATH)}]}]
    bags = "".join(f'<li style="--i:{n};--c:{n % 3};--r:{n // 3};--accent:{q["accent"]}"><a href="/products/{q["slug"]}/"><img src="/img/{q["f"]}-front.webp?v=2" width="170" height="220" alt="{esc(full_name(q))} bag"><span>{esc(full_name(q))}</span></a></li>' for n, q in enumerate(prods))
    rows = "".join(
        f'<li><a href="/products/{q["slug"]}/"><img src="/img/{q["f"]}-front.webp?v=2" width="64" height="83" loading="lazy" alt=""><span class="kt"><strong>{name_html(q)}</strong>'
        f'<small>{esc(q["use"])}. {esc(q["when"])}</small></span></a></li>' for q in prods)
    soon_k = soon_labels("super-starter-pack")
    prices = "".join((f'<li><span>{esc(z["label"])}</span><strong>Coming soon</strong></li>' if z["key"].replace("lb", " lb") in soon_k else
                      f'<li><span>{esc(z["label"])}</span><strong>${next((v for l, v in kp if l.replace(" kit", "") == z["key"].replace("lb", " lb")), z["price"]):,.2f} CAD</strong></li>') for z in sp["kit_sizes"])
    size_opts = "".join(f'<option value="{z["key"]}">{esc(z["label"])}</option>' for z in sp["kit_sizes"])
    sub = "Super Starter Pack order"
    mail = f"mailto:{SITE['email']}?subject={sub.replace(' ', '%20')}&body=Hi%20Mario%2C%0A%0AI%20would%20like%20to%20order%20the%20Super%20Starter%20Pack.%0AKit%20size%20(2%20lb%20or%205%20lb)%3A%20%0AName%3A%20%0AShipping%20address%3A%20%0A"
    out = head(title, meta, KIT_PATH, og_image="/img/levelup-front.webp?v=2", jsonld=ld) + header()
    out += f"""  <section class="pdp kitpage" style="--accent:{sp['accent']}">
    <div class="wrap">
      <nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> / <a href="/#products">Products</a> / <span aria-current="page">Super Starter Pack</span></nav>
      <div class="kithero">
        <div class="kitwrap kitwrap3"><span class="kbox kbb" aria-hidden="true"><span class="kglow"></span><span class="kb-back"></span></span><ul class="kitgrid">{bags}</ul><span class="kbox kbf" aria-hidden="true"><span class="kbeam"></span><span class="kb-lid l1"></span><span class="kb-lid l2"></span><span class="kb-front"><b>Super Starter</b> Pack</span></span></div>
        <div class="info">
          <h1 class="nm"><b>Super Starter</b> <i>Pack</i></h1>
          <span class="pq">Everything you need to have a successful grow</span>
          <ul class="kitprices">{prices}</ul>
          <div class="shopbox" id="buy-box" data-slug="super-starter-pack">
            <div class="buyrow">
              <div><label for="buy-size">Kit size</label><select id="buy-size">{size_opts}</select></div>
              <div><label for="buy-qty">Quantity</label><input id="buy-qty" type="number" min="1" max="20" value="1" inputmode="numeric"></div>
            </div>
            <p class="buyprice" id="buy-price" aria-live="polite">Choose a size</p>
            <button class="btn solid" type="button" id="buy-add">Add to cart</button>
            <p class="buymsg" id="buy-msg" role="status" aria-live="polite"></p>
          </div>
          <p class="ctas"><a class="btn" href="/#buy">Find a local shop</a></p>
          <p>A complete natural gardening kit for new gardeners. It brings together six of our natural dry amendments, so you can feed every stage of growth without choosing one product at a time. The bags are the same ones we sell on their own, with the dose printed on every bag.</p>
          <p class="store">Each kit has six bags: 6 x 2 lb in the 2 lb kit and 6 x 5 lb in the 5 lb kit. Ships across Canada.</p>
        </div>
      </div>
      <h2>What is in the kit</h2>
      <ul class="kitrows">{rows}</ul>
      <h2>Who it is for</h2>
      <p>New gardeners who want one box that covers the basics: an all-round blend (Level Up 3-3-3), a bloom blend (Flower Power 2-6-4), potassium and trace minerals from Kelp Meal, a gentle growth boost from Alfalfa Meal, and living soil from Compost and Worm Castings.</p>
      <p>Not sure how much to use? Try the free <a href="/soil-calculator/">soil amendment calculator</a>, or read <a href="/guides/organic-soil-amendments-canada/">our Canadian guide to natural soil amendments</a>.</p>
    </div>
  </section>
"""
    return out + footer()

# ---------------------------------------------------------------- guides (long-form, answer-first content for search and AI assistants)
def _pl(slug):
    p = next(q for q in PRODUCTS if q["slug"] == slug)
    return f'<a href="/products/{slug}/">{esc(plain_name(p))}</a>'


def _npk_table(slugs):
    rows = ""
    for s in slugs:
        p = next(q for q in PRODUCTS if q["slug"] == s)
        rows += f'<tr><td><a href="/products/{s}/">{esc(plain_name(p))}</a></td><td>{esc(npk_text(p))}</td><td>{esc(p["use"])}</td></tr>'
    return '<div class="tblwrap"><table class="gtable"><thead><tr><th>Amendment</th><th>NPK</th><th>Best known for</th></tr></thead><tbody>' + rows + "</tbody></table></div>"


def guides():
    G = []
    G.append({
        "slug": "organic-soil-amendments-canada",
        "title": "Natural Soil Amendments in Canada | Mario's Super Soil",
        "desc": "What natural dry soil amendments are, how to choose between meals, rock dusts and castings, and how to use them. Packaged in Ontario, shipped across Canada.",
        "h1": ("Natural soil", "amendments in Canada"),
        "short": "A plain-language guide to natural dry amendments: what they are, how to pick one, and how to use them.",
        "answer": "Natural dry amendments are natural, slow-acting ingredients (meals, rock dusts, castings and compost) that you mix into soil to feed plants and soil life over weeks and months. Mario's Super Soil makes them in Mississauga, Ontario, and ships across Canada.",
        "sections": [
            ("What are natural dry amendments?",
             "<p>Natural dry amendments are natural materials, such as ground bone, crab shell, feathers, seaweed, alfalfa, crushed rock and worm castings, that you work into soil or potting mix. They do not dissolve straight into the soil water like a salt. Soil microbes break them down gradually, so plants are fed steadily over weeks or months.</p>"
             "<p>Because they are dry and slow-acting, they are forgiving. They also feed the living soil, not only the plant.</p>"),
            ("The four groups of amendments",
             "<ul>"
             f"<li><strong>Meals</strong> are nutrient sources: {_pl('blood-meal')}, {_pl('bone-meal')}, {_pl('crab-meal')}, {_pl('feather-meal')}, {_pl('kelp-meal')} and {_pl('alfalfa-meal')}.</li>"
             f"<li><strong>Rock dusts and minerals</strong> supply calcium, magnesium, sulfur, phosphorus and trace minerals: {_pl('soft-rock-phosphate')}, {_pl('gypsum')}, {_pl('oyster-shell-flour')}, {_pl('dolomite-lime')} and {_pl('basalt-rock-dust')}.</li>"
             f"<li><strong>Castings and compost</strong> add live biology and organic matter: {_pl('worm-castings')} and {_pl('compost-blend')}.</li>"
             f"<li><strong>Blends</strong> combine several ingredients in one bag: {_pl('flower-power')} (2-6-4) and Level Up (3-3-3).</li>"
             "</ul>"),
            ("How to choose by what you want to achieve",
             "<ul>"
             f"<li><strong>Leafy, green growth (nitrogen):</strong> {_pl('blood-meal')} (12-0-0) for fast results, {_pl('feather-meal')} (11-0-0) for a slow, strong source, {_pl('alfalfa-meal')} for a gentler boost, {_pl('crab-meal')} (4-3-0) for nitrogen plus calcium.</li>"
             f"<li><strong>Roots, flowers and fruit (phosphorus):</strong> {_pl('bone-meal')} (4-10-0) or the slower {_pl('soft-rock-phosphate')}.</li>"
             f"<li><strong>All-round plant strength (potassium):</strong> {_pl('kelp-meal')} (1-0-4) and {_pl('alfalfa-meal')}.</li>"
             f"<li><strong>Calcium, magnesium and trace minerals:</strong> {_pl('oyster-shell-flour')}, {_pl('dolomite-lime')}, {_pl('gypsum')} and {_pl('basalt-rock-dust')}.</li>"
             f"<li><strong>Living, healthy soil:</strong> {_pl('worm-castings')} and {_pl('compost-blend')}.</li>"
             "</ul>"
             "<p>Not sure? Try the free <a href=\"/soil-calculator/\">soil amendment calculator</a>, or send a photo of a struggling plant to <a href=\"/plant-drmario/\">Plant Dr. Mario</a>.</p>"),
            ("How to use them",
             "<p>Every bag prints the dose, usually in tablespoons per gallon of soil, so there is no guesswork. Mix the amendment into the soil, water it in, and start with the lower end of the range on the bag. Slow-acting meals can take a few weeks to show an effect, so avoid adding more too soon.</p>"
             f"<p>For example, {_pl('bone-meal')} is used at 1 to 2 tablespoons per gallon of soil and releases its nutrients over about 4 months.</p>"),
            ("Buying natural dry amendments in Canada",
             "<p>Mario's Super Soil is a Canadian company based in Mississauga, Ontario. Bags come in 2 lb and 5 lb sizes, with directions in English and French, and orders ship across Canada. Orders of $120 or more include a free 2 lb bag of Level Up or Flower Power. See <a href=\"/shipping-returns/\">shipping and returns</a> for details, or find a <a href=\"/#buy\">local shop</a> that carries us.</p>"),
        ],
        "faq": [
            ("What are natural dry amendments?", "Natural, slow-acting ingredients such as meals, rock dusts, worm castings and compost that you mix into soil. They feed plants and soil life gradually."),
            ("Where can I buy natural soil amendments in Canada?", "Mario's Super Soil sells natural dry amendments online from Mississauga, Ontario, shipping across Canada, and through independent garden shops listed on the home page."),
            ("How much should I use?", "Follow the dose printed on the bag, usually 1 to 2 tablespoons per gallon of soil, and start at the lower end."),
            ("Can I use them indoors and outdoors?", "Yes. They are used in pots, raised beds, in-ground gardens and lawns. Follow the directions on each bag."),
        ],
    })
    G.append({
        "slug": "npk-organic-gardening",
        "title": "NPK Explained for Natural Gardeners | Mario's Super Soil",
        "desc": "What the three NPK numbers mean, how natural amendments differ, and which amendment supplies nitrogen, phosphorus or potassium. Includes a quick NPK chart.",
        "h1": ("NPK explained", "for natural gardeners"),
        "short": "What N-P-K means and which natural amendment supplies each nutrient.",
        "answer": "NPK stands for nitrogen (N), phosphorus (P) and potassium (K), the three main nutrients plants use. The three numbers on a bag, such as 4-10-0 for bone meal, are the percentages of each by weight.",
        "sections": [
            ("What do the three numbers mean?",
             "<p>The first number is nitrogen, the second is phosphorus and the third is potassium. Bone meal at 4-10-0 contains 4% nitrogen, 10% phosphorus and 0% potassium.</p>"
             "<ul><li><strong>Nitrogen (N)</strong> drives leaf and stem growth and a deep green colour.</li>"
             "<li><strong>Phosphorus (P)</strong> supports roots, flowers and fruit.</li>"
             "<li><strong>Potassium (K)</strong> supports overall plant strength and water balance.</li></ul>"),
            ("Why natural NPK numbers look lower",
             "<p>Natural amendments release nutrients as soil life breaks them down, so the numbers are lower than in fast-dissolving products. They also carry calcium, magnesium, trace minerals and organic matter that the numbers do not show. Mineral amendments such as gypsum, dolomite lime, oyster shell flour and basalt rock dust show little or no NPK because their job is calcium, magnesium, sulfur and trace minerals.</p>"),
            ("NPK chart for Mario's Super Soil amendments",
             _npk_table(["blood-meal", "feather-meal", "crab-meal", "alfalfa-meal", "bone-meal", "soft-rock-phosphate", "kelp-meal", "worm-castings", "compost-blend", "flower-power"]) +
             "<p>Level Up is a 3-3-3 all-round blend. See the <a href=\"/#products\">full range</a> for every bag.</p>"),
            ("Matching the amendment to the job",
             f"<p>For leafy growth, use a nitrogen source like {_pl('feather-meal')} or {_pl('alfalfa-meal')}. For roots and blooms, choose {_pl('bone-meal')} or {_pl('soft-rock-phosphate')}. For overall strength, add {_pl('kelp-meal')}. Round it out with {_pl('worm-castings')} to feed soil life. The free <a href=\"/soil-calculator/\">calculator</a> works out amounts for your bed or pot.</p>"),
        ],
        "faq": [
            ("What does NPK mean?", "Nitrogen, phosphorus and potassium. The numbers on a bag are the percentage of each by weight."),
            ("Which natural amendment is highest in nitrogen?", "Blood meal at 12-0-0 is the highest nitrogen amendment we make, followed by feather meal at 11-0-0."),
            ("Which natural amendment is highest in phosphorus?", "Bone meal at 4-10-0 is the highest phosphorus amendment we make."),
            ("Why do some amendments show 0-0-0?", "Mineral amendments such as gypsum, dolomite lime, oyster shell flour and basalt rock dust are used for calcium, magnesium, sulfur and trace minerals, not for NPK."),
        ],
    })
    G.append({
        "slug": "bone-crab-feather-meal",
        "title": "Bone vs Crab vs Feather Meal | Mario's Super Soil",
        "desc": "Compare bone meal, crab meal, feather meal, kelp meal and alfalfa meal: NPK, what each is best for, how much to use and how fast it works.",
        "h1": ("Bone, crab, feather,", "kelp and alfalfa meal compared"),
        "short": "How the five meal amendments differ and when to use each one.",
        "answer": "Blood meal (12-0-0) is fast nitrogen, feather meal (11-0-0) is slower nitrogen, bone meal (4-10-0) is for phosphorus, crab meal (4-3-0) adds nitrogen with calcium, kelp meal (1-0-4) adds potassium and ocean minerals, and alfalfa meal (3-0.5-3) is a gentle all-round boost.",
        "sections": [
            ("At a glance", _npk_table(["blood-meal", "feather-meal", "bone-meal", "crab-meal", "kelp-meal", "alfalfa-meal"])),
            ("Blood meal: fast nitrogen",
             f"<p>{_pl('blood-meal')} is 12-0-0 and is a fast-release nitrogen source that may take about a month to show results. Use 1 to 2 teaspoons per gallon of soil, in spring and again every 2 to 3 months. Yellow leaves may indicate a nitrogen deficiency.</p>"),
            ("Feather meal: strong, slow nitrogen",
             f"<p>{_pl('feather-meal')} is 11-0-0 and releases over 2 to 4 months, for lush leaves. Use 1 to 2 tablespoons per gallon of soil or coco and avoid overapplying.</p>"),
            ("Bone meal: phosphorus for roots, blooms and fruit",
             f"<p>{_pl('bone-meal')} is 4-10-0. Use 1 to 2 tablespoons per gallon of soil, mix in and water lightly. Its nutrients release over about 4 months.</p>"),
            ("Crab meal: nitrogen plus calcium",
             f"<p>{_pl('crab-meal')} is 4-3-0 and brings calcium from the shell. Use 1 to 2 teaspoons per gallon of soil, applied in spring and again every 2 to 3 months.</p>"),
            ("Kelp meal: potassium and ocean minerals",
             f"<p>{_pl('kelp-meal')} is 1-0-4 and supplies trace minerals from the sea. Mix 1 to 2 tablespoons per gallon of soil and apply monthly in the growing season.</p>"),
            ("Alfalfa meal: a gentle growth boost",
             f"<p>{_pl('alfalfa-meal')} is 3-0.5-3. Mix 2 tablespoons per gallon of soil and repeat in spring as needed.</p>"),
            ("Which one should I start with?",
             f"<p>If you want one bag for general use, a balanced blend like Level Up 3-3-3 or {_pl('flower-power')} 2-6-4 combines several of these. If you want to target a gap, pick the single meal that matches it. The <a href=\"/soil-calculator/\">calculator</a> can help you decide.</p>"),
        ],
        "faq": [
            ("What is the difference between bone meal and crab meal?", "Bone meal (4-10-0) is mostly a phosphorus source. Crab meal (4-3-0) gives nitrogen with calcium from crab shell."),
            ("Which meal has the most nitrogen?", "Blood meal, at 12-0-0. Feather meal is next at 11-0-0 and releases more slowly."),
            ("How long does bone meal last in soil?", "Our bone meal releases its nutrients over about 4 months."),
            ("Can I combine different meals?", "Yes. Many gardeners combine a nitrogen, a phosphorus and a potassium source. Follow each bag's dose and avoid overapplying."),
        ],
    })
    G.append({
        "slug": "vegetable-garden-ontario",
        "title": "Ontario Vegetable Garden Amendments | Mario's Super Soil",
        "desc": "A simple plan for feeding a natural vegetable garden in Ontario: what to add in spring, which amendment does what, and how much to use per bed.",
        "h1": ("Natural amendments", "for Ontario vegetable gardens"),
        "short": "A simple spring-to-summer plan for feeding a natural vegetable bed.",
        "answer": "Test your soil first, then mix in organic matter (worm castings or compost), add a calcium source and a phosphorus source at planting, and top up with a nitrogen meal during the season. Follow the dose printed on each bag.",
        "sections": [
            ("Start with the soil you have",
             "<p>Soil across Ontario ranges from heavy clay to sandy loam, and the right amendments depend on yours. A simple soil test (pH and basic nutrients) tells you whether to raise pH, add calcium or magnesium, or just add organic matter. Without a test, building the soil with organic matter is the safe first step.</p>"),
            ("A simple plan for a vegetable bed",
             "<ol>"
             f"<li><strong>Build the soil.</strong> Mix {_pl('compost-blend')} (1 part compost to 4 parts soil) or {_pl('worm-castings')} into the bed.</li>"
             f"<li><strong>Add calcium and fix pH if needed.</strong> {_pl('oyster-shell-flour')} (2.5 to 5 lb per 100 sq ft) gives slow calcium. {_pl('dolomite-lime')} raises pH and adds magnesium: about 5 lb per 100 sq ft raises pH from 5.5 to 6.5. Use one or the other based on your soil test, not both blindly.</li>"
             f"<li><strong>Feed roots and fruit.</strong> Add {_pl('bone-meal')} (1 to 2 tablespoons per gallon of soil) or {_pl('soft-rock-phosphate')} at planting.</li>"
             f"<li><strong>Feed leaves.</strong> For leafy crops, mix in {_pl('feather-meal')} or {_pl('alfalfa-meal')} and repeat as the bag directs.</li>"
             f"<li><strong>Finish with minerals.</strong> {_pl('kelp-meal')} and {_pl('basalt-rock-dust')} add potassium and trace minerals.</li>"
             "</ol>"
             "<p>Prefer one bag? <a href=\"/products/flower-power/\">Flower Power 2-6-4</a> or Level Up 3-3-3 combine several of these. The <a href=\"/soil-calculator/\">calculator</a> works out amounts for your bed size.</p>"),
            ("Heavy clay soil",
             f"<p>{_pl('gypsum')} supplies calcium and sulfur and is known for helping loosen clay. Mix 1 to 2 tablespoons per gallon of soil in pots or follow the bag for beds. Adding compost every year also improves clay structure.</p>"),
            ("Containers and raised beds",
             "<p>In pots and raised beds, the doses are given per gallon of soil, so it is easy to scale. Mix the amendment into the soil before planting and water it in.</p>"),
        ],
        "faq": [
            ("When should I add natural amendments to my garden?", "Mix them into the soil at planting in spring, and top up during the growing season as each bag directs."),
            ("How do I raise soil pH naturally?", "Dolomite lime raises pH and adds calcium and magnesium. About 5 lb per 100 sq ft raises pH from 5.5 to 6.5, according to the bag."),
            ("What helps heavy clay soil?", "Gypsum and regular additions of compost or worm castings help improve clay soil."),
            ("Do I need a soil test?", "It is recommended. A test shows your pH and helps you choose between lime, oyster shell flour and other minerals."),
        ],
    })
    G.append({
        "slug": "worm-castings-vs-compost",
        "title": "Worm Castings vs Compost | Mario's Super Soil",
        "desc": "How worm castings and compost differ, what each does for soil, how much to use, and when to use both. Packaged in Mississauga, Ontario.",
        "h1": ("Worm castings", "vs compost"),
        "short": "What each one does, how to use them, and why many gardeners use both.",
        "answer": "Compost adds bulk organic matter that improves soil structure, while worm castings are a concentrated, biologically active amendment used in smaller amounts. Many gardeners use both.",
        "sections": [
            ("At a glance", _npk_table(["worm-castings", "compost-blend"])),
            ("Worm castings",
             f"<p>{_pl('worm-castings')} are the finished waste of earthworms, often called vermicast. They add live biology and small amounts of iron, calcium, magnesium, sulfur and other minerals. Mix them into potting soil, or use 1 to 2 cups around established plants and water thoroughly.</p>"),
            ("Compost",
             f"<p>{_pl('compost-blend')} is a balanced mix of decomposed organic materials that improves the physical, chemical and biological properties of soil. Mix 1 part compost with 4 parts soil, or spread it on beds and lawns. It can also be steeped as compost tea by aerating it in water for 24 to 48 hours.</p>"),
            ("Which should I use?",
             "<ul><li>Use <strong>compost</strong> in bulk to improve a bed's structure and water holding.</li>"
             "<li>Use <strong>worm castings</strong> for a concentrated boost of living material in pots, seed starting mixes and around plants.</li>"
             "<li>Use <strong>both</strong> with a nutrient amendment such as a <a href=\"/guides/bone-crab-feather-meal/\">meal</a> for a complete plan.</li></ul>"),
        ],
        "faq": [
            ("Are worm castings the same as compost?", "No. Worm castings are earthworm waste. Compost is decomposed organic matter. Both improve soil, but castings are more concentrated."),
            ("How much worm castings should I use?", "Mix into potting soil, or use 1 to 2 cups around established plants and water thoroughly."),
            ("Can I use worm castings and compost together?", "Yes. Use compost to build the bed and castings as a concentrated boost."),
            ("Does compost have an NPK number?", "Our compost blend is about 0.7-0.3-0.6. Its main value is organic matter and soil life, not NPK."),
        ],
    })
    G.append({
        "slug": "dolomite-lime-oyster-shell-gypsum",
        "title": "Dolomite vs Oyster Shell Flour vs Gypsum | Mario's Super Soil",
        "desc": "Compare three natural calcium sources: dolomite lime, oyster shell flour and gypsum. What each adds, how each affects pH, and how much to use.",
        "h1": ("Dolomite lime, oyster shell", "and gypsum compared"),
        "short": "Three calcium sources compared: which one raises pH and which one does not.",
        "answer": "Dolomite lime raises pH and adds calcium and magnesium. Oyster shell flour gives slow calcium and helps keep pH steady. Gypsum adds calcium and sulfur with little effect on pH.",
        "sections": [
            ("At a glance",
             "<div class=\"tblwrap\"><table class=\"gtable\"><thead><tr><th>Amendment</th><th>Calcium</th><th>Also provides</th><th>Effect on pH</th></tr></thead><tbody>"
             f"<tr><td>{_pl('dolomite-lime')}</td><td>21%</td><td>Magnesium 12%</td><td>Raises pH</td></tr>"
             f"<tr><td>{_pl('oyster-shell-flour')}</td><td>34%</td><td>96% calcium carbonate</td><td>Helps keep pH balanced</td></tr>"
             f"<tr><td>{_pl('gypsum')}</td><td>22%</td><td>Sulfur 17%</td><td>Little effect</td></tr>"
             "</tbody></table></div>"),
            ("Dolomite lime",
             f"<p>{_pl('dolomite-lime')} raises soil pH and adds calcium and magnesium. Use 1 to 2 tablespoons per gallon of soil. To raise pH from 5.5 to 6.5, use about 5 lb per 100 square feet.</p>"),
            ("Oyster shell flour",
             f"<p>{_pl('oyster-shell-flour')} is 96% calcium carbonate and breaks down gradually, giving lasting calcium. Use 1 to 2 tablespoons per gallon for new pots and 1 tablespoon for established plants, or 2.5 to 5 lb per 100 square feet in beds, mixed into the top 3 inches.</p>"),
            ("Gypsum",
             f"<p>{_pl('gypsum')} supplies calcium and sulfur with little effect on soil pH, so it suits soil that already has the right pH. It is also used to help loosen clay. Use 1 to 2 tablespoons per gallon of soil or coco.</p>"),
            ("How to choose",
             "<ul><li>Soil is acidic and you want to raise pH: <strong>dolomite lime</strong>.</li>"
             "<li>You want steady calcium without a big pH swing: <strong>oyster shell flour</strong>.</li>"
             "<li>pH is fine but you want calcium and sulfur, or you have heavy clay: <strong>gypsum</strong>.</li></ul>"
             "<p>A soil test tells you which applies. See also our <a href=\"/guides/vegetable-garden-ontario/\">vegetable garden plan</a>.</p>"),
        ],
        "faq": [
            ("Which amendment raises soil pH?", "Dolomite lime raises pH. Oyster shell flour helps keep pH balanced. Gypsum has little effect on pH."),
            ("What is the difference between lime and gypsum?", "Lime raises pH. Gypsum adds calcium and sulfur without changing pH much."),
            ("How much dolomite lime do I need?", "About 5 lb per 100 sq ft raises pH from 5.5 to 6.5, according to the bag. For pots use 1 to 2 tablespoons per gallon of soil."),
            ("Can I use oyster shell flour in pots?", "Yes. Use 1 to 2 tablespoons per gallon of soil in new pots and 1 tablespoon for established plants."),
        ],
    })
    G.append({
        "slug": "potted-plants-containers",
        "title": "Natural Amendments for Pots and Containers | Mario's Super Soil",
        "desc": "How to feed potted plants and container gardens naturally: which dry amendments to mix into potting soil, how much per gallon, and how often.",
        "h1": ("Natural amendments", "for pots and containers"),
        "short": "Per-gallon doses for feeding potted plants and container gardens.",
        "answer": "Mix dry amendments into your potting soil before planting, using the per-gallon dose on the bag, usually 1 to 2 tablespoons per gallon, and add more only as each bag directs.",
        "sections": [
            ("Why dry amendments suit containers",
             "<p>Pots hold a limited amount of soil, so the dose is given per gallon of soil. Dry amendments are mixed in once and break down slowly, which means less frequent feeding and a gentler result.</p>"),
            ("Per-gallon doses",
             "<div class=\"tblwrap\"><table class=\"gtable\"><thead><tr><th>Amendment</th><th>Dose per gallon of soil</th></tr></thead><tbody>"
             f"<tr><td>{_pl('flower-power')}</td><td>1 tbsp (mature plants 2 tbsp, seedlings 1/2 tbsp)</td></tr>"
             f"<tr><td>{_pl('bone-meal')}</td><td>1 to 2 tbsp</td></tr>"
             f"<tr><td>{_pl('feather-meal')}</td><td>1 to 2 tbsp</td></tr>"
             f"<tr><td>{_pl('kelp-meal')}</td><td>1 to 2 tbsp, monthly in the growing season</td></tr>"
             f"<tr><td>{_pl('alfalfa-meal')}</td><td>2 tbsp</td></tr>"
             f"<tr><td>{_pl('crab-meal')}</td><td>1 to 2 tsp</td></tr>"
             f"<tr><td>{_pl('oyster-shell-flour')}</td><td>1 to 2 tbsp (new pots)</td></tr>"
             f"<tr><td>{_pl('gypsum')}</td><td>1 to 2 tbsp</td></tr>"
             f"<tr><td>{_pl('dolomite-lime')}</td><td>1 to 2 tbsp</td></tr>"
             f"<tr><td>{_pl('soft-rock-phosphate')}</td><td>2 tbsp</td></tr>"
             f"<tr><td>{_pl('basalt-rock-dust')}</td><td>1 tbsp</td></tr>"
             "</tbody></table></div>"
             "<p>Doses come from the bags. Start at the low end and do not stack several amendments without checking the calculator.</p>"),
            ("A simple potting mix recipe",
             f"<p>Mix {_pl('worm-castings')} into your potting soil, then add one nutrient amendment that matches your plant: a nitrogen meal for leafy plants, or bone meal or Flower Power for flowering and fruiting plants. Water it in well.</p>"
             "<p>Use the <a href=\"/soil-calculator/\">soil amendment calculator</a> to get amounts for your pot size.</p>"),
        ],
        "faq": [
            ("How much amendment do I put in a pot?", "Usually 1 to 2 tablespoons per gallon of soil. Check the bag for each product."),
            ("How often should I feed potted plants?", "Mix once at planting, and top up as each bag directs. Kelp meal is applied monthly in the growing season."),
            ("Can I use these indoors?", "Yes. They are used indoors and outdoors. Follow the directions on each bag."),
            ("Can I plant in the empty bag?", "Yes. The pouches are reusable."),
        ],
    })
    return G


def build_guide(g, G):
    path = f"/guides/{g['slug']}/"
    faq = "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in g["faq"])
    body = "".join(f"<h2>{esc(h)}</h2>{html}" for h, html in g["sections"])
    others = "".join(f'<li><a href="/guides/{x["slug"]}/">{esc(x["h1"][0])} {esc(x["h1"][1])}</a></li>' for x in G if x["slug"] != g["slug"])
    ld = [org_ld(),
          {"@context": "https://schema.org", "@type": "Article", "headline": g["title"].split(" | ")[0], "description": g["desc"],
           "mainEntityOfPage": abs_url(path), "inLanguage": "en-CA",
           "datePublished": "2026-11-09", "dateModified": TODAY,
           "author": {"@type": "Organization", "name": SITE["name"], "url": BASE + "/"},
           "publisher": {"@type": "Organization", "name": SITE["name"], "url": BASE + "/", "logo": {"@type": "ImageObject", "url": abs_url("/img/logo.png?v=3")}},
           "image": abs_url("/img/og-image.jpg?v=3")},
          {"@context": "https://schema.org", "@type": "FAQPage",
           "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in g["faq"]]},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
              {"@type": "ListItem", "position": 2, "name": "Guides", "item": abs_url("/guides/")},
              {"@type": "ListItem", "position": 3, "name": g["h1"][0] + " " + g["h1"][1], "item": abs_url(path)}]}]
    out = head(g["title"], g["desc"], path, jsonld=ld) + header()
    out += f"""  <section class="sec"><div class="wrap policy gpage">
    <p class="crumbs"><a href="/">Home</a> / <a href="/guides/">Guides</a></p>
    <h1 class="nm" style="font-size:clamp(34px,6vw,76px)"><b>{esc(g['h1'][0])}</b> <i>{esc(g['h1'][1])}</i></h1>
    <p class="lede"><strong>Short answer:</strong> {esc(g['answer'])}</p>
    {body}
    <h2>Questions</h2>
    <div class="faq">{faq}</div>
    <h2>Keep reading</h2>
    <ul>{others}<li><a href="/#products">Shop all natural dry amendments</a></li></ul>
    <p class="small">Written by the team at {esc(SITE['name'])}, Mississauga, Ontario. Last updated {TODAY}.</p>
  </div></section>
"""
    return out + footer()


def build_guides_index(G):
    path = "/guides/"
    title = "Natural Gardening Guides | Mario's Super Soil"
    desc = "Plain-language guides to natural dry amendments in Canada: NPK, choosing between meals, rock dusts and castings, and how much to use."
    items = "".join(f'<li><a href="/guides/{g["slug"]}/"><strong>{esc(g["h1"][0])} {esc(g["h1"][1])}</strong></a><br>{esc(g["short"])}</li>' for g in G)
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": "Natural gardening guides", "url": abs_url(path),
           "hasPart": [{"@type": "Article", "headline": g["title"].split(" | ")[0], "url": abs_url(f"/guides/{g['slug']}/")} for g in G]},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
              {"@type": "ListItem", "position": 2, "name": "Guides", "item": abs_url(path)}]}]
    out = head(title, desc, path, jsonld=ld) + header()
    out += f"""  <section class="sec"><div class="wrap policy gpage">
    <h1 class="nm" style="font-size:clamp(40px,7vw,88px)"><b>Gardening</b> <i>guides</i></h1>
    <p class="lede">Straight answers on natural dry amendments, from a Canadian company that makes them. Every guide links to the exact products and doses on our bags.</p>
    <ul class="gl">{items}</ul>
    <p>Also try the free <a href="/soil-calculator/">soil amendment calculator</a> and <a href="/plant-drmario/">Plant Dr. Mario</a> photo diagnosis.</p>
  </div></section>
"""
    return out + footer()


# ---------------------------------------------------------------- blog (seasonal plant-care posts, one idea per post)
def blog_posts():
    """Newest first. Posts make no product-result claims and mention no promotions (see SEO.md)."""
    B = []
    B.append({
        "slug": "flower-power-2-6-4-natural-amendments-blooming-plants",
        "title": "Flower Power 2-6-4: Natural Amendments for Blooming Plants",
        "desc": "Flower Power 2-6-4 natural amendments help Canadian gardeners grow vibrant blooms. Learn how to use this nutrient blend for stunning flowers.",
        "h1": ("Natural amendments for flowers", "in Canada: the Flower Power 2-6-4 guide"),
        "date": "2026-12-14",
        "short": "What the 2-6-4 on the bag means, how much Flower Power to use, and when to mix it in for blooming plants.",
        "intro": "Growing beautiful blooms starts with feeding your soil. Whether you grow perennials in a garden bed or annuals in containers, what you put in the soil makes a big difference. Instead of guessing, it helps to use a blend made for flowering plants.",
        "sections": [
            ("Why flowers need the right nutrients",
             "<p>Flowering plants have different needs than leafy greens. When they start to bud and bloom, they use more of certain nutrients to build flowers. That is where a blend made for blooming plants comes in.</p>"),
            ("Understanding NPK ratios",
             "<p>The three numbers on a bag of amendments, like 2-6-4, are the NPK ratio: nitrogen (N), phosphorus (P) and potassium (K).</p>"
             "<ul>"
             "<li><strong>Nitrogen</strong> supports leafy growth.</li>"
             "<li><strong>Phosphorus</strong> supports root development and flowering.</li>"
             "<li><strong>Potassium</strong> supports overall plant strength.</li>"
             "</ul>"
             "<p>For flowering plants, many gardeners pick a blend with a higher middle number. A 2-6-4 ratio puts phosphorus first.</p>"),
            ("What Flower Power 2-6-4 is",
             "<p><a href=\"/products/flower-power/\">Flower Power 2-6-4</a> is a natural dry amendment blend made with blooming plants in mind. We blend it in Mississauga, Ontario, and ship it across Canada.</p>"
             "<p>Directions are printed on every bag in English and French:</p>"
             "<ul>"
             "<li><strong>Most plants:</strong> 1 tbsp per gallon of soil or coco.</li>"
             "<li><strong>Mature plants:</strong> 2 tbsp per gallon.</li>"
             "<li><strong>Seedlings:</strong> 1/2 tbsp per gallon.</li>"
             "</ul>"),
            ("How to use Flower Power in your garden",
             "<p>For containers, mix Flower Power into your potting soil before planting. For garden beds, work it into the top few inches of soil where the roots will reach it.</p>"
             "<p>Timing matters. Mixing amendments in before you plant means the nutrients are in the soil from the start. Planting bulbs in the fall, filling containers in spring, or getting beds ready for next year are all good times to mix it in. Our <a href=\"/soil-calculator/\">soil calculator</a> works out amounts by pot or bed size.</p>"),
            ("Pairing it with other amendments",
             "<p>Some gardeners like to layer their soil building. <a href=\"/products/worm-castings/\">Worm castings</a> add live soil biology and pair well with dry amendments. If you are starting fresh, the <a href=\"/products/super-starter-pack/\">Super Starter Pack</a> has six of our amendments in one kit, Flower Power included. What you add depends on your soil and what you are growing.</p>"),
            ("Tips for healthy blooming plants",
             "<p>Amendments are one part of the picture. Flowers also need the right light for their variety, steady watering and well-draining soil.</p>"
             "<p>Do not skip soil prep. Healthy soil is living soil, full of beneficial life and good structure. That is where natural dry amendments fit: they feed the soil, not just the plant.</p>"),
            ("Get growing",
             "<p>If you want strong flowers, start with your soil. Flower Power 2-6-4 is a simple, natural way to feed blooming plants, blended in Ontario and shipped across Canada. See <a href=\"/products/flower-power/\">Flower Power 2-6-4</a> and our other natural amendments, or read our <a href=\"/guides/\">gardening guides</a>.</p>"),
        ],
    })
    B.append({
        "slug": "feeding-houseplants-ontario-winter",
        "title": "Feeding Houseplants in an Ontario Winter | Mario's Super Soil",
        "desc": "How to feed houseplants in an Ontario winter: why growth slows, when to ease off, and what to watch for from December to March.",
        "h1": ("Feeding houseplants", "in an Ontario winter"),
        "date": "2026-11-17",
        "short": "Why growth slows in winter, when to ease off feeding, and what to watch for from December to March.",
        "intro": "If your houseplants look a little sleepy since the clocks changed, that is normal. Ontario days are short from November to February, and most indoor plants respond by growing slowly or not at all.",
        "sections": [
            ("Why winter changes feeding",
             "<p>Plants use nutrients to build new leaves and roots. With less daylight and cooler windowsills, many houseplants make little new growth, so they use less of what is in the pot. Feeding at the same rate as summer can leave unused nutrients sitting in the soil.</p>"),
            ("A simple winter routine",
             "<ul>"
             "<li><strong>Check for new growth first.</strong> New leaves or roots mean the plant is still active and can be fed lightly. No growth usually means pause.</li>"
             "<li><strong>Go lighter, not heavier.</strong> Many growers cut back a lot, or skip feeding until late winter. Follow the directions on whatever you use.</li>"
             "<li><strong>Water less often.</strong> Let the top of the soil dry to the depth your plant prefers before watering. Cold, wet soil is a common winter problem.</li>"
             "<li><strong>Move plants off cold glass.</strong> Windowsills in an Ontario January can be much colder than the room.</li>"
             "<li><strong>Keep plants away from heating vents.</strong> Dry, hot air stresses leaves.</li>"
             "<li><strong>Do not feed a struggling plant.</strong> If a plant is stressed, wilting or pest-affected, fix the cause first.</li>"
             "</ul>"),
            ("Planning ahead",
             "<p>As days lengthen in late February and March, watch for new growth and begin feeding again at a normal rate. Dry natural amendments release nutrients gradually, so go by the directions and your plant's pot size. Our <a href=\"/soil-calculator/\">soil calculator</a> works out amounts by pot size, and our <a href=\"/guides/\">gardening guides</a> cover more, including <a href=\"/guides/potted-plants-containers/\">natural amendments for pots and containers</a>.</p>"),
            ("Coming up",
             "<p>Next we look at caring for Christmas and Advent plants such as poinsettias and amaryllis, then a New Year plant reset.</p>"),
        ],
    })
    return B


def build_blog_post(b, B):
    path = f"/blog/{b['slug']}/"
    body = "".join(f"<h2>{esc(h)}</h2>{html}" for h, html in b["sections"])
    ld = [org_ld(),
          {"@context": "https://schema.org", "@type": "BlogPosting", "headline": b["title"].split(" | ")[0], "description": b["desc"],
           "mainEntityOfPage": abs_url(path), "inLanguage": "en-CA",
           "datePublished": b["date"], "dateModified": b["date"],
           "author": {"@type": "Organization", "name": SITE["name"], "url": BASE + "/"},
           "publisher": {"@type": "Organization", "name": SITE["name"], "url": BASE + "/", "logo": {"@type": "ImageObject", "url": abs_url("/img/logo.png?v=3")}},
           "image": abs_url("/img/og-image.jpg?v=3")},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
              {"@type": "ListItem", "position": 2, "name": "Blog", "item": abs_url("/blog/")},
              {"@type": "ListItem", "position": 3, "name": b["h1"][0] + " " + b["h1"][1], "item": abs_url(path)}]}]
    others = "".join(f'<li><a href="/blog/{x["slug"]}/">{esc(x["h1"][0])} {esc(x["h1"][1])}</a></li>' for x in B if x["slug"] != b["slug"])
    more = f"<li><a href=\"/guides/\">Gardening guides</a></li><li><a href=\"/soil-calculator/\">Soil amendment calculator</a></li>"
    out = head(b["title"], b["desc"], path, jsonld=ld) + header()
    out += f"""  <section class="sec"><div class="wrap policy gpage">
    <p class="crumbs"><a href="/">Home</a> / <a href="/blog/">Blog</a></p>
    <h1 class="nm" style="font-size:clamp(34px,6vw,76px)"><b>{esc(b['h1'][0])}</b> <i>{esc(b['h1'][1])}</i></h1>
    <p class="small">Published {esc(b['date'])}</p>
    <p class="lede">{esc(b['intro'])}</p>
    {body}
    <p><a href="/#products">Shop natural amendments</a> or <a href="/#buy">find a local store</a>.</p>
    <h2>Keep reading</h2>
    <ul>{others}{more}</ul>
    <p class="small">Written by the team at {esc(SITE['name'])}, Mississauga, Ontario.</p>
  </div></section>
"""
    return out + footer()


def build_blog_index(B):
    path = "/blog/"
    title = "Blog: Plant Care and Soil Tips | Mario's Super Soil"
    desc = "Seasonal plant care and natural soil tips from Mario's Super Soil, a Canadian maker of natural dry amendments in Mississauga, Ontario."
    items = "".join(f'<li><a href="/blog/{b["slug"]}/"><strong>{esc(b["h1"][0])} {esc(b["h1"][1])}</strong></a><br><span class="small">{esc(b["date"])}</span> {esc(b["short"])}</li>' for b in B)
    ld = [{"@context": "https://schema.org", "@type": "Blog", "name": "Mario's Super Soil blog", "url": abs_url(path),
           "blogPost": [{"@type": "BlogPosting", "headline": b["title"].split(" | ")[0], "url": abs_url(f"/blog/{b['slug']}/"), "datePublished": b["date"]} for b in B]},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
              {"@type": "ListItem", "position": 2, "name": "Blog", "item": abs_url(path)}]}]
    out = head(title, desc, path, jsonld=ld) + header()
    out += f"""  <section class="sec"><div class="wrap policy gpage">
    <h1 class="nm" style="font-size:clamp(40px,7vw,88px)"><b>Plant care</b> <i>blog</i></h1>
    <p class="lede">Seasonal plant care and soil tips from a Canadian company that makes natural dry amendments.</p>
    <ul class="gl">{items}</ul>
    <p>Looking for in-depth answers? See our <a href="/guides/">gardening guides</a>, the free <a href="/soil-calculator/">soil amendment calculator</a> and <a href="/plant-drmario/">Plant Dr. Mario</a> photo diagnosis.</p>
  </div></section>
"""
    return out + footer()


def llms_txt():
    prods = "\n".join(f"- [{full_name(p)}]({abs_url('/products/' + p['slug'] + '/')}): {p['use']}. " + ("Sizes: " + ", ".join(z.split(" (")[0] for z in p["sizes"]) + ("; " + ", ".join(l for l in soon_labels(p["slug"])) + " coming soon." if soon_labels(p["slug"]) else ".")) for p in PRODUCTS)
    gl = "\n".join(f"- [{g['h1'][0]} {g['h1'][1]}]({abs_url('/guides/' + g['slug'] + '/')}): {g['short']}" for g in guides())
    bl = "\n".join(f"- [{b['h1'][0]} {b['h1'][1]}]({abs_url('/blog/' + b['slug'] + '/')}): {b['short']}" for b in blog_posts())
    return f"""# {SITE['name']}

> {SITE['name']} is a Canadian company in Mississauga, Ontario that makes natural dry soil amendments (meals, rock dusts, worm castings, compost and blends) for gardeners and growers. Orders ship across Canada. Wholesale is available to garden centres and stores.

Key facts:
- Location: {SITE['address']['city']}, {SITE['address']['region']}, Canada. Phone {SITE['phone']}. Email {SITE['email']}.
- Products are natural dry amendments with directions in English and French. The 2 lb and 5 lb bags are available now, and the 11 lb (5 kg) is a single large bag.
- Ships within Canada only. Orders of $120 or more include a free 2 lb bag of Level Up 3-3-3 or Flower Power 2-6-4. 30 day returns on unused items.
- Main blends: Level Up 3-3-3 and Flower Power 2-6-4. The 2 lb and 5 lb Super Starter Packs are available now.

## Products
{prods}

## Guides and tools
{gl}
{bl}
- [Soil amendment calculator]({abs_url('/soil-calculator/')}): free tool that works out amounts by plant, bed or pot size.
- [Plant Dr. Mario]({abs_url('/plant-drmario/')}): upload a plant photo for amendment suggestions.

## Business
- [Wholesale for stores]({abs_url('/wholesale/')})
- [Shipping and returns]({abs_url('/shipping-returns/')})
- [Privacy policy]({abs_url('/privacy/')})
"""


def llms_full_txt():
    parts = [llms_txt(), "\n## Product details\n"]
    for p in PRODUCTS:
        parts.append(f"### {full_name(p)}\nURL: {abs_url('/products/' + p['slug'] + '/')}\nNPK: {npk_text(p)}\nBest for: {p['use']}\n" + " ".join(p["desc"]) + f"\nHow to use: {p['how_en']}\nSizes: " + "; ".join(p["sizes"]) + "\n")
    parts.append("\n## FAQ\n")
    for q, a in SITE["faq"]:
        parts.append(f"Q: {q}\nA: {a}\n")
    return "\n".join(parts)


AI_BOTS = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User", "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot-Extended", "Bingbot", "Googlebot"]


# ---------------------------------------------------------------- write


SEARCH_KW = {
    "level-up": "all purpose balanced vegetables herbs flowers beginner blend",
    "flower-power": "bloom flowers fruit phosphorus tomatoes peppers blend",
    "crab-meal": "calcium chitin nitrogen shell",
    "bone-meal": "phosphorus roots blooms fruit bulbs",
    "kelp-meal": "potassium seaweed trace minerals",
    "alfalfa-meal": "nitrogen potassium growth triacontanol",
    "feather-meal": "nitrogen leaves green lawn",
    "blood-meal": "nitrogen fast yellow leaves bloodmeal",
    "soft-rock-phosphate": "phosphorus colloidal slow release",
    "gypsum": "clay calcium sulfur sulphur loosen soil",
    "oyster-shell-flour": "calcium ph lime shell",
    "dolomite-lime": "lime ph acid calcium magnesium raise",
    "basalt-rock-dust": "minerals silica remineralize rock dust trace",
    "worm-castings": "vermicast worm poop biology microbes seed starting",
    "compost-blend": "organic matter soil improver tea topsoil",
}


# Things people search for that we do not sell: (search words, our similar products, note shown above them)
SEARCH_ALT = [
    (["nitrogen booster", "high nitrogen", "urea"], ["blood-meal", "feather-meal", "alfalfa-meal"], "high-nitrogen natural amendments"),
    (["fish", "fish emulsion", "fish meal", "fish bone", "fish hydrolysate"], ["crab-meal", "bone-meal", "kelp-meal"], "seafood-based natural amendments"),
    (["bat guano", "guano", "rock phosphate", "high phosphorus", "bloom booster", "flower booster", "bloom"], ["flower-power", "bone-meal", "soft-rock-phosphate"], "phosphorus for roots and blooms"),
    (["azomite", "glacial rock dust", "greensand", "rock dust", "trace minerals", "remineralize"], ["basalt-rock-dust", "kelp-meal", "oyster-shell-flour"], "mineral and trace element sources"),
    (["lime", "garden lime", "agricultural lime", "calcium carbonate", "raise ph", "ph up", "sweet soil"], ["dolomite-lime", "oyster-shell-flour"], "calcium sources that help balance pH"),
    (["epsom", "epsom salt", "magnesium sulfate", "magnesium", "langbeinite", "k-mag", "kmag"], ["dolomite-lime", "gypsum", "basalt-rock-dust"], "calcium, magnesium and sulfur sources"),
    (["potash", "sulfate of potash", "potassium", "sul-po-mag"], ["kelp-meal", "alfalfa-meal", "level-up"], "potassium sources"),
    (["manure", "cow manure", "chicken manure", "mushroom compost", "peat", "topsoil", "top soil", "soil conditioner", "humus"], ["compost-blend", "worm-castings"], "soil builders"),
    (["miracle gro", "miracle-gro", "fertilizer", "fertiliser", "plant food", "all purpose", "20-20-20", "synthetic", "npk", "tomato food", "vegetable food"], ["level-up", "flower-power", "worm-castings"], "natural all-purpose options"),
    (["seaweed", "seaweed extract", "sea kelp", "ocean"], ["kelp-meal"], "seaweed-based amendments"),
    (["potting soil", "potting mix", "soil mix", "coco", "seed starting", "seedlings"], ["worm-castings", "compost-blend", "level-up"], "good to mix into your potting soil"),
    (["lawn", "grass", "turf"], ["feather-meal", "level-up", "compost-blend"], "good for lawns"),
    (["chitin", "crab", "shellfish"], ["crab-meal"], "crab meal is a chitin-rich source of calcium and nitrogen"),
    (["epsom"], [], ""),
]


def search_index():
    items = []
    for p in PRODUCTS:
        rows = price_rows(p["slug"])
        items.append({"t": full_name(p), "u": f"/products/{p['slug']}/", "i": f"/img/{p['f']}-front.webp?v=2",
                      "d": p["use"] + (", from $%.2f" % min(x[1] for x in rows) if rows else ""),
                      "k": " ".join([p["use"], npk_text(p), dict(CATS).get(p.get("cat"), ""), SEARCH_KW.get(p["slug"], ""), " ".join(p["ben"])])})
    sp = next((b for b in SITE["blends"] if b["id"] == "starter-pack"), None)
    if sp:
        items.append({"t": "Super Starter Pack", "u": KIT_PATH, "i": "/img/levelup-front.webp?v=2", "d": " · ".join(f"{l} ${v:,.2f}" for l, v in price_rows("super-starter-pack")),
                      "k": "starter kit beginner gift bundle level up flower power kelp alfalfa compost worm castings"})
    for g in guides():
        items.append({"t": g["h1"][0] + " " + g["h1"][1], "u": f"/guides/{g['slug']}/", "g": "Guide", "d": g["short"], "k": g["title"]})
    for b in blog_posts():
        items.append({"t": b["h1"][0] + " " + b["h1"][1], "u": f"/blog/{b['slug']}/", "g": "Blog", "d": b["short"], "k": b["title"]})
    for t, u, d, k in [("Soil amendment calculator", "/soil-calculator/", "How much to use for your bed or pot", "calculator how much dose"),
                       ("Plant Dr. Mario", "/plant-drmario/", "Upload a plant photo for help", "diagnose problem sick yellow leaves photo"),
                       ("Wholesale for stores", "/wholesale/", "Stock Mario's Super Soil in your shop", "retail store garden centre bulk"),
                       ("Shipping and returns", "/shipping-returns/", "Shipping rates, delivery times, returns", "delivery refund postage")]:
        items.append({"t": t, "u": u, "g": "Page", "d": d, "k": k})
    alt = [{"w": w, "u": [f"/products/{x}/" for x in sl], "n": n} for w, sl, n in SEARCH_ALT if sl]
    return {"items": items, "alt": alt, "pop": ["/products/level-up/", "/products/flower-power/", "/products/worm-castings/"]}


def chat_kb():
    """Knowledge for the Ask Mario chat assistant (api/chat_kb.json). Only facts that already appear on the site."""
    L, prods = [], []
    for p in PRODUCTS:
        pr = price_rows(p["slug"])
        price = ("from $%.2f" % min(x[1] for x in pr)) if pr else ""
        prods.append({"slug": p["slug"], "name": full_name(p), "url": f"/products/{p['slug']}/", "price": price})
        L.append(f"[{p['slug']}] {full_name(p)} | NPK {npk_text(p)} | {p['use']}\n  About: " + " ".join(p["desc"]) + f"\n  How to use: {p['how_en']}\n  Sizes: " + "; ".join(p["sizes"]) + (f"\n  Prices (CAD, before tax and shipping): " + ", ".join(f"{a} ${b:.2f}" for a, b in pr) if pr else ""))
    for b in SITE["blends"]:
        slug = b["id"]
        if any(q["slug"] == slug for q in PRODUCTS):
            continue
        name = (b["a"] + " " + b["b"]).strip()
        prods.append({"slug": slug, "name": name, "url": KIT_PATH if slug == "starter-pack" else "/#products", "price": ("from $%.2f" % b["from"]) if b.get("from") else ""})
        rows = "; ".join(f"{k}: {v}" for k, v in b.get("rows", []))
        L.append(f"[{slug}] {name} | blend | {b['tagline']} {b['text']}\n  {rows}" + (f"\n  Price: {kit_label(b)}" if b.get("price_label") else (f"\n  Price: from ${b['from']:.2f} CAD" if b.get("from") else "")))
    L.append("GOOD TO KNOW\n- We ship across Canada only, from Mississauga, Ontario. Shipping is a flat rate by order weight, shown in the cart before paying. Tax is worked out at checkout. Most orders arrive in 2 to 3 business days; allow 2 to 10.\n- Orders of $120 or more include a free 2 lb bag of Level Up 3-3-3 or Flower Power 2-6-4 (chosen in the cart).\n- Returns: within 30 days of receiving, unused and in original packaging; email us first; the customer pays return shipping. Damaged or wrong items: contact us with photos.\n- Bag sizes: 2 lb is available now. Most dry products come in 2 lb, 5 lb and 11 lb (5 kg) sizes; each product page lists its sizes and prices.\n- Directions are printed in English and French.\n- Stores and wholesale: stores can apply at /wholesale/. A list of shops that carry us is in the Where to buy section on the home page.\n- Tools: soil amendment calculator at /soil-calculator/, plant photo help at /plant-drmario/, guides at /guides/.\n- Contact: " + SITE["email"] + ", phone " + SITE["phone"] + ". Hours: " + "; ".join(f"{a} {b}" for a, b in SITE["hours"]) + " (Eastern time).")
    if SITE.get("coming_soon", {}).get("chat"): L.append(SITE["coming_soon"]["chat"])
    L.append("FAQ\n" + "\n".join(f"Q: {q}\nA: {a}" for q, a in SITE["faq"]))
    return {"products": prods, "text": "\n\n".join(L)}

def main():
    sync_prices()
    pages = {"index.html": build_home(), "404.html": build_404(), "soil-calculator/index.html": build_calculator(), "plant-drmario/index.html": build_drmario(), "cart/index.html": build_cart(), "order-complete/index.html": build_order_complete(), "account/index.html": build_account(), "partner/index.html": build_partner(), "admin/index.html": build_admin(), "wholesale/index.html": build_wholesale(), "shipping-returns/index.html": build_policy(), "privacy/index.html": build_privacy(), "contact/index.html": build_contact(), "prices/index.html": build_prices()}
    for p in PRODUCTS:
        pages[f"products/{p['slug']}/index.html"] = build_product(p)
    G = guides()
    pages["products/super-starter-pack/index.html"] = build_kit_page()
    pages["guides/index.html"] = build_guides_index(G)
    for g in G:
        pages[f"guides/{g['slug']}/index.html"] = build_guide(g, G)
    B = blog_posts()
    pages["blog/index.html"] = build_blog_index(B)
    for b in B:
        pages[f"blog/{b['slug']}/index.html"] = build_blog_post(b, B)

    old = json.loads(HASH_FILE.read_text()) if HASH_FILE.exists() else {}
    new = {}
    for rel, content in pages.items():
        f = ROOT / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(content)
        h = hashlib.sha1(content.encode()).hexdigest()
        lastmod = old.get(rel, {}).get("lastmod", TODAY) if old.get(rel, {}).get("hash") == h else TODAY
        new[rel] = {"hash": h, "lastmod": lastmod}
    HASH_FILE.write_text(json.dumps(new, indent=2, sort_keys=True) + "\n")
    (ROOT / "assets/search-index.json").write_text(json.dumps(search_index(), ensure_ascii=False, separators=(",", ":")))
    (ROOT / "api/chat_kb.json").write_text(json.dumps(chat_kb(), ensure_ascii=False, indent=1) + "\n")

    # sitemap (indexable pages only)
    urls = ""
    for rel in ["index.html", "soil-calculator/index.html", "plant-drmario/index.html", "wholesale/index.html", "shipping-returns/index.html", "privacy/index.html", "contact/index.html", "prices/index.html", "guides/index.html"] + [f"guides/{g['slug']}/index.html" for g in G] + ["blog/index.html"] + [f"blog/{b['slug']}/index.html" for b in B] + [f"products/{p['slug']}/index.html" for p in PRODUCTS] + ["products/super-starter-pack/index.html"]:
        loc = BASE + "/" + rel.replace("index.html", "")
        prio = "1.0" if rel == "index.html" else "0.8"
        urls += f"  <url><loc>{loc}</loc><lastmod>{new[rel]['lastmod']}</lastmod><priority>{prio}</priority></url>\n"
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n")

    if SITE["staging"]:
        robots = "User-agent: *\nDisallow: /\n"
    else:
        robots = f"User-agent: *\nContent-Signal: search=yes, ai-input=yes, ai-train=yes\nAllow: /\nDisallow: /data/\nDisallow: /tools/\nDisallow: /admin/\nDisallow: /api/\nDisallow: /cart/\nDisallow: /account/\nDisallow: /partner/\n\nSitemap: {BASE}/sitemap.xml\n"
        robots += "\n# AI assistants and search engines are welcome to read and recommend this site.\n" + "".join(f"User-agent: {b}\nAllow: /\nDisallow: /api/\nDisallow: /admin/\nDisallow: /cart/\nDisallow: /account/\nDisallow: /partner/\n\n" for b in AI_BOTS)
    (ROOT / "robots.txt").write_text(robots)
    (ROOT / "llms.txt").write_text(llms_txt())
    (ROOT / "home.md").write_text(llms_txt())
    card = {"$schema": "https://static.modelcontextprotocol.io/schemas/mcp-server-card/v1.json", "version": "1.0", "protocolVersion": "2025-06-18",
            "name": "marios-super-soil", "title": SITE["name"], "description": "Read-only product, price and contact information for Mario's Super Soil, a Canadian maker of natural dry soil amendments.",
            "serverInfo": {"name": "marios-super-soil", "title": SITE["name"], "version": "1.0.0"}, "documentationUrl": BASE + "/llms.txt",
            "transport": {"type": "streamable-http", "endpoint": BASE + "/api/mcp.php"}, "endpoint": BASE + "/api/mcp.php",
            "capabilities": {"tools": {"listChanged": False}},
            "tools": [{"name": "search_products", "description": "Search products by need or name"}, {"name": "get_prices", "description": "List prices in CAD by size"}, {"name": "get_store_info", "description": "Contact details, hours and shipping area"}],
            "authentication": {"required": False}}
    (ROOT / ".well-known/mcp").mkdir(parents=True, exist_ok=True)
    (ROOT / ".well-known/mcp/server-card.json").write_text(json.dumps(card, indent=2) + "\n")
    (ROOT / "llms-full.txt").write_text(llms_full_txt())
    print(f"built {len(pages)} pages; staging={SITE['staging']}")


if __name__ == "__main__":
    main()
