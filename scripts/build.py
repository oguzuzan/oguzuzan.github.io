"""Turn data.json + content.py + img/ into the finished site in _site/.
Usage: python scripts/build.py [public address, e.g. https://name.github.io] [output folder]"""
import hashlib, html, json, pathlib, re, shutil, sys
from datetime import date

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from content import ABOUT, P, BIO, GOOGLE_VERIFICATION, FORM_KEY, INDEXNOW_KEY, TOPIC
from stories import STORY, ARTICLE, WRITTEN
from scenes import scene, standalone, CSS
from PIL import Image, ImageDraw

SITE = (sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].startswith("http") else "http://localhost:8123").rstrip("/")
OUT = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "_site"
NAME = "Oguz Enver Uzan"
LOCAL = "Oğuz Enver Uzan"  # Turkish spelling, so that searches with ğ find the site too
PHOTO = "oguz-enver-uzan"  # img/oguz-enver-uzan.jpg and -small.jpg
KAGGLE, LINKEDIN, MEDIUM = "https://www.kaggle.com/oguzuzan", "https://www.linkedin.com/in/oguzenveruzan/", "https://medium.com/@oguzenveruzan"
U = dict(work="Projects", contact="Contact", cta="Let’s talk", rank="Kaggle notebook rank", score="Kaggle score", new="New", job="data scientist in Warsaw", near="Similar projects",
    fresh="Projects and rank come from Kaggle. Last updated", open="Read the notebook on Kaggle", article="Read the full article on Medium", chart="Chart from the project notebook", locale="en-GB",
    all="All", vision="Vision", language="Language and audio", tabular="Tabular", experiment="Experiments",
    name="Your name", mail="Your email", msg="Message", send="Send message", sending="Sending…", sent="Thanks, your message is on its way. I’ll reply by email.",
    fail="That didn’t go through. Please try again, or write to me on LinkedIn.", note="Messages reach me through Web3Forms.",
    months="January February March April May June July August September October November December".split())
VER = hashlib.md5(((ROOT / "app.js").read_text("utf-8") + (ROOT / "style.css").read_text("utf-8") + CSS).encode()).hexdigest()[:8]  # makes browsers fetch changed files
CHANGED = "2027-01-01"  # last change to the text or markup of all pages: tells Google to read them again
PERSON = {"@type": "Person", "@id": f"{SITE}/#person", "name": NAME, "givenName": "Oguz Enver", "familyName": "Uzan", "alternateName": ["Oğuz Enver Uzan", "Oğuz Uzan", "Oguz Uzan", "Enver Uzan"], "jobTitle": "Data Scientist", "knowsAbout": ["Data science", "Machine learning", "Deep learning", "Computer vision", "Natural language processing", "Time series", "Recommender systems", "Python", "SQL", "Apache Spark", "Hadoop", "TensorFlow"], "url": f"{SITE}/", "image": {"@type": "ImageObject", "url": f"{SITE}/img/{PHOTO}.jpg", "contentUrl": f"{SITE}/img/{PHOTO}.jpg", "width": 1200, "height": 1200, "caption": NAME}, "description": BIO,
          "address": {"@type": "PostalAddress", "addressLocality": "Warsaw", "addressCountry": "PL"}, "sameAs": [KAGGLE, LINKEDIN, MEDIUM]}
esc = lambda s: html.escape(str(s), quote=True)


def day(iso):
    y, m, d = map(int, iso.split("-"))
    return f"{d} {U['months'][m - 1]} {y}"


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


def load():
    data = json.loads((ROOT / "data.json").read_text("utf-8"))
    now = date.fromisoformat(data["updated"])
    for n in data["notebooks"]:
        c = P.get(n["slug"], {})
        n["group"], n["big"] = c.get("group") or guess(n), c.get("big", 99)
        n["credit"] = c.get("credit")
        about = n.get("about", "")
        auto = [clean(n["title"]), about[:120].rsplit(" ", 1)[0] + "…" if len(about) > 120 else about, "", about]
        n["text"], n["topic"] = c.get("text", auto), TOPIC.get(n["slug"], "")
        n["changed"] = max(n["updated"], WRITTEN) if n["slug"] in STORY else n["updated"]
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


