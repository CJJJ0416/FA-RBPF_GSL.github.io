"""Verify bilingual routes, shared Go2 placement, and public routes after building."""

import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit, urljoin, unquote

from bs4 import BeautifulSoup

from build_site import CATEGORIES, ROOT, read_records


def check_archive(page, feed, lang, errors):
    options = {
        opt["value"]: opt.get_text(strip=True)
        for opt in page.select('select[name="category"] option[value]')
        if opt["value"]
    }
    rows = page.select("[data-archive] .news-row")
    if set(options) != {row.get("data-category") for row in rows}:
        errors.append(f"{lang}: archive has empty or missing categories")
    for row in rows:
        category = row.get("data-category")
        label = row.select_one(".record-meta span")
        if not label or label.get_text(strip=True) != options.get(category):
            errors.append(f"{lang}: archive label does not match filter for {category}")
        if row.get("data-kind") in {"simulation", "hardware", "integration", "model", "milestone"}:
            if category != "progress":
                errors.append(f"{lang}: {row['data-kind']} must appear under project progress")
    for item in feed:
        category = item["category"]
        if category not in options or options[category] != item["category_label"]:
            errors.append(f"{lang}: feed category does not match archive for {item['href']}")
    for key, label in options.items():
        if key not in CATEGORIES or label != CATEGORIES[key][lang == "en"]:
            errors.append(f"{lang}: incorrect filter label for {key}")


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
        if page.select_one('a[href*="Project_Brief.pdf"]'):
            problem("the retired Project Brief must not be linked")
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
    feed = json.loads((root / "updates.json").read_text(encoding="utf-8"))["locales"]
    for suffix in (".html", ".en.html"):
        lang = "en" if suffix == ".en.html" else "zh"
        check_archive(pages[meeting / f"news/index{suffix}"], feed[lang], lang, errors)
        overview = pages[meeting / f"major/index{suffix}"]
        title = "Campus Laboratory Patrols" if lang == "en" else "校园实验室巡检"
        if overview.h1.get_text(strip=True) != title or overview.select_one(
            '.review-tag, meta[name="robots"][content*="noindex"]'
        ):
            errors.append(f"{lang}: check the public overview title and draft flags")
        centers = [a["href"] for a in overview.select(".lab-card[href]")]
        if not centers or len(set(centers)) != len(centers):
            errors.append(f"{lang}: missing or duplicate laboratory center links")
        if lang == "zh":
            directory = centers
        elif centers != directory:
            errors.append("Laboratory center links differ between languages")
        if re.search(r"火情|火警|烟雾|\b(?:fire|smoke|G1|F1)\b", overview.get_text(" "), re.I):
            errors.append(f"{lang}: the campus example must start with the robot's gas sensor")
        for event, views in (
            ("gas", {"route", "full"}), ("alert", {"full", "normal", "invalid"}),
            ("far", {"full", "plan", "result"}),
        ):
            found = {v["data-view"] for v in overview.select(f"#{event} [data-view]")}
            if found != views:
                errors.append(f"{lang}: check {event} replay views")
        if not any("FAR" in e.get_text() for e in overview.select("#gas p")) or not overview.select_one("#far .far-source cite"):
            errors.append(f"{lang}: check the FAR explanation and paper attribution")
        winner = overview.select_one("#far [data-point][aria-current]")
        candidates = {row["data-point"] for row in overview.select("#far [data-point]")}
        if not winner or winner["data-point"] != "P3" or candidates != {"P1", "P3", "P4"}:
            errors.append(f"{lang}: check the campus stops and scoring example")
        modes = ("full", "plan-p1", "plan-p3", "plan-p4", "result-p1", "result-p3")
        floors = {img.get("src") for img in overview.select("#far [data-floor] img")}
        if floors != {f"figures/far-{mode}-{lang}.svg" for mode in modes} or not overview.select_one('#gas a[href="#far"]'):
            errors.append(f"{lang}: check campus floor plans and the link to FAR")
        notice = overview.select_one("#alert [data-view=full] .duty")
        if not notice or not all(k in notice.get_text() for k in ("P2", "09:10")):
            errors.append(f"{lang}: check the gas alert location and sampling time")
        for path in (root / f"index{suffix}", meeting / f"individual/sensing{suffix}"):
            viewer = pages[path].select_one("[data-go2-viewer]")
            if not viewer or viewer.get("data-assembly", "original").split("/")[-1] != active:
                errors.append(f"incorrect Go2 assembly in {path}")
            elif bool(viewer.select_one("[data-view=guard]")) != (active == "original"):
                errors.append(f"unexpected Go2 guard control in {path}")
        for data in records["news"]:
            for topic in data.get("topics", []):
                section = pages[meeting / f"individual/{topic}{suffix}"].select_one("#progress")
                title = data[lang]["title"]
                if not section or title not in section.get_text():
                    errors.append(f"{topic} missing {title}")
    if errors:
        raise SystemExit("\n".join(errors))
    print(
        f"Checked {len(pages)} pages, {sum(map(len, records.values()))} records and both Go2 placements."
    )


if __name__ == "__main__":
    check(Path(sys.argv[1] if len(sys.argv) > 1 else "_site"))
