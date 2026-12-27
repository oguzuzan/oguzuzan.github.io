"""Turn data.json + content.py + img/ into the finished site in _site/.
Usage: python scripts/build.py [public address, e.g. https://name.github.io] [output folder]"""
import hashlib, html, json, pathlib, re, shutil, sys
from datetime import date

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from content import P, BIO, GOOGLE_VERIFICATION, FORM_KEY
from content_tr import BIO_TR, TOPIC, TR
from scenes import scene, CSS
from PIL import Image, ImageDraw

SITE = (sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].startswith("http") else "http://localhost:8123").rstrip("/")
OUT = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "_site"
NAME = "Oguz Enver Uzan"
PHOTO = "oguz-enver-uzan"  # img/oguz-enver-uzan.jpg and -small.jpg
KAGGLE, LINKEDIN, MEDIUM = "https://www.kaggle.com/oguzuzan", "https://www.linkedin.com/in/oguzenveruzan/", "https://medium.com/@oguzenveruzan"
UI = {
 "en": dict(work="Projects", contact="Contact", cta="Let’s talk", rank="Kaggle notebook rank", score="Kaggle score", new="New", bio=BIO, job="data scientist in Warsaw", near="Similar projects",
    fresh="Projects and rank come from Kaggle. Last updated", open="Read the notebook on Kaggle", chart="Chart from the project notebook", locale="en-GB",
    all="All", vision="Vision", language="Language and audio", tabular="Tabular", experiment="Experiments", other="Türkçe",
    name="Your name", mail="Your email", msg="Message", send="Send message", sending="Sending…", sent="Thanks, your message is on its way. I’ll reply by email.",
    fail="That didn’t go through. Please try again, or write to me on LinkedIn.", note="Messages reach me through Web3Forms.",
    months="January February March April May June July August September October November December".split()),
 "tr": dict(work="Projeler", contact="İletişim", cta="Konuşalım", rank="Kaggle notebook sıralaması", score="Kaggle puanı", new="Yeni", bio=BIO_TR, job="veri bilimci, Varşova", near="Benzer projeler",
    fresh="Projeler ve sıralama Kaggle’dan gelir. Son güncelleme", open="Notebook’u Kaggle’da oku", chart="Proje notebook’undan grafik", locale="tr-TR",
    all="Tümü", vision="Görüntü", language="Dil ve ses", tabular="Tablo verisi", experiment="Deneyler", other="English",
    name="Adın", mail="E-posta adresin", msg="Mesajın", send="Mesajı gönder", sending="Gönderiliyor…", sent="Teşekkürler, mesajın yola çıktı. E-postayla cevap vereceğim.",
    fail="Mesaj gönderilemedi. Tekrar dene ya da LinkedIn’den yaz.", note="Mesajlar bana Web3Forms üzerinden ulaşır.",
    months="Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık".split()),
}
VER = hashlib.md5(((ROOT / "app.js").read_text("utf-8") + (ROOT / "style.css").read_text("utf-8") + CSS).encode()).hexdigest()[:8]  # makes browsers fetch changed files
PERSON = {"@type": "Person", "name": NAME, "alternateName": "Oğuz Enver Uzan", "jobTitle": "Data Scientist", "url": f"{SITE}/", "image": {"@type": "ImageObject", "url": f"{SITE}/img/{PHOTO}.jpg", "contentUrl": f"{SITE}/img/{PHOTO}.jpg", "width": 1200, "height": 1200, "caption": NAME}, "description": BIO,
          "address": {"@type": "PostalAddress", "addressLocality": "Warsaw", "addressCountry": "PL"}, "sameAs": [KAGGLE, LINKEDIN, MEDIUM]}
esc = lambda s: html.escape(str(s), quote=True)


def day(iso, u):
    y, m, d = map(int, iso.split("-"))
    return f"{d} {u['months'][m - 1]} {y}"


def clean(title):
    title = re.sub(r"[\U0001F000-\U0001FFFF\u2600-\u27BF\u2B00-\u2BFF\u200d\ufe0f]", "", title)
    return re.sub(r"\s+", " ", re.sub(r"\s*\|\s*", ": ", title)).strip(" :")