def shot(n, up):
    """the drawing on the project page: a real picture that Google Images can index. Browsers take the sharp SVG, crawlers the GIF"""
    gif = f"motion/{n['slug']}.gif"
    if not (ROOT / "img" / gif).exists():  # until scripts/motion.py has drawn it
        return cover(n).replace("%s", "")
    (OUT / "img" / f"motion/{n['slug']}.svg").write_text(standalone(n["slug"], n["group"]), encoding="utf-8", newline="\n")
    return (f'<div class="cover" style="--mat:{scene(n["slug"], n["group"])[0]}"><picture><source type="image/svg+xml" srcset="{up}img/motion/{n["slug"]}.svg?{VER}">'
            f'<img class="scene" src="{up}img/{gif}" {size(gif)} alt="{esc(n["topic"] or n["text"][0])}, animated drawing by {NAME}"></picture></div>')


def figure(n, up, f, k):
    img = f'<img src="{up}img/{f}" {size(f)} loading="lazy" decoding="async" alt="{esc(n["topic"] or n["text"][0])}: {esc(U["chart"])} {k}">'
    if f == n.get("cover") and n.get("still"):  # animated figure: standing version for reduced motion
        return f'<picture><source media="(prefers-reduced-motion:reduce)" srcset="{up}img/{n["still"]}">{img}</picture>'
    return img


def facts(n):
    score = f'{n["score"]:.3f}'.rstrip("0") if n.get("score") else ""
    if score in n["text"][2]:  # already in the headline result
        score = ""
    return ", ".join(filter(None, [U[n["group"]], n["created"][:4], f'{U["score"]} {score}' if score else ""]))


path = lambda slug="": "about/" if slug == "about" else f"projects/{slug}/" if slug else ""


def page(slug, title, desc, body, ld, image, home=False, dates=None):
    here, up = path(slug), "../" * path(slug).count("/")
    stamps = "".join(f'<meta property="article:{k}" content="{v}">\n' for k, v in zip(["published_time", "modified_time", "author"], [*dates, f"{SITE}/"])) if dates else ""
    verify = f'<meta name="google-site-verification" content="{esc(GOOGLE_VERIFICATION)}">\n' if GOOGLE_VERIFICATION and home else ""
    ld = json.dumps(ld, ensure_ascii=False).replace("</", "<" + chr(92) + "/")
    out = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="author" content="{LOCAL}">
<meta name="robots" content="index,follow,max-image-preview:large">
{verify}<link rel="canonical" href="{SITE}/{here}">
<meta property="og:site_name" content="{NAME}">
<meta property="og:locale" content="en_GB">
<meta property="og:type" content="{'website' if home else 'article'}">
{stamps}<meta property="og:title" content="{esc(title)}">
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


def form():
    if not FORM_KEY:
        return ""
    return f'''<form id="mail" action="https://api.web3forms.com/submit" method="post" data-wait="{esc(U["sending"])}" data-ok="{esc(U["sent"])}" data-no="{esc(U["fail"])}">
<input type="hidden" name="access_key" value="{esc(FORM_KEY)}"><input type="hidden" name="subject" value="Message from oguzenveruzan.com">
<input type="checkbox" name="botcheck" hidden tabindex="-1" autocomplete="off">
<label>{U["name"]}<input name="name" autocomplete="name" maxlength="100" required></label>
<label>{U["mail"]}<input type="email" name="email" autocomplete="email" maxlength="200" required></label>
<label class="wide">{U["msg"]}<textarea name="message" rows="5" maxlength="5000" required></textarea></label>
<button>{U["send"]}</button><p role="status">{U["note"]}</p>
</form>
'''


def footer(extra=""):
    return f'''<footer id="contact"><div class="in">
<h2>{U["cta"]}</h2>
{form()}<div class="links"><a href="{LINKEDIN}">LinkedIn</a> <a href="{KAGGLE}">Kaggle</a> <a href="{MEDIUM}">Medium</a></div>
<p>{LOCAL}, {U["job"]}</p>{extra}</div></footer>'''


def card(n, up, i=None, big=False):
    t, say, res = n["text"][:3]
    badge = f'<span class="new">{U["new"]}</span>' if n["fresh"] else ""
    return (f'<a class="card{" big" if big else ""}" data-g="{n["group"]}" href="{up}{path(n["slug"])}"' + (f' style="view-transition-name:p{i}"' if i is not None else "") + ">"
            + cover(n).replace("%s", badge) + f'<div class="txt"><h3><span>{esc(t)}</span></h3>'
            + (f'<p class="say">{esc(say)}</p>' if say else "") + f'<p class="{"res" if res else "meta"}">{esc(res or facts(n))}</p></div></a>\n')


