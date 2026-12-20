#!/usr/bin/env python3
"""Static affiliate site generator (no API, no third-party packages).

Reads config.json + products.csv and writes a complete site into ./dist
"""
import csv
import datetime
import html
import json
import os
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).parent
DIST = ROOT / "dist"
esc = html.escape
BUTTON_TEXT = "Shop now on AliExpress"
GUIDES = {}


def slugify(text):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:60].strip("-") or "item"


def load_config():
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    env_url = (os.environ.get("SITE_URL") or os.environ.get("URL") or "").strip()
    cfg["base_url"] = (env_url or cfg.get("base_url", "")).rstrip("/")
    return cfg


def load_products():
    products, used, warnings = [], set(), []
    with open(ROOT / "products.csv", newline="", encoding="utf-8-sig") as f:
        for n, row in enumerate(csv.DictReader(f), start=2):
            row = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
            title, link = row.get("title", ""), row.get("link", "")
            if not title:
                continue
            if not link.startswith("https://") or "aliexpress" not in link:
                warnings.append(f"products.csv line {n}: '{title}' skipped (link must be an https AliExpress affiliate link)")
                continue
            if "REPLACE_ME" in link:
                warnings.append(f"products.csv line {n}: '{title}' still uses a sample link")
            slug, i = slugify(title), 2
            while slug in used:
                slug = f"{slugify(title)}-{i}"
                i += 1
            used.add(slug)
            cat = row.get("category") or "More"
            products.append({
                "title": title, "image": row.get("image", ""), "price": row.get("price", ""),
                "link": link, "category": cat, "cslug": slugify(cat),
                "description": row.get("description", ""), "best_for": row.get("best_for", ""), "why": row.get("why_picked", ""), "slug": slug,
            })
    return products, warnings


CSS = """
:root{--bg:#f6f7f9;--card:#fff;--text:#1d2330;--muted:#667085;--brand:#e62e04;--line:#e4e7ec}
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--text);line-height:1.5}
a{color:inherit}
.wrap{max-width:1050px;margin:0 auto;padding:0 16px}
header{background:var(--card);border-bottom:1px solid var(--line)}
header .wrap{display:flex;justify-content:space-between;align-items:center;padding:14px 16px;flex-wrap:wrap;gap:8px}
.logo{font-weight:800;font-size:1.3rem;text-decoration:none;color:var(--brand)}
nav a{margin-left:14px;text-decoration:none;color:var(--muted);font-size:.95rem}
.notice{background:#fff7ed;border-bottom:1px solid #fed7aa;font-size:.82rem;padding:6px 0;color:#9a3412}
.hero{padding:28px 0 8px}
.hero h1{margin:0 0 6px;font-size:1.7rem}
.hero p{margin:0;color:var(--muted)}
#q{width:100%;padding:12px 14px;margin:16px 0;border:1px solid var(--line);border-radius:10px;font-size:1rem}
.cats{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:8px}
.cats a{background:var(--card);border:1px solid var(--line);border-radius:999px;padding:4px 12px;font-size:.85rem;text-decoration:none}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:16px;padding:12px 0 32px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden;display:flex;flex-direction:column}
.thumb{display:block;aspect-ratio:1/1;background:#eef0f4}
.thumb img{width:100%;height:100%;object-fit:cover;display:block}
.ph{height:100%;display:flex;align-items:center;justify-content:center;font-size:3rem}
.body{padding:12px;display:flex;flex-direction:column;gap:6px;flex:1}
.body h3{margin:0;font-size:.98rem}
.body h3 a{text-decoration:none}
.cat{font-size:.75rem;color:var(--muted);text-decoration:none;text-transform:uppercase;letter-spacing:.04em}
.price{font-weight:700}
.btn{margin-top:auto;display:block;text-align:center;background:var(--brand);color:#fff;text-decoration:none;padding:10px;border-radius:8px;font-weight:600;font-size:.92rem}
.product{display:grid;grid-template-columns:1fr 1fr;gap:24px;padding:24px 0}
.product .pic{background:#eef0f4;border-radius:12px;overflow:hidden;aspect-ratio:1/1}
.product .pic img{width:100%;height:100%;object-fit:cover}
.small{font-size:.82rem;color:var(--muted)}
footer{border-top:1px solid var(--line);background:var(--card);padding:20px 0;margin-top:20px;font-size:.85rem;color:var(--muted)}
.guide h2{font-size:1rem;margin:14px 0 4px}
.tips{margin:0;padding-left:1.2em}
.why{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px;margin:14px 0}
.why p{margin:4px 0 0}
.page{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:20px;margin:24px 0}
@media(max-width:700px){.product{grid-template-columns:1fr}}
"""