def guess(n):
    s = " ".join([n["title"], *n["tags"], n["source"]]).lower()
    for pattern, group in [(r"audio|voice|speech|music|nlp|text|language|llm|\brag\b|question", "language"),
                           (r"image|vision|segment|detection|satellite|diffusion|\bgan|x-ray|\bct\b|mri", "vision"),
                           (r"reinforcement|robot|simulat|causal|experiment", "experiment")]:
        if re.search(pattern, s):
            return group
    return "tabular"


def share(name):
    """link preview picture; the home one stands in until scripts/share.py has drawn it"""
    return f"share/{name}.jpg" if (ROOT / "img" / "share" / f"{name}.jpg").exists() else "share/home.jpg"


def words(n, lang):
    return n["text"][lang] or n["text"]["en"]


def load():
    data = json.loads((ROOT / "data.json").read_text("utf-8"))
    now = date.fromisoformat(data["updated"])
    for n in data["notebooks"]:
        c = P.get(n["slug"], {})
        n["group"], n["big"] = c.get("group") or guess(n), c.get("big", 99)
        n["credit"] = c.get("credit")
        about = n.get("about", "")
        auto = [clean(n["title"]), about[:120].rsplit(" ", 1)[0] + "…" if len(about) > 120 else about, "", about]
        n["text"] = {"en": c.get("text", auto), "tr": TR.get(n["slug"])}
        n["topic"] = dict(zip(["en", "tr"], TOPIC.get(n["slug"], ("", ""))))
        n["share"] = share(n["slug"])
        n["fresh"] = (now - date.fromisoformat(n["created"])).days < 30
    data["notebooks"].sort(key=lambda n: n["created"], reverse=True)
    data["notebooks"].sort(key=lambda n: n["big"])
    return data


def size(name):
    with Image.open(ROOT / "img" / name) as im:
        return f'width="{im.width}" height="{im.height}"'


def cover(n):
    bg, svg = scene(n["slug"], n["group"])
    return f'<div class="cover" style="--mat:{bg}">{svg}%s</div>'


def figure(n, up, f, k, lang):
    img = f'<img src="{up}img/{f}" {size(f)} loading="lazy" decoding="async" alt="{esc(n["topic"][lang] or words(n, lang)[0])}: {esc(UI[lang]["chart"])} {k}">'
    if f == n.get("cover") and n.get("still"):  # animated figure: standing version for reduced motion
        return f'<picture><source media="(prefers-reduced-motion:reduce)" srcset="{up}img/{n["still"]}">{img}</picture>'
    return img


def facts(n, lang):
    u = UI[lang]
    score = f'{n["score"]:.3f}'.rstrip("0") if n.get("score") else ""
    if lang == "tr":
        score = score.replace(".", ",")
    if score in words(n, lang)[2]:  # already in the headline result
        score = ""
    return ", ".join(filter(None, [u[n["group"]], n["created"][:4], f'{u["score"]} {score}' if score else ""]))


path = lambda slug="", lang="en": ("tr/" if lang == "tr" else "") + (f"projects/{slug}/" if slug else "")
other = lambda lang: "tr" if lang == "en" else "en"
langs = lambda n: [k for k in UI if n["text"][k]]  # languages this project has a page in