def home(data):
    items = data["notebooks"]
    k, letters = 0, []
    for w in ["Oguz Enver", "Uzan"]:
        s = ""
        for ch in w:
            s += " " if ch == " " else f'<i style="--i:{k}">{ch}</i>'
            k += 1
        letters.append(f'<span aria-hidden="true">{s}</span>')
    cards = "".join(card(n, "", i, n["big"] < 99) for i, n in enumerate(items))
    chips = "".join(f'<button type="button" data-f="{g}" aria-pressed="{"true" if g == "all" else "false"}">{U[g]}</button>' for g in ["all", "vision", "language", "tabular", "experiment"])
    label = f'of {data["of"]:,} in Kaggle notebooks' if data.get("of") else U["rank"]
    rank = json.dumps({"history": data["history"], "label": label, "locale": U["locale"]}, ensure_ascii=False)
    body = f'''<header id="hero">
<div class="in"><nav><a href="#work">{U["work"]}</a> <a href="#contact">{U["contact"]}</a></nav></div>
<div class="in intro">
<h1 aria-label="{NAME}">{" ".join(letters)}</h1>
<p>{esc(BIO)}</p>
<div class="links" data-nosnippet><a href="{KAGGLE}">Kaggle</a> <a href="{LINKEDIN}">LinkedIn</a></div>
</div>
<svg id="climb" aria-hidden="true"><path id="land" fill="var(--bg)"/><path id="ridge" fill="none" stroke="#ffd60a" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/><circle id="halo" r="20" fill="#ffd60a" opacity=".3"/><circle id="dot" r="9" fill="#ffd60a"/></svg>
<div id="tag" data-nosnippet><b>{data["rank"]}</b> <span>{label}</span></div>
<img class="me" id="me" draggable="false" src="img/{PHOTO}.jpg" srcset="img/{PHOTO}-small.jpg 560w, img/{PHOTO}.jpg 1200w" sizes="160px" width="1200" height="1200" alt="{NAME}, {U["job"]}">
</header>
<main id="work" class="in">
<div class="top"><h2 data-n="{len(items)}">{U["work"]}</h2><div id="filters" hidden>{chips}</div></div>
<div id="grid">
{cards}</div>
</main>
{footer(f'<p>{U["fresh"]}: {day(data["updated"])}.</p>')}
<script type="application/json" id="rank">{rank}</script>'''
    # Google takes the site name shown above results from the WebSite entry
    ld = [{"@context": "https://schema.org", "@type": "WebSite", "name": NAME, "alternateName": ["Oğuz Enver Uzan", "oguzenveruzan.com"], "url": f"{SITE}/"},
          {"@context": "https://schema.org", "@type": "ProfilePage", "inLanguage": "en", "dateModified": data["updated"], "url": f"{SITE}/", "primaryImageOfPage": {"@type": "ImageObject", "url": f"{SITE}/img/{share('climb')}", "width": 1200, "height": 630}, "mainEntity": PERSON,
           "hasPart": [{"@type": "CreativeWork", "name": n["text"][0], "url": f"{SITE}/{path(n['slug'])}"} for n in items]}]
    page("", NAME, f"{LOCAL} is a data scientist based in Warsaw. Machine learning projects with charts and results, all shared on Kaggle.", body, ld, share("climb"), home=True)


def pictures(n):
    gif = f"motion/{n['slug']}.gif"
    return list(dict.fromkeys(filter(None, [n["share"], gif if (ROOT / "img" / gif).exists() else "", n.get("cover"), *n.get("more", [])])))


def picture(n, f, title):
    """tells Google Images what a picture shows and whose it is"""
    url, mine = f"{SITE}/img/{f}", not n["credit"] or f.startswith(("share/", "motion/"))
    return {"@type": "ImageObject", "url": url, "contentUrl": url, "caption": title, "creditText": NAME if mine else n["credit"],
            **({"creator": {"@type": "Person", "@id": PERSON["@id"], "name": NAME}} if mine else {})}


def near(items, n):
    """three projects from the same group, starting after this one so that every project gets linked"""
    i = items.index(n)
    ring = items[i + 1:] + items[:i]
    return sorted(ring, key=lambda m: m["group"] != n["group"])[:3]