def layout(cfg, title, desc, body, prefix, path):
    full_title = title if title == cfg["site_name"] else f"{title} | {cfg['site_name']}"
    canonical = f'<link rel="canonical" href="{esc(cfg["base_url"] + path)}">' if cfg["base_url"] else ""
    year = datetime.datetime.now(datetime.timezone.utc).year
    return f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(desc)}">
{canonical}
<link rel="stylesheet" href="{prefix}style.css">
</head><body>
<div class="notice"><div class="wrap">Affiliate disclosure: we earn a commission if you buy through our links, at no extra cost to you.</div></div>
<header><div class="wrap"><a class="logo" href="{prefix}">{esc(cfg['site_name'])}</a>
<nav><a href="{prefix}">Home</a><a href="{prefix}about/">About</a><a href="{prefix}disclosure/">Disclosure</a><a href="{prefix}privacy/">Privacy</a></nav></div></header>
<main class="wrap">{body}</main>
<footer><div class="wrap">
<p>&copy; {year} {esc(cfg['site_name'])}. {esc(cfg.get('price_note', ''))}</p>
<p>As an AliExpress affiliate we earn from qualifying purchases. Product names and images belong to their respective owners.</p>
</div></footer>
</body></html>"""


def card(p, prefix):
    img = (f'<img src="{esc(p["image"])}" alt="{esc(p["title"])}" loading="lazy" referrerpolicy="no-referrer">'
           if p["image"] else '<div class="ph">&#128241;</div>')
    price = f'<span class="price">{esc(p["price"])}</span>' if p["price"] else ""
    return f"""<article class="card" data-s="{esc((p['title'] + ' ' + p['category']).lower())}">
<a class="thumb" href="{prefix}product/{p['slug']}/">{img}</a>
<div class="body"><a class="cat" href="{prefix}category/{p['cslug']}/">{esc(p['category'])}</a>
<h3><a href="{prefix}product/{p['slug']}/">{esc(p['title'])}</a></h3>{price}
<a class="btn" href="{esc(p['link'])}" target="_blank" rel="sponsored nofollow noopener">{BUTTON_TEXT}</a></div></article>"""


def render_guide(name):
    g = GUIDES.get(name)
    if not g:
        return ""
    tips = "".join(f"<li>{esc(t)}</li>" for t in g.get("tips", []))
    tips_html = f'<h2>What to look for</h2><ul class="tips">{tips}</ul>' if tips else ""
    return f'<div class="page guide"><p>{esc(g.get("intro", ""))}</p>{tips_html}</div>'


def why_html(p):
    if not p["why"]:
        return ""
    return f'<div class="why"><strong>Why we picked it</strong><p>{esc(p["why"])}</p></div>'


def write(rel, content):
    path = DIST / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def main():
    global BUTTON_TEXT, GUIDES
    cfg = load_config()
    gp = ROOT / "categories.json"
    GUIDES = json.loads(gp.read_text(encoding="utf-8")) if gp.exists() else {}
    BUTTON_TEXT = esc(cfg.get("button_text") or BUTTON_TEXT)
    products, warnings = load_products()
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    write("style.css", CSS)

    cats = {}
    for p in products:
        cats.setdefault(p["cslug"], {"name": p["category"], "items": []})["items"].append(p)

    # Home
    chips = "".join(f'<a href="category/{s}/">{esc(c["name"])} ({len(c["items"])})</a>' for s, c in cats.items())
    grid = "".join(card(p, "") for p in products) or "<p>No products yet.</p>"
    script = """<script>