def page(slug, lang, title, desc, body, ld, image, both=True, home=False):
    here, up = path(slug, lang), "../" * path(slug, lang).count("/")
    alt = "".join(f'<link rel="alternate" hreflang="{k}" href="{SITE}/{path(slug, l)}">\n' for k, l in [("en", "en"), ("tr", "tr"), ("x-default", "en")]) if both else ""
    verify = f'<meta name="google-site-verification" content="{esc(GOOGLE_VERIFICATION)}">\n' if GOOGLE_VERIFICATION and home else ""
    ld = json.dumps(ld, ensure_ascii=False).replace("</", "<" + chr(92) + "/")
    out = f'''<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="author" content="{NAME}">
<meta name="robots" content="index,follow,max-image-preview:large">
{verify}<link rel="canonical" href="{SITE}/{here}">
{alt}<meta property="og:site_name" content="{NAME}">
<meta property="og:locale" content="{"tr_TR" if lang == "tr" else "en_GB"}">
<meta property="og:type" content="{'website' if home else 'article'}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{SITE}/{here}">
<meta property="og:image" content="{SITE}/img/{image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(title)}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/icon-192.png" type="image/png" sizes="192x192">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta name="theme-color" content="#1c3cff">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400..900&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{up}style.css?{VER}">
<script type="application/ld+json">{ld}</script>
</head>
<body>
{body}
<script src="{up}app.js?{VER}"></script>
</body>
</html>
'''
    f = OUT / here / "index.html"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(out, encoding="utf-8", newline="\n")


def form(u):
    if not FORM_KEY:
        return ""
    return f'''<form id="mail" action="https://api.web3forms.com/submit" method="post" data-wait="{esc(u["sending"])}" data-ok="{esc(u["sent"])}" data-no="{esc(u["fail"])}">
<input type="hidden" name="access_key" value="{esc(FORM_KEY)}"><input type="hidden" name="subject" value="Message from oguzenveruzan.com">
<input type="checkbox" name="botcheck" hidden tabindex="-1" autocomplete="off">
<label>{u["name"]}<input name="name" autocomplete="name" maxlength="100" required></label>
<label>{u["mail"]}<input type="email" name="email" autocomplete="email" maxlength="200" required></label>
<label class="wide">{u["msg"]}<textarea name="message" rows="5" maxlength="5000" required></textarea></label>
<button>{u["send"]}</button><p role="status">{u["note"]}</p>
</form>
'''


def footer(u, extra=""):
    return f'''<footer id="contact"><div class="in">
<h2>{u["cta"]}</h2>
{form(u)}<div class="links"><a href="{LINKEDIN}">LinkedIn</a> <a href="{KAGGLE}">Kaggle</a> <a href="{MEDIUM}">Medium</a></div>
{extra}</div></footer>'''


def card(n, lang, up, i=None, big=False):
    u = UI[lang]
    t, say, res = words(n, lang)[:3]
    to = path(n["slug"], lang if n["text"][lang] else "en")
    badge = f'<span class="new">{u["new"]}</span>' if n["fresh"] else ""
    return (f'<a class="card{" big" if big else ""}" data-g="{n["group"]}" href="{up}{to}"' + (f' style="view-transition-name:p{i}"' if i is not None else "") + ">"
            + cover(n).replace("%s", badge) + f'<div class="txt"><h3><span>{esc(t)}</span></h3>'
            + (f'<p class="say">{esc(say)}</p>' if say else "") + f'<p class="{"res" if res else "meta"}">{esc(res or facts(n, lang))}</p></div></a>\n')