def byline(n, up):
    when = lambda iso: f'<time datetime="{iso}">{day(iso)}</time>'
    later = f' <span>Updated {when(n["changed"])}</span>' if n["changed"] != n["created"] else ""
    return f'<p class="by">By <a rel="author" href="{up}about/">{LOCAL}</a> <span>Published {when(n["created"])}</span>{later}</p>'


def story(slug):
    if slug not in STORY:
        return ""
    more = f'<a class="go" href="{ARTICLE[slug]}">{U["article"]}</a>' if slug in ARTICLE else ""
    return '<section class="story">\n' + "".join(f"<h2>{esc(h)}</h2><div><p>{esc(p)}</p>{more if i == len(STORY[slug]) else ''}</div>\n" for i, (h, p) in enumerate(STORY[slug], 1)) + "</section>\n"


def project(data, i):
    items = data["notebooks"]
    n, prev, nxt = items[i], items[i - 1], items[(i + 1) % len(items)]
    slug, up = n["slug"], "../" * path(n["slug"]).count("/")
    (t, say, res, text), topic = n["text"], n["topic"]
    link = lambda m: f'<a href="{up}{path(m["slug"])}">{esc(m["text"][0])}</a>'
    figs = "".join(figure(n, up, f, k) for k, f in enumerate(filter(None, [n.get("cover"), *n.get("more", [])]), 1))
    body = f'''<div class="bar"><div class="in">
<nav><a href="{up}">{NAME}</a> <a href="{up}#work">{U["work"]}</a></nav>
<div class="lead"><h1>{esc(t)}</h1><div><p>{esc(say)}</p>{byline(n, up)}</div></div>
</div></div>
<main class="in">
<div class="shot">{shot(n, up)}</div>
<div class="body"><div>{f"<strong>{esc(res)}</strong>" if res else ""}<p class="meta">{esc(facts(n))}</p></div>
<div>{f"<h2>{esc(topic)}</h2>" if topic else ""}<p>{esc(text)}</p>{f'<p class="meta">{esc(n["credit"])}</p>' if n["credit"] else ""}<a class="go" href="https://www.kaggle.com/code/oguzuzan/{slug}">{U["open"]}</a></div></div>
{f'<div class="figs">{figs}</div>' if figs else ""}
{story(slug)}<section class="near"><h2>{U["near"]}</h2><div class="row">
{"".join(card(m, up) for m in near(items, n))}</div></section>
<div class="next">{link(prev)}{link(nxt)}</div>
</main>
{footer()}'''
    desc = text if len(text) <= 158 else text[:157].rsplit(" ", 1)[0].rstrip(".,") + "…"
    title = " ".join([t if t[-1] in "?!" else t + ":", topic]) if topic else t
    ld = [{"@context": "https://schema.org", "@type": "Article", "headline": title, "description": say or desc, "inLanguage": "en", "datePublished": n["created"], "dateModified": n["changed"],
           "mainEntityOfPage": f"{SITE}/{path(slug)}", "image": [picture(n, f, title) for f in pictures(n)], "author": PERSON, "publisher": PERSON, **({"about": topic, "keywords": topic} if topic else {}),
           "isBasedOn": f"https://www.kaggle.com/code/oguzuzan/{slug}"},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": NAME, "item": f"{SITE}/"}, {"@type": "ListItem", "position": 2, "name": t}]}]
    page(slug, title, desc, body, ld, n["share"], dates=(n["created"], n["changed"]))


def about():
    say, parts = ABOUT
    link = lambda m: f'<a href="{m[2] if m[2].startswith("http") else "../" + path(m[2])}">{m[1]}</a>'
    rich = lambda s: re.sub(r"\[(.+?)\]\((.+?)\)", link, esc(s))
    body = f'''<div class="bar"><div class="in">
<nav><a href="../">{NAME}</a> <a href="../#work">{U["work"]}</a></nav>
<div class="lead who"><div><h1>About {LOCAL}</h1><p>{esc(say)}</p></div>
<img src="../img/{PHOTO}.jpg" srcset="../img/{PHOTO}-small.jpg 560w, ../img/{PHOTO}.jpg 1200w" sizes="(max-width:760px) 200px, 360px" width="1200" height="1200" alt="{NAME}, {U["job"]}"></div>
</div></div>
<main class="in">
<section class="story">
{"".join(f"<h2>{esc(h)}</h2><div><p>{rich(p)}</p></div>{chr(10)}" for h, p in parts)}</section>
</main>
{footer()}'''
    desc = f"{LOCAL} is a data scientist in Warsaw working with Python, SQL, Spark, time series, NLP, recommender systems and deep learning."
    ld = [{"@context": "https://schema.org", "@type": "AboutPage", "name": f"About {LOCAL}", "url": f"{SITE}/about/", "inLanguage": "en", "dateModified": CHANGED, "primaryImageOfPage": {"@type": "ImageObject", "url": f"{SITE}/img/{share('climb')}", "width": 1200, "height": 630}, "mainEntity": PERSON}]
    page("about", f"About {LOCAL}", desc, body, ld, share("climb"))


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
<body><div class="bar lost"><div class="in"><h1>Page not found</h1><p>This address doesn’t lead anywhere.</p>
<div class="links"><a href="/">See the projects</a></div></div></div></body></html>
'''


def moved(slug):
    """the site had Turkish pages under /tr/ until 27 Dec 2026: send visitors and Google to the English page"""
    to, f = f"{SITE}/{path(slug)}", OUT / "tr" / path(slug) / "index.html"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>{NAME}</title><meta http-equiv="refresh" content="0;url={to}"><link rel="canonical" href="{to}"></head>
<body><a href="{to}">This page has moved</a></body></html>
''', encoding="utf-8", newline="\n")


