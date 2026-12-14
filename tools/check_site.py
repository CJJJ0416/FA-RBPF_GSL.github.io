"""Verify bilingual routes, shared Go2 placement, and public routes after building."""

import json
import sys
from pathlib import Path
from urllib.parse import urlsplit, urljoin, unquote

from bs4 import BeautifulSoup

from build_site import ROOT, read_records


def check(root):
    root = root.resolve()
    meeting = root / "output/group-meeting"
    pages = {
        p: BeautifulSoup(p.read_text(encoding="utf-8"), "html5lib")
        for p in [*root.glob("index*.html"), *meeting.glob("*/*.html")]
    }
    records = read_records()
    active = json.loads((ROOT / "content/models/go2.json").read_text())["active"]
    errors = []
    if (root / "admin").exists():
        errors.append("the public build must not include the editor")
    for path, page in pages.items():

        def problem(text):
            errors.append(f"{path.relative_to(root)}: {text}")

        if len(page.select(".global-nav a")) != 6 or page.select_one(".footer-inner a[href$='admin/']"):
            problem("check navigation and footer")
        if len(page.select('script[type="importmap"]')) > 1:
            problem("multiple import maps")
        sources = [
            node[attr]
            for attr in ("href", "src", "poster", "data-assembly", "data-model", "data-loop")
            for node in page.select(f"[{attr}]")
            if node.name != "use"
        ]
        for node in page.select("img[srcset], source[srcset]"):
            sources.extend(item.strip().split()[0] for item in node["srcset"].split(",") if item.strip())
        for source in sources:
            url = urlsplit(urljoin(path.as_uri(), source))
            if url.scheme != "file":
                continue
            dest = Path(unquote(url.path))
            if not dest.is_relative_to(root) or not dest.exists():
                problem(f"missing asset or page {source}")
            elif dest in pages and url.fragment and not pages[dest].find(id=unquote(url.fragment)):
                problem(f"missing anchor {source}")
    for suffix in (".html", ".en.html"):
        for path in (root / f"index{suffix}", meeting / f"individual/sensing{suffix}"):
            viewer = pages[path].select_one("[data-go2-viewer]")
            if not viewer or viewer.get("data-assembly", "original").split("/")[-1] != active:
                errors.append(f"incorrect Go2 assembly in {path}")
            elif bool(viewer.select_one("[data-view=guard]")) != (active == "original"):
                errors.append(f"unexpected Go2 guard control in {path}")
        for data in records["news"]:
            for topic in data.get("topics", []):
                section = pages[meeting / f"individual/{topic}{suffix}"].select_one("#progress")
                title = data["en" if suffix == ".en.html" else "zh"]["title"]
                if not section or title not in section.get_text():
                    errors.append(f"{topic} missing {title}")
    if errors:
        raise SystemExit("\n".join(errors))
    print(
        f"Checked {len(pages)} pages, {sum(map(len, records.values()))} records and both Go2 placements."
    )


if __name__ == "__main__":
    check(Path(sys.argv[1] if len(sys.argv) > 1 else "_site"))