def home(data, lang):
    u, items, up = UI[lang], data["notebooks"], "../" * path("", lang).count("/")
    k, letters = 0, []
    for w in ["Oguz Enver", "Uzan"]:
        s = ""
        for ch in w:
            s += " " if ch == " " else f'<i style="--i:{k}">{ch}</i>'
            k += 1
        letters.append(f'<span aria-hidden="true">{s}</span>')
    cards = "".join(card(n, lang, up, i, n["big"] < 99) for i, n in enumerate(items))
    chips = "".join(f'<button type="button" data-f="{g}" aria-pressed="{"true" if g == "all" else "false"}">{u[g]}</button>' for g in ["all", "vision", "language", "tabular", "experiment"])
    rank = json.dumps({"history": data["history"], "label": u["rank"], "locale": u["locale"]}, ensure_ascii=False)
    body = f'''<header id="hero">
<div class="in"><nav><a href="#work">{u["work"]}</a> <a href="#contact">{u["contact"]}</a> <a class="lang" href="{up}{path("", other(lang))}" hreflang="{other(lang)}" lang="{other(lang)}">{u["other"]}</a></nav></div>
<div class="in intro">
<h1 aria-label="{NAME}">{" ".join(letters)}</h1>
<p>{esc(u["bio"])}</p>
<div class="links"><a href="{KAGGLE}">Kaggle</a> <a href="{LINKEDIN}">LinkedIn</a></div>
</div>
<svg id="climb" aria-hidden="true"><path id="land" fill="var(--bg)"/><path id="ridge" fill="none" stroke="#ffd60a" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/><circle id="halo" r="20" fill="#ffd60a" opacity=".3"/><circle id="dot" r="9" fill="#ffd60a"/></svg>
<div id="tag"><b>{data["rank"]}</b> <span>{u["rank"]}</span></div>
<img class="me" id="me" draggable="false" src="{up}img/{PHOTO}.jpg" srcset="{up}img/{PHOTO}-small.jpg 560w, {up}img/{PHOTO}.jpg 1200w" sizes="160px" width="1200" height="1200" alt="{NAME}, {u["job"]}">
</header>
<main id="work" class="in">
<div class="top"><h2>{u["work"]}<sup>{len(items)}</sup></h2><div id="filters" hidden>{chips}</div></div>
<div id="grid">
{cards}</div>
</main>
{footer(u, f'<p>{u["fresh"]}: {day(data["updated"], u)}.</p>')}
<script type="application/json" id="rank">{rank}</script>'''
    ld = [{"@context": "https://schema.org", "@type": "ProfilePage", "inLanguage": lang, "dateModified": data["updated"], "url": f"{SITE}/{path('', lang)}", "mainEntity": PERSON,
           "hasPart": [{"@type": "CreativeWork", "name": words(n, lang)[0], "url": f"{SITE}/{path(n['slug'], lang if n['text'][lang] else 'en')}"} for n in items]}]
    if lang == "en":  # Google takes the site name shown above results from here
        ld.insert(0, {"@context": "https://schema.org", "@type": "WebSite", "name": NAME, "alternateName": ["Oğuz Enver Uzan", "oguzenveruzan.com"], "url": f"{SITE}/"})
    page("", lang, NAME, u["bio"], body, ld, share("home"), home=True)


def near(items, n, lang):
    """three projects from the same group, starting after this one so that every project gets linked"""
    i = items.index(n)
    ring = items[i + 1:] + items[:i]
    return sorted(ring, key=lambda m: m["group"] != n["group"])[:3]