def summary(data):
    """plain text overview for AI assistants (https://llmstxt.org)"""
    lines = "".join(f"- [{n['text'][0]}]({SITE}/{path(n['slug'])}): {' '.join(filter(None, [n['topic'] and n['topic'] + '.', n['text'][1], n['text'][2] and 'Result: ' + n['text'][2] + '.']))} Published {day(n['created'])}.\n" for n in data["notebooks"])
    size = f" of {data['of']:,}" if data.get("of") else ""
    return f"""# {NAME}

> {NAME} ({LOCAL}) is a data scientist based in Warsaw, Poland. This is the portfolio of {len(data['notebooks'])} machine learning projects published on Kaggle. All of them were written by {LOCAL}.

Kaggle notebook rank: {data['rank']}{size} (on {day(data['updated'])}).

## Projects

{lines}
## Profiles

- [About {LOCAL}]({SITE}/about/): {ABOUT[1][0][1]}
- [Kaggle]({KAGGLE})
- [LinkedIn]({LINKEDIN})
- [Medium]({MEDIUM})
- [Contact form]({SITE}/#contact)
"""


def main():
    data = load()
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "img", OUT / "img")
    shutil.copy(ROOT / "app.js", OUT)
    (OUT / "style.css").write_text((ROOT / "style.css").read_text("utf-8") + CSS, encoding="utf-8")
    icons()
    home(data)
    rows = f"<url><loc>{SITE}/</loc><lastmod>{max(data['updated'], CHANGED)}</lastmod><image:image><image:loc>{SITE}/img/{PHOTO}.jpg</image:loc></image:image></url>\n"
    about()
    rows += f"<url><loc>{SITE}/about/</loc><lastmod>{CHANGED}</lastmod><image:image><image:loc>{SITE}/img/{PHOTO}.jpg</image:loc></image:image></url>\n"
    moved("")
    for i, n in enumerate(data["notebooks"]):
        project(data, i)
        rows += f"<url><loc>{SITE}/{path(n['slug'])}</loc><lastmod>{max(n['updated'], CHANGED)}</lastmod>{''.join(f'<image:image><image:loc>{SITE}/img/{f}</image:loc></image:image>' for f in pictures(n))}</url>\n"
        moved(n["slug"])
    (OUT / "llms.txt").write_text(summary(data), encoding="utf-8", newline="\n")
    (OUT / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY)
    (OUT / "404.html").write_text(LOST, encoding="utf-8", newline="\n")
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n' + rows + "</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\nSitemap: {SITE}/moved.xml\n")
    # old Turkish addresses, listed so that Google visits them and sees the redirect. Can go once they are out of the index
    old = "".join(f"<url><loc>{SITE}/tr/{path(slug)}</loc><lastmod>{CHANGED}</lastmod></url>\n" for slug in ["", *(n["slug"] for n in data["notebooks"])])
    (OUT / "moved.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + old + "</urlset>\n", encoding="utf-8")
    print(f"built {len(data['notebooks']) + 2} pages for {SITE}")


if __name__ == "__main__":
    main()
