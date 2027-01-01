"""Draw the 1200 x 630 pictures used in link previews and Google, from the project drawings. Needs Chrome or Edge.
Only missing ones are drawn. Usage: python scripts/share.py [--all]"""
import json, pathlib, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from PIL import Image
from build import load, NAME
from scenes import scene, CSS

OUT = ROOT / "img" / "share"
CHROME = next(filter(None, [shutil.which(c) for c in ("google-chrome", "chromium", "chrome", r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")]), None)
HEAD = '''<!DOCTYPE html><meta charset="utf-8"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400..900&display=block"><style>%s
*{animation:none!important;box-sizing:border-box}body{margin:0;width:1200px;height:630px;overflow:hidden;position:relative;font-family:"Schibsted Grotesk","Segoe UI",sans-serif}
.veil{display:none}svg{position:absolute;inset:0;width:100%%;height:100%%}b{position:absolute;left:40px;bottom:36px;padding:12px 26px;border-radius:99px;background:#1c3cff;color:#fff;font-size:30px;letter-spacing:-.02em}
h1{position:absolute;left:70px;top:56px;margin:0;color:#fff;font-size:136px;font-weight:800;line-height:.95;letter-spacing:-.045em}</style>''' % CSS


def shoot(job):
    name, page = job
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        d = pathlib.Path(d)
        (d / "p.html").write_text(HEAD + page, encoding="utf-8")
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1200,900", "--virtual-time-budget=4000", f"--user-data-dir={d / 'u'}",
                        *(["--no-sandbox"] if sys.platform == "linux" else []), f"--screenshot={d / 'p.png'}", (d / "p.html").as_uri()], check=True, capture_output=True, timeout=60)
        Image.open(d / "p.png").convert("RGB").crop((0, 0, 1200, 630)).save(OUT / f"{name}.jpg", quality=88, optimize=True)


def main():
    OUT.mkdir(exist_ok=True)
    data, jobs = load(), []
    h = [r for _, r in data["history"]]
    lo, hi = min(h), max(h)
    pts = " ".join(f"{i / (len(h) - 1) * 1110:.0f},{560 - (hi - r) / (hi - lo or 1) * 260:.0f}" for i, r in enumerate(h))
    end = 560 - (hi - h[-1]) / (hi - lo or 1) * 260
    jobs.append(("home", f'<body style="background:#1c3cff"><svg viewBox="0 0 1200 630"><path d="M{pts.replace(" ", "L")}H1200V630H0Z" fill="#0b0e1a"/><polyline points="{pts}" fill="none" stroke="#ffd60a" stroke-width="8" stroke-linejoin="round"/>'
                 f'<circle cx="1110" cy="{end:.0f}" r="30" fill="#ffd60a" opacity=".3"/><circle cx="1110" cy="{end:.0f}" r="14" fill="#ffd60a"/></svg><h1>Oguz Enver<br>Uzan</h1>'))
    # home and About in search results: no words, and everything that matters inside the middle square that Google cuts out
    line = "M0 520L120 500L230 515L330 455L440 480L560 350L650 385L800 190"
    jobs.append(("climb", f'<body style="background:#1c3cff"><svg viewBox="0 0 1200 630"><path d="{line}L1200 190V630H0Z" fill="#0b0e1a"/><path d="{line}" fill="none" stroke="#ffd60a" stroke-width="26" stroke-linejoin="round"/>'
                 '<circle cx="800" cy="190" r="72" fill="#ffd60a" opacity=".3"/><circle cx="800" cy="190" r="38" fill="#ffd60a"/></svg>'))
    for n in data["notebooks"]:
        bg, svg = scene(n["slug"], n["group"])
        jobs.append((n["slug"], f'<body style="background:{bg}">{svg}<b>{NAME}</b>'))
    jobs = [j for j in jobs if "--all" in sys.argv or not (OUT / f"{j[0]}.jpg").exists()]
    if jobs and not CHROME:
        sys.exit("Chrome or Edge not found")
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(shoot, jobs))
    print(f"drew {len(jobs)} pictures")


if __name__ == "__main__":
    main()