def project(data, i, lang):
    items, u = data["notebooks"], UI[lang]
    n, prev, nxt = items[i], items[i - 1], items[(i + 1) % len(items)]
    slug, up = n["slug"], "../" * path(n["slug"], lang).count("/")
    t, say, res, text = n["text"][lang]
    topic, both, back = n["topic"][lang], len(langs(n)) == 2, path("", lang)
    link = lambda m: f'<a href="{up}{path(m["slug"], lang if m["text"][lang] else "en")}">{esc(words(m, lang)[0])}</a>'
    figs = "".join(figure(n, up, f, k, lang) for k, f in enumerate(filter(None, [n.get("cover"), *n.get("more", [])]), 1))
    switch = f'<a class="lang" href="{up}{path(slug, other(lang))}" hreflang="{other(lang)}" lang="{other(lang)}">{u["other"]}</a>' if both else ""
    body = f'''<div class="bar"><div class="in">
<nav><a href="{up}{back}">{NAME}</a> <a href="{up}{back}#work">{u["work"]}</a> {switch}</nav>
<div class="lead"><h1>{esc(t)}</h1><p>{esc(say)}</p></div>
</div></div>
<main class="in">
<div class="shot">{cover(n).replace("%s", "")}</div>
<div class="body"><div>{f"<strong>{esc(res)}</strong>" if res else ""}<p class="meta">{esc(facts(n, lang))}</p></div>
<div>{f"<h2>{esc(topic)}</h2>" if topic else ""}<p>{esc(text)}</p>{f'<p class="meta">{esc(n["credit"])}</p>' if n["credit"] else ""}<a class="go" href="https://www.kaggle.com/code/oguzuzan/{slug}">{u["open"]}</a></div></div>
{f'<div class="figs">{figs}</div>' if figs else ""}
<section class="near"><h2>{u["near"]}</h2><div class="row">
{"".join(card(m, lang, up) for m in near(items, n, lang))}</div></section>
<div class="next">{link(prev)}{link(nxt)}</div>
</main>
{footer(u)}'''
    desc = text if len(text) <= 158 else text[:157].rsplit(" ", 1)[0].rstrip(".,") + "…"
    title = " ".join([t if t[-1] in "?!" else t + ":", topic]) if topic else t
    ld = [{"@context": "https://schema.org", "@type": "Article", "headline": title, "description": say or desc, "inLanguage": lang, "datePublished": n["created"], "dateModified": n["updated"],
           "mainEntityOfPage": f"{SITE}/{path(slug, lang)}", "image": [f"{SITE}/img/{f}" for f in [n["share"], n.get("cover")] if f], "author": PERSON, "publisher": PERSON,
           "isBasedOn": f"https://www.kaggle.com/code/oguzuzan/{slug}"},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": NAME, "item": f"{SITE}/{back}"}, {"@type": "ListItem", "position": 2, "name": t}]}]
    page(slug, lang, title, desc, body, ld, n["share"], both)


def icons():
    big = Image.new("RGBA", (768, 768))
    d, k = ImageDraw.Draw(big), 24
    d.rounded_rectangle((0, 0, 767, 767), 8 * k, fill="#1c3cff")
    line = [(x * k, y * k) for x, y in [(6, 22), (13, 19), (18, 21), (26, 9)]]
    d.line(line, fill="#ffd60a", width=4 * k, joint="curve")
    for x, y in line:
        d.ellipse((x - 2 * k, y - 2 * k, x + 2 * k, y + 2 * k), fill="#ffd60a")
    small = lambda s: big.resize((s, s), Image.LANCZOS)
    small(192).save(OUT / "icon-192.png", optimize=True)
    small(48).save(OUT / "favicon.ico", sizes=[(48, 48), (32, 32), (16, 16)])
    square = Image.new("RGB", (768, 768), "#1c3cff")
    square.paste(big, (0, 0), big)
    square.resize((180, 180), Image.LANCZOS).save(OUT / "apple-touch-icon.png", optimize=True)


LOST = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Page not found</title>
<link rel="icon" href="/favicon.ico"><link href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400..900&display=swap" rel="stylesheet"><link rel="stylesheet" href="/style.css"></head>
<body><div class="bar lost"><div class="in"><h1>Page not found</h1><p>This address doesn’t lead anywhere. <span lang="tr">Bu adreste bir sayfa yok.</span></p>
<div class="links"><a href="/">See the projects</a><a href="/tr/" lang="tr">Projelere git</a></div></div></div></body></html>
'''


def main():
    data = load()
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "img", OUT / "img")
    shutil.copy(ROOT / "app.js", OUT)
    (OUT / "style.css").write_text((ROOT / "style.css").read_text("utf-8") + CSS, encoding="utf-8")
    icons()
    rows, count = "", 0
    alts = lambda slug: "".join(f'<xhtml:link rel="alternate" hreflang="{k}" href="{SITE}/{path(slug, l)}"/>' for k, l in [("en", "en"), ("tr", "tr"), ("x-default", "en")])
    for lang in UI:
        home(data, lang)
        todo = [("", data["updated"], True)]
        for i, n in enumerate(data["notebooks"]):
            if n["text"][lang]:
                project(data, i, lang)
                todo.append((n["slug"], n["updated"], len(langs(n)) == 2))
        for slug, mod, both in todo:
            rows += f"<url><loc>{SITE}/{path(slug, lang)}</loc><lastmod>{mod}</lastmod>{alts(slug) if both else ''}{'' if slug else f'<image:image><image:loc>{SITE}/img/{PHOTO}.jpg</image:loc></image:image>'}</url>\n"
            count += 1
    (OUT / "404.html").write_text(LOST, encoding="utf-8", newline="\n")
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n' + rows + "</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    print(f"built {count} pages for {SITE}")


if __name__ == "__main__":
    main()