document.getElementById('q').addEventListener('input',function(e){
var t=e.target.value.toLowerCase();
document.querySelectorAll('.card').forEach(function(c){c.style.display=c.dataset.s.indexOf(t)>-1?'':'none'});});
</script>"""
    body = (f'<section class="hero"><h1>{esc(cfg["site_name"])}</h1><p>{esc(cfg["tagline"])}</p></section>'
            f'<input id="q" type="search" placeholder="Search products..." aria-label="Search products">'
            f'<div class="cats">{chips}</div><div class="grid">{grid}</div>{script}')
    write("index.html", layout(cfg, cfg["site_name"], cfg["tagline"], body, "", "/"))

    # Categories
    for s, c in cats.items():
        g = "".join(card(p, "../../") for p in c["items"])
        b = f'<section class="hero"><h1>{esc(c["name"])}</h1></section>{render_guide(c["name"])}<div class="grid">{g}</div>'
        write(f"category/{s}/index.html",
              layout(cfg, c["name"], f"{c['name']} picks from {cfg['site_name']}", b, "../../", f"/category/{s}/"))

    # Products
    for p in products:
        related = [r for r in cats[p["cslug"]]["items"] if r["slug"] != p["slug"]][:3]
        rel_html = ("<h2>More like this</h2><div class='grid'>" + "".join(card(r, "../../") for r in related) + "</div>") if related else ""
        img = (f'<img src="{esc(p["image"])}" alt="{esc(p["title"])}" referrerpolicy="no-referrer">'
               if p["image"] else '<div class="ph">&#128241;</div>')
        price = f'<p class="price">{esc(p["price"])}</p>' if p["price"] else ""
        desc = f'<p>{esc(p["description"])}</p>' if p["description"] else ""
        best = f'<p><strong>Best for:</strong> {esc(p["best_for"])}</p>' if p["best_for"] else ""
        b = (f'<div class="product"><div class="pic">{img}</div><div>'
             f'<a class="cat" href="../../category/{p["cslug"]}/">{esc(p["category"])}</a>'
             f'<h1>{esc(p["title"])}</h1>{price}{desc}{best}{why_html(p)}'
             f'<a class="btn" href="{esc(p["link"])}" target="_blank" rel="sponsored nofollow noopener">{BUTTON_TEXT}</a>'
             f'<p class="small">Prices and availability change. The final price is shown on AliExpress.</p></div></div>{rel_html}')
        write(f"product/{p['slug']}/index.html",
              layout(cfg, p["title"], p["description"] or p["title"], b, "../../", f"/product/{p['slug']}/"))

    # Legal pages
    name = esc(cfg["site_name"])
    contact = f" Contact: {esc(cfg['contact_email'])}." if cfg.get("contact_email") else ""
    write("disclosure/index.html", layout(cfg, "Affiliate Disclosure", "Affiliate disclosure",
          f'<div class="page"><h1>Affiliate Disclosure</h1><p>{name} participates in the AliExpress Affiliate Program. '
          f'When you click a product link and make a purchase, we may earn a commission at no extra cost to you. '
          f'This does not influence the price you pay. Prices and availability can change, so always check the final '
          f'details on AliExpress.{contact}</p></div>', "../", "/disclosure/"))
    write("privacy/index.html", layout(cfg, "Privacy Policy", "Privacy policy",
          f'<div class="page"><h1>Privacy Policy</h1><p>{name} does not collect personal information and has no accounts or forms. '
          f'When you click a link you are taken to AliExpress, which has its own privacy policy and may use cookies to credit '
          f'referrals. If analytics or ads are added to this site later, this page will be updated.{contact}</p></div>', "../", "/privacy/"))

    # SEO files
    write("about/index.html", layout(cfg, "About", f"About {cfg['site_name']}",
          f'<div class="page"><h1>About {name}</h1>'
          f'<p>{name} is a small independent site that collects popular phone and tech accessories from AliExpress: '
          f'chargers, cables, power banks, earbuds, smartwatches, creator gear, repair tools and a few home essentials.</p>'
          f'<h2>How we pick products</h2>'
          f'<p>We browse the AliExpress affiliate catalogue and prefer products with a lot of sales and a high share of positive feedback. '
          f'We group them by category and add short buying guides, so it is easier to know what to look for.</p>'
          f'<h2>What to know before you buy</h2>'
          f'<p>We do not sell anything ourselves. When you tap Shop now, you go to AliExpress, where you pay and where delivery happens. '
          f'We earn a small commission from AliExpress at no extra cost to you. We have not tested every product, '
          f'so read the reviews, check the seller rating and the delivery time on AliExpress before you order. '
          f'Prices and stock change often, and the final price is always the one shown on AliExpress.</p>'
          f'<p>See our <a href="../disclosure/">affiliate disclosure</a> for more.{contact}</p></div>', "../", "/about/"))

    if cfg["base_url"]:
        urls = ["/", "/about/", "/disclosure/", "/privacy/"] + [f"/category/{s}/" for s in cats] + [f"/product/{p['slug']}/" for p in products]
        today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
        sm = "".join(f"<url><loc>{esc(cfg['base_url'] + u)}</loc><lastmod>{today}</lastmod></url>" for u in urls)
        write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')
        write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {cfg['base_url']}/sitemap.xml\n")
    write(".nojekyll", "")

    print(f"Built {len(products)} products in {len(cats)} categories -> {DIST}")
    for w in warnings:
        print("WARNING:", w)
    if not products:
        sys.exit("No valid products found in products.csv")


if __name__ == "__main__":
    main()
