"""Write the free GitHub Pages copy into docs/. Run it after changing a guide."""
import re
import shutil

import render
import server

OUT = server.ROOT / "docs"


def relative(page):
    page = re.sub(r'href="/guide/([a-z0-9-]+)"', r'href="\1.html"', page)
    page = page.replace('href="/"', 'href="index.html"').replace("/static/home.js", "demo.js")
    return page.replace("/static/", "")


def main():
    library = server.load(server.LIBRARY)
    OUT.mkdir(exist_ok=True)
    (OUT / "index.html").write_text(relative(render.home_page(library.values(), [], demo=True)), encoding="utf-8")
    for slug, guide in library.items():
        (OUT / f"{slug}.html").write_text(relative(render.guide_page(guide)), encoding="utf-8")
    for name in ("style.css", "guide.js", "demo.js", "scene.js"):
        shutil.copyfile(server.ROOT / "static" / name, OUT / name)
    print(f"Wrote {len(library) + 1} pages to {OUT}")


if __name__ == "__main__":
    main()
