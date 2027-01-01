"""Turn the animated project drawings into GIF files, so that Google Images can index them. Needs Chrome or Edge.
Browsers show the sharper SVG version instead (see shot() in build.py).
Only missing ones are drawn. Usage: python scripts/motion.py [--all] [slug ...]"""
import pathlib, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from PIL import Image, ImageChops, ImageStat
from build import load
from scenes import scene, CSS
from share import CHROME

OUT, W, H, COLS, FPS = ROOT / "img" / "motion", 640, 360, 6, 10


def film(n):
    """all frames side by side on one page, each stopped at its own moment; cell 0 is the finished drawing"""
    bg, svg = scene(n["slug"], n["group"])
    loop = min(10, max([float(t) for t in re.findall(r"--t:([\d.]+)s", svg)] or [6]))
    count = round(loop * FPS)
    rows = -(-(count + 1) // COLS)
    page = f"""<!DOCTYPE html><meta charset="utf-8"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400..900&display=block">
<style>{CSS}body{{margin:0;font-family:"Schibsted Grotesk",sans-serif;display:grid;grid-template-columns:repeat({COLS},{W}px)}}div{{width:{W}px;height:{H}px;overflow:hidden;background:{bg}}}.still .a{{animation:none}}.still .veil,.still .burst{{display:none}}</style>
<div class="still">{svg}</div>{f"<div>{svg}</div>" * count}
<script>document.querySelectorAll("div:not(.still)").forEach((d,i)=>d.getAnimations({{subtree:true}}).forEach(a=>{{a.pause();a.currentTime={loop * 1000}*12+i*{1000 / FPS}}}))</script>"""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        d = pathlib.Path(d)
        (d / "p.html").write_text(page, encoding="utf-8")
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--window-size={W * COLS},{H * rows + 200}", "--virtual-time-budget=4000", f"--user-data-dir={d / 'u'}",
                        *(["--no-sandbox"] if sys.platform == "linux" else []), f"--screenshot={d / 'p.png'}", (d / "p.html").as_uri()], check=True, capture_output=True, timeout=90)
        sheet = Image.open(d / "p.png").convert("RGB")
    cells = [sheet.crop((i % COLS * W, i // COLS * H, i % COLS * W + W, i // COLS * H + H)) for i in range(count + 1)]
    still, frames = cells[0], cells[1:]
    gap = [sum(ImageStat.Stat(ImageChops.difference(f, still)).sum) for f in frames]
    start = gap.index(min(gap))  # the first frame is what search results show
    frames = frames[start:] + frames[:start]
    colours = Image.new("RGB", (W * 3, H))
    for i in range(3):
        colours.paste(frames[i * count // 3], (W * i, 0))
    palette = colours.quantize(96, dither=Image.Dither.NONE)
    frames = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    frames[0].save(OUT / f"{n['slug']}.gif", save_all=True, append_images=frames[1:], duration=1000 // FPS, loop=0, optimize=False, disposal=1)


def main():
    OUT.mkdir(exist_ok=True)
    names = [a for a in sys.argv[1:] if not a.startswith("--")]
    todo = [n for n in load()["notebooks"] if "--all" in sys.argv or n["slug"] in names or not names and not (OUT / f"{n['slug']}.gif").exists()]
    if todo and not CHROME:
        sys.exit("Chrome or Edge not found")
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(film, todo))
    print(f"drew {len(todo)} animations")


if __name__ == "__main__":
    main()
