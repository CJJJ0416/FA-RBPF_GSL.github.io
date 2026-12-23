#!/usr/bin/env python3
"""Publish the bilingual website from Git-backed editorial content."""

import argparse
import hashlib
import json
import re
import shutil
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import markdown
import yaml
from bs4 import BeautifulSoup
from pack_go2 import pack_go2
from sections import MENU, Sections, media, put, upload
from team_diagram import team_diagram

ROOT = Path(__file__).resolve().parents[1]
MEETING = Path("output/group-meeting")
ASSET_PREFIX = "/FA-RBPF_GSL.github.io/output/group-meeting/assets/"
LANGUAGES = {"zh": ".html", "en": ".en.html"}
COLLECTIONS = ("news", "individual", "research")
SHELLS = {
    "news": "quadruped-navigation-2026-12-14",
    "individual": "adaptive-sampling",
    "research": "campus-exchange",
}
CATEGORIES = {
    "progress": ("项目进展", "Project progress"),
    "outreach": ("调研与交流", "Visits and exchanges"),
    "coordination": ("组会与考核", "Meetings and assessments"),
}
ANNOUNCEMENT_CATEGORIES = {"individual": "progress", "research": "outreach"}
ALLOWED_TAGS = set(
    "a abbr article aside b blockquote br button caption code dd del details div dl dt em "
    "figcaption figure h2 h3 h4 h5 h6 hr i img li mark ol p picture pre s section small source span "
    "strong sub summary sup table tbody td th thead time tr u ul video".split()
)
ALLOWED_ATTRS = set(
    "alt class controls datetime height hidden href id loading media playsinline poster preload "
    "role scope src srcset tabindex title type width colspan rowspan".split()
)


# The old landing page bundled manuscript figures and text even after it
# stopped linking to them. Do not publish those files as static downloads.
RETIRED_STATIC = frozenset({
    "docs/proposal-outline-en.md",
    "docs/proposal-outline-zh.md",
    "images/research/gas-hardware.jpg",
    "images/research/gas-simulation.png",
    "js/site.js",
})


def skip_retired_assets(directory, names):
    folder = Path(directory).relative_to(ROOT / "static")
    return {name for name in names if (folder / name).as_posix() in RETIRED_STATIC}


def soup(markup):
    return BeautifulSoup(markup, "html5lib")


def fragment(markup):
    return list(soup(markup).body.contents)


def replace_contents(element, contents):
    element.clear()
    if isinstance(contents, str):
        element.append(contents)
    else:
        for child in contents:
            element.append(child)


def safe_url(value, *, allow_mail=False):
    value = value.strip()
    if not value or any(ord(char) < 32 or ord(char) == 127 for char in value) or "\\" in value:
        raise ValueError("A link or media URL is empty or malformed")
    parts = urlsplit(value)
    schemes = ("", "http", "https", "mailto") if allow_mail else ("", "http", "https")
    if parts.scheme not in schemes or value.startswith("//"):
        raise ValueError(f"Unsupported link or media URL: {value}")
    return value.replace(ASSET_PREFIX, "../assets/", 1) if value.startswith(ASSET_PREFIX) else value


def checked_fragment(markup):
    document = soup(markup)
    for tag in document.find_all(True):
        if tag.name in {"html", "head", "body"}:
            if tag.attrs:
                raise ValueError(f"Unexpected document attribute in CMS content: <{tag.name}>")
            continue
        if tag.name not in ALLOWED_TAGS:
            raise ValueError(f"Unexpected tag in CMS content: <{tag.name}>")
        for key in tag.attrs:
            if key not in ALLOWED_ATTRS and not key.startswith(("aria-", "data-")):
                raise ValueError(f"Unexpected attribute in CMS content: {key}")
        for key in ("href", "src", "poster"):
            if tag.has_attr(key):
                tag[key] = safe_url(tag[key], allow_mail=key == "href")
        if tag.has_attr("srcset"):
            sources = []
            for item in tag["srcset"].split(","):
                url, *descriptor = item.strip().split(maxsplit=1)
                sources.append(" ".join([safe_url(url), *descriptor]))
            tag["srcset"] = ", ".join(sources)
    return list(document.body.contents)


def gallery_html(block):
    items = []
    for item in block.get("items") or []:
        source = escape(safe_url(item["image"]), quote=True)
        poster = item.get("poster")
        reduced = (
            f'<source media="(prefers-reduced-motion: reduce)" srcset="{escape(safe_url(poster), quote=True)}">'
            if poster
            else ""
        )
        caption = f'<figcaption><strong>{escape(item["title"])}</strong>{escape(item.get("caption") or "")}</figcaption>'
        size = ""
        if item.get("width") and item.get("height"):
            width, height = int(item["width"]), int(item["height"])
            if min(width, height) < 1:
                raise ValueError("Gallery image dimensions must be positive")
            size = f' width="{width}" height="{height}"'
        image = f'<img src="{source}" alt="{escape(item["alt"], quote=True)}"{size} loading="lazy">'
        items.append(
            f'<figure class="media"><a href="{source}"><picture>{reduced}{image}</picture></a>{caption}</figure>'
        )
    if not items:
        return ""
    return f'<div class="gallery navigation-clips">{"".join(items)}</div>'


def render_blocks(blocks):
    parts = []
    for block in blocks:
        block_type = block["type"]
        if block_type == "markdown":
            parts.append(markdown.markdown(block.get("body") or "", extensions=["extra", "sane_lists"]))
        elif block_type == "html":
            parts.append(block.get("html") or "")
        elif block_type == "gallery":
            parts.append(gallery_html(block))
        else:
            raise ValueError(f"Unknown body block: {block_type}")
    return checked_fragment("\n".join(parts))


def read_records():
    records = {}
    for collection in COLLECTIONS:
        records[collection] = entries = []
        for path in sorted((ROOT / "content" / collection).glob("*.json")):
            entry = json.loads(path.read_text(encoding="utf-8"))
            slug = path.stem
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
                raise ValueError(f"Invalid URL slug in {path}")
            if slug == "index" and collection != "research":
                raise ValueError(f"Reserved URL slug in {path}")
            if entry.get("slug") != slug:
                raise ValueError(f"The URL slug must match the file name: {path}")
            if entry.get("date"):
                if date.fromisoformat(entry["date"]).isoformat() != entry["date"]:
                    raise ValueError(f"Publication date must use YYYY-MM-DD: {path}")
            if collection == "news" and not entry.get("category"):
                raise ValueError(f"News category is required: {path}")
            if entry.get("category") and entry["category"] not in CATEGORIES:
                raise ValueError(f"Unknown news category: {path}")
            if (collection == "news" or entry.get("announce")) and not entry.get("date"):
                raise ValueError(f"Publication date required for a news listing: {path}")
            links = [entry[lang].get("link") for lang in LANGUAGES]
            if any(links) and (collection != "news" or not all(links)):
                raise ValueError(f"Link cards require two localized URLs in the news collection: {path}")
            for lang in LANGUAGES:
                localized = entry[lang]
                if not localized.get("title") or not localized.get("summary"):
                    raise ValueError(f"Both title and summary are required for {lang}: {path}")
                if collection == "research" and slug == "index":
                    continue
                if not localized.get("link") and not localized.get("blocks"):
                    raise ValueError(f"Body content is required for {lang}: {path}")
            for file in entry.get("files", []):
                upload(file["id"])
                if not (ROOT / "static/uploads" / file["id"]).is_file():
                    raise ValueError("附件不存在 " + file["id"])
            entries.append(entry)
    if not any(e["slug"] == "index" for e in records["research"]):
        raise ValueError("The research overview is required")
    known = {e["slug"] for e in records["individual"]}
    for group in records.values():
        for entry in group:
            if not set(entry.get("topics", [])) <= known:
                raise ValueError("未知研究方向 " + entry["slug"])
    return records


def news_item(entry, lang, collection, *, rel_prefix=""):
    section = entry[lang]
    category = entry.get("category") or ANNOUNCEMENT_CATEGORIES[collection]
    default_link = f"{rel_prefix}{entry['slug']}{LANGUAGES[lang]}"
    return {
        "topics": entry.get("topics", []),
        "kind": entry.get("kind", ""),
        "kind_label": section.get("label", "") if collection != "individual" else "",
        "featured": entry.get("featured", False),
        "recent": entry.get("recent", True),
        "cover": safe_url(entry["cover"]) if entry.get("cover") else "",
        "date": entry.get("date") or "",
        "category": category,
        "category_label": CATEGORIES[category][lang == "en"],
        "href": safe_url(section.get("link") or default_link),
        "title": section["title"],
        "summary": section["summary"],
    }


def news_card(item, *, archive=False):
    heading = "h2" if archive else "h3"
    day = escape(item["date"])
    category = escape(item["category"], quote=True)
    kind = escape(item["kind"], quote=True)
    labels = f'<span>{escape(item["category_label"])}</span>'
    if archive and item["kind_label"] and item["kind_label"] != item["category_label"]:
        labels = f'<div class="record-labels">{labels} <small>{escape(item["kind_label"])}</small></div>'
    href = escape(item["href"], quote=True)
    stamp = f'<time datetime="{day}">{day}</time>' if day else ""
    topics = escape(" ".join(item["topics"]))
    return (
        f'<article class="news-row" data-topics="{topics}" data-category="{category}" data-kind="{kind}">'
        f'<div class="record-meta">{stamp}{labels}</div><div><{heading}><a href="{href}">'
        f'{escape(item["title"])}</a></{heading}><p>{escape(item["summary"])}</p></div></article>'
    )


def ordered_news(pairs):
    return sorted(pairs, key=lambda pair: pair[0].get("order", 100))


def newest_news(pairs):
    return sorted(
        ordered_news(pairs),
        key=lambda pair: (bool(pair[0].get("pinned")), pair[0].get("date") or ""),
        reverse=True,
    )


def update_toc(template, lang):
    toc = template.select_one(".toc")
    if not toc:
        return
    headings = template.select(".article > section[id] > h2")
    toc["hidden"] = "" if not headings else None
    if headings:
        del toc["hidden"]
    title = "本页内容" if lang == "zh" else "On this page"
    entries = [f"<p>{title}</p>"]
    for heading in headings:
        anchor = escape(heading.parent["id"], quote=True)
        entries.append(f'<a href="#{anchor}">{escape(heading.get_text(" ", strip=True))}</a>')
    replace_contents(toc, fragment("".join(entries)))


def use_previews(page, base="../assets/"):
    """Use the checked-in web variants in both languages, keeping links to the originals."""
    previews = ROOT / MEETING / "assets/preview"
    for image in page.select("img[src]"):
        original = image["src"]
        if not original.startswith(base):
            continue
        name = original[len(base) :]
        if not re.fullmatch(r"[\w.-]+\.(png|jpg|gif)", name):
            continue
        stem = Path(name).stem
        if name.endswith(".gif"):
            poster = image.parent.find("source", srcset=True)
            loop = f"{stem}-loop.webp"
            if poster and (previews / loop).is_file():
                image["src"] = poster["srcset"]
                image["data-loop"] = f"{base}preview/{loop}"
            continue
        if not (previews / f"{stem}-1x.webp").is_file():
            continue
        if not image.find_parent("a"):
            image.wrap(page.new_tag("a", href=original))
        image["src"] = f"{base}preview/{stem}-1x.webp"
        image["srcset"] = f"{base}preview/{stem}-2x.webp 2x"
        image["decoding"] = "async"
        if image.find_parent(class_="brief-scenes") or stem == "campus-exchange":
            image["loading"] = "eager"
        elif stem == "handover-concept":
            image["fetchpriority"] = "low"

    for video in page.select('video[poster="../assets/navigation-demo.jpg"]'):
        video["poster"] = f"{base}preview/navigation-demo-2x.webp"
        video["preload"] = "none"


def render_article(collection, entry, lang, output, research_cards, sections):
    suffix = LANGUAGES[lang]
    slug = entry["slug"]
    info = entry[lang]
    target = MEETING / collection / f"{slug}{suffix}"
    source = ROOT / target
    existing = source.is_file()
    if not existing:
        source = ROOT / MEETING / collection / f"{SHELLS[collection]}{suffix}"
    page = soup(source.read_text(encoding="utf-8"))
    replace_contents(page.title, f"{info['title']} · RBM")
    page.select_one('meta[name="description"]')["content"] = info["summary"]
    replace_contents(page.select_one("h1"), info["title"])
    replace_contents(page.select_one(".page-heading .lead"), info.get("intro") or info["summary"])
    switch = page.select_one("[data-language-switch]")
    switch["href"] = f"{slug}{LANGUAGES['en' if lang == 'zh' else 'zh']}"
    if not existing or collection == "news":
        label = page.select_one(".page-heading .eyeline")
        label.clear()
        if info.get("label"):
            label.append(info["label"] + " · ")
        if entry.get("date"):
            stamp = page.new_tag("time", datetime=entry["date"])
            stamp.string = entry["date"]
            label.append(stamp)
    if not existing:
        for old in page.select(".page-heading .link-group"):
            old.decompose()
    article = page.select_one(".article")
    related = article.select_one(":scope > .related")
    if related and existing:
        related.extract()
    replace_contents(article, render_blocks(info.get("blocks") or []))
    if collection == "research" and slug == "index":
        activity = article.select_one("#activity .archive-list")
        if activity is None:
            activity = page.new_tag("div", attrs={"class": "archive-list"})
            article.append(activity)
        replace_contents(activity, fragment(research_cards))
    if entry.get("files"):
        article.extend(fragment(media(entry, lang)))
        if any(f["id"].endswith(".glb") for f in entry["files"]):
            if not page.select_one('script[type="importmap"]'):
                mapping = page.new_tag("script", type="importmap")
                mapping.string = (
                    '{"imports":{"three":"../../../static/vendor/three/three.module.min.js"}}'
                )
                page.head.append(mapping)
            page.head.append(page.new_tag("script", type="module", src="../../../static/js/model.js"))
    if collection == "individual":
        page.body["class"] = [*page.body.get("class", []), "research-detail"]
        page.select_one(".eyeline").string = info.get("label") or MENU[collection][sections.en]
        if lang == "zh":
            translation = page.new_tag("p", lang="en", attrs={"class": "research-translation"})
            translation.string = entry["en"]["title"]
            page.h1.insert_after(translation)
        overview = article.select_one(":scope > #task")
        if overview:
            overview.h2.string = sections.t("研究概述", "Research overview")
        else:
            overview = page.new_tag("section", id="task")
            heading = page.new_tag("h2")
            heading.string = sections.t("研究概述", "Research overview")
            overview.append(heading)
            overview.append(page.new_tag("p"))
            overview.p.string = (
                sections.t(
                    "接收任务规划提供的目标与通行约束，根据实时点云判断可通行区域，"
                    "并将到达位姿或受阻位置交给任务规划和采样模块。",
                    "The navigation module receives goals and access constraints from task planning, "
                    "uses live point clouds to find traversable terrain, and reports the arrival pose "
                    "or blocked location to planning and sensing.",
                )
                if slug == "navigation"
                else info["summary"]
            )
            article.insert(0, overview)
        method = article.select_one(":scope > #method, :scope > #interface")
        if method:
            method.h2.string = sections.t("技术路线", "Approach")
            overview.insert_after(method.extract())
        if entry.get("owner"):
            owner = page.new_tag("p", attrs={"class": "meta"})
            owner.string = sections.t("负责人 · ", "Lead · ") + entry["owner"]
            page.select_one(".lead").insert_after(owner)
        connections = fragment(sections.links(slug))[0]
        (method or overview).insert_after(connections)
        progress = page.new_tag("section", id="progress")
        heading = page.new_tag("h2")
        heading.string = sections.t("研究进展", "Research updates")
        progress.append(heading)
        article.append(progress)
        matches = [i for i in sections.items if slug in i["topics"]]
        if matches:
            progress.extend(fragment('<div class="showcase">' + sections.cards(matches) + "</div>"))
        else:
            note = page.new_tag("p")
            note.string = sections.t(
                "暂无已发布的课题动态。", "No updates have been published for this area."
            )
            progress.append(note)
        if related:
            resources = page.new_tag("section", id="resources")
            heading = page.new_tag("h2")
            heading.string = sections.t("相关资料", "Related resources")
            resources.append(heading)
            resources.append(related)
            article.append(resources)
    elif entry.get("topics"):
        links = "".join(
            f'<a href="../individual/{key}{suffix}">{sections.title(key)}</a>' for key in entry["topics"]
        )
        article.extend(fragment(f'<nav class="related">{links}</nav>'))
    if related and existing and collection != "individual":
        article.append(related)
    if entry.get("fallback") and lang == "en":
        page.select_one(".lead").insert_before(fragment('<p class="meta">Available in Chinese</p>')[0])
    use_previews(page)
    sections.frame(page, collection)
    update_toc(page, lang)
    (output / target).write_text(str(page), encoding="utf-8")


def render_collections(records, output):
    pairs = [(entry, "news") for entry in records["news"]]
    pairs.extend(
        (entry, collection)
        for collection in ("individual", "research")
        for entry in records[collection]
        if entry.get("announce") and entry["slug"] != "index"
    )
    archive = f"{MEETING.as_posix()}/news/"
    ordered = newest_news(pairs)
    feed = {"schema_version": 1, "locales": {}}
    for lang, suffix in LANGUAGES.items():
        items = [
            news_item(
                entry, lang, collection, rel_prefix="" if collection == "news" else f"../{collection}/"
            )
            for entry, collection in ordered
        ]
        sections = Sections(records, lang, items)
        archive_url = f"{archive}index{suffix}"
        feed["locales"][lang] = [
            dict(item, href=urljoin(archive_url, item["href"])) for item in items if item["recent"]
        ]
        homepage = output / f"index{suffix}"
        home = soup(homepage.read_text(encoding="utf-8"))
        recent = feed["locales"][lang][:3]
        latest_list = home.select_one("[data-latest-list]")
        if recent:
            replace_contents(latest_list, fragment("".join(map(news_card, recent))))
            latest_list.attrs.pop("hidden", None)
        base = MEETING.as_posix() + "/"
        sections.frame(home, "")
        put(
            home.select_one("[data-system]"),
            team_diagram(sections.areas, base, suffix, english=lang == "en"),
        )
        featured = [item for item in items if item["featured"]][:3]
        featured_cards = sections.cards(featured, base)
        if len(featured) < 3:
            featured_cards += sections.demos(base, anchor="navigation-demo")
        else:
            demo = home.new_tag(
                "a", id="navigation-demo", href=f"{base}individual/navigation{suffix}#demo"
            )
            demo.string = sections.t("导航回放", "Navigation replay")
            home.select_one("[data-featured]").insert_after(demo)
        put(home.select_one("[data-featured]"), featured_cards)
        use_previews(home, f"{base}assets/")
        homepage.write_text(str(home), encoding="utf-8")

        news_list = output / MEETING / "news" / f"index{suffix}"
        page = soup(news_list.read_text(encoding="utf-8"))
        rows = page.select_one("[data-archive] .archive-list")
        replace_contents(rows, fragment("".join(news_card(item, archive=True) for item in items)))
        count = len(items)
        label = f"{count} 条记录" if lang == "zh" else f"{count} {'update' if count == 1 else 'updates'}"
        replace_contents(page.select_one("[data-results]"), label)
        sections.frame(page, "news")
        page.h1.string = MENU["news"][sections.en]
        page.title.string = page.h1.string + " · RBM"
        lead = page.select_one(".lead")
        lead.string = sections.t(
            "选择类别后，可按具体类型筛选。", "Choose a category to narrow the results by type."
        ) + " "
        lead.extend(fragment(f'<a href="../research/index{suffix}">{sections.t("实地调研记录","Field notes")} ↗</a>'))

        def options(mapping, label):
            return f'<option value="">{label}</option>' + "".join(
                f'<option value="{k}">{escape(v)}</option>' for k, v in mapping.items()
            )

        active_categories = {item["category"] for item in items}
        put(
            page.select_one("[name=category]"),
            options(
                {k: v[sections.en] for k, v in CATEGORIES.items() if k in active_categories},
                sections.t("全部类别", "All categories"),
            ),
        )
        choices = options(
            {k: v["title"] for k, v in sections.areas.items()}, sections.t("全部方向", "All areas")
        )
        page.select_one(".archive-tools button").insert_before(
            fragment(
                f'<label class="field">{sections.t("研究方向","Research area")}<select name="topic">{choices}</select></label>'
            )[0]
        )
        news_list.write_text(str(page), encoding="utf-8")

        for name in ("experiments", "resources", "major"):
            path = output / MEETING / name / f"index{suffix}"
            if name == "major":
                other = soup(path.read_text(encoding="utf-8"))
            else:
                path.parent.mkdir(exist_ok=True)
                other = soup(str(page))
                put(other.main, sections.library(name))
                other.select_one('meta[name="description"]')["content"] = other.select_one(
                    ".lead"
                ).get_text()
            use_previews(other)
            sections.frame(other, name)
            if name != "major":
                other.h1.string = MENU[name][sections.en]
                other.title.string = other.h1.string + " · RBM"
            path.write_text(str(other), encoding="utf-8")
        individual_list = output / MEETING / "individual" / f"index{suffix}"
        page = soup(individual_list.read_text(encoding="utf-8"))
        sections.frame(page, "individual")
        page.select_one("h1").string = MENU["individual"][sections.en]
        page.title.string = page.h1.string + " · RBM"
        intro = sections.t(
            "机器狗沿实验楼走廊巡检并上报气体读数。巡检系统根据读数报警，值班人员可在楼层图上查看采样位置和现场图像。",
            "The robot reports gas readings during corridor patrols. The system uses these readings to alert staff, who can review sampling locations and images on the floor plan.",
        )
        page.select_one(".lead").string = intro
        page.select_one('meta[name="description"]')["content"] = intro
        put(page.select_one(".workstream-list"), sections.areas_html())
        page.main.extend(
            fragment(
                '<section class="wrap home-section"><h2>'
                + sections.t("系统架构", "System architecture")
                + "</h2>"
                + sections.system("../")
                + "</section>"
            )
        )
        individual_list.write_text(str(page), encoding="utf-8")

        activities = newest_news(
            [(entry, "research") for entry in records["research"] if entry["slug"] != "index"]
        )
        research_cards = "".join(
            news_card(news_item(entry, lang, "research")) for entry, _ in activities
        )
        field_items = [
            i for i in items if i["kind"] == "field" and not i["href"].startswith("../research/")
        ]
        research_cards += "".join(
            news_card(dict(i, href="../news/" + i["href"])) for i in field_items
        )
        for collection in COLLECTIONS:
            expected = {
                f"{entry['slug']}{suffix}" for entry in records[collection] if not entry[lang].get("link")
            }
            expected.add(f"index{suffix}")
            for page_path in (output / MEETING / collection).glob(f"*{suffix}"):
                if (
                    lang == "en" or not page_path.name.endswith(LANGUAGES["en"])
                ) and page_path.name not in expected:
                    page_path.unlink()
            for entry in records[collection]:
                if not entry[lang].get("link"):
                    render_article(collection, entry, lang, output, research_cards, sections)
    (output / "updates.json").write_text(
        json.dumps(feed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def output_local_admin(output, local_cms):
    if not local_cms:
        return
    config_path = output / "admin/config.yml"
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    config["local_backend"] = True
    config_path.write_text(yaml.safe_dump(config, allow_unicode=True, sort_keys=False), encoding="utf-8")
    page = output / "admin/advanced.html"
    html = page.read_text(encoding="utf-8")
    page.write_text(html.replace('data-cms-mode="pending"', 'data-cms-mode="local"'), encoding="utf-8")


def source_record(path):
    data = (ROOT / path).read_bytes()
    sha = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
    return {"path": path, "sha": sha, "data": json.loads(data)}


def write_local_catalog(records, output):
    entries = [
        source_record(f'content/{collection}/{entry["slug"]}.json')
        for collection, rows in records.items()
        for entry in rows
    ]
    config = source_record("content/models/go2.json")
    (output / "admin/catalog.json").write_text(
        json.dumps({"entries": entries, "go2": config}, ensure_ascii=False),
        encoding="utf-8",
    )


def optimize_home(home, output, active):
    """Avoid waiting for a stylesheet and a chain of JS imports before the hero loads."""
    css = (output / "static/css/team.css").read_text(encoding="utf-8")
    style = home.new_tag("style")
    style.string = css.replace("url(../images/", "url(static/images/")
    home.select_one('link[href="static/css/team.css"]').replace_with(style)
    # Let the small poster paint before the viewer and mesh compete for bandwidth.
    poster = home.select_one("[data-go2-stage] img")
    poster["fetchpriority"] = "high"
    hint = home.new_tag(
        "link", rel="preload", href=poster["src"], attrs={"as": "image", "fetchpriority": "high"}
    )
    style.insert_before(hint)
    # Deliver the three tiny homepage behaviours with the markup, after their DOM.
    for script in home.select('head script[defer][src^="static/js/"]'):
        filename = script["src"].split("?")[0]
        inline = home.new_tag("script")
        inline.string = (output / filename).read_text(encoding="utf-8")
        script.decompose()
        home.body.append(inline)
    for module in ("three.module.min.js", "three.core.min.js", "OrbitControls.js", "PLYLoader.js"):
        home.head.append(home.new_tag("link", rel="modulepreload", href=f"static/vendor/three/{module}"))
    if active == "original":
        # The main model is always above the fold. Leave the guard and the
        # research page viewer on demand.
        home.head.append(
            home.new_tag(
                "link",
                rel="preload",
                href="static/models/go2-mid360.bin?v=front4-v1",
                attrs={"as": "fetch", "crossorigin": "anonymous", "fetchpriority": "low"},
            )
        )
        for image in home.select("[data-featured] img"):
            if image["src"] == poster["src"].split("?")[0]:
                image["src"] = poster["src"]


def apply_assembly(output, config):
    """Keep a single interactive model and poster across the two locales and placement slots."""
    active = config["active"]
    versions = {v["id"]: v for v in config["versions"]}
    if active != "original" and active not in versions:
        raise ValueError("Go2 模型版本不存在")
    for version in versions.values():
        for key, types in (("id", (".ply", ".glb")), ("poster", (".png", ".webp"))):
            name = version[key]
            upload(name)
            if not name.endswith(types) or not (output / "static/uploads" / name).is_file():
                raise ValueError("Go2 模型或封面不存在")
    if active == "original":
        models = output / "static/models"
        pack_go2(models / "go2-mid360.ply")
        guard_top = pack_go2(models / "go2-mid360-guard.ply")
    for lang, suffix in LANGUAGES.items():
        en = lang == "en"
        topic_path = output / MEETING / "individual" / f"sensing{suffix}"
        topic = soup(topic_path.read_text(encoding="utf-8"))
        viewer = topic.select_one("[data-go2-viewer]")
        if not viewer:
            raise ValueError("请保留机器人平台的 Go2 交互组件")
        label = "Go2 + MID-360"
        if active == "original":
            viewer["data-guard-top"] = str(guard_top)
        if active != "original":
            version = versions[active]
            label = version["name"]
            viewer["data-assembly"] = upload(active)
            viewer.img["src"] = upload(version["poster"])
            viewer.img["alt"] = label
            viewer.select_one("[data-go2-stage]")["data-label"] = label
            for button in viewer.select('[data-view="mount"],[data-view="guard"]'):
                button.decompose()
            viewer.figcaption.string = label
            section = topic.select_one("#go2-mid360")
            section.h2.string = "Go2 assembly" if en else "Go2 整机装配"
            history = topic.new_tag("details")
            title = topic.new_tag("summary")
            title.string = (
                "Original MID-360 installation notes" if en else "原版 MID-360 安装说明与验证记录"
            )
            history.append(title)
            for tag in list(section.find_all(recursive=False)):
                if tag.name not in ("h2", "figure"):
                    history.append(tag.extract())
            section.append(history)
            update_toc(topic, lang)
        topic.select_one('script[src*="go2-viewer"]')[
            "src"
        ] = "../../../static/js/go2-viewer.js?v=assembly-3"
        topic_path.write_text(str(topic), encoding="utf-8")
        path = output / f"index{suffix}"
        home = soup(path.read_text(encoding="utf-8"))
        home.head.extend(
            list(
                soup(
                    '<script type="importmap">{"imports":{"three":"./static/vendor/three/three.module.min.js"}}</script><script type="module" src="static/js/go2-viewer.js?v=assembly-3"></script>'
                ).head.contents
            )
        )
        hero = home.select_one(".hero-media")
        original = hero.img["src"]
        hero.clear()
        hero.name = "div"
        hero["class"].append("home-assembly")
        viewer.img["loading"] = "eager"
        for node, attr in [(viewer.img, "src"), (viewer, "data-assembly")]:
            if node.has_attr(attr):
                node[attr] = urljoin(str(MEETING) + "/individual/", node[attr])
        viewer.select_one("[data-go2-help]").string = (
            "Drag to rotate. Pinch to zoom." if en else "拖动旋转，双指缩放。"
        )
        viewer.figcaption.clear()
        for url, text in (
            (f"{MEETING}/individual/sensing{suffix}#go2-mid360", label),
            (original, "Hardware photo" if en else "查看实物图"),
        ):
            a = home.new_tag("a", href=url)
            a.string = text
            viewer.figcaption.append(a)
        hero.append(viewer)
        optimize_home(home, output, active)
        path.write_text(str(home), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "_site", help="Empty output directory")
    editor = parser.add_mutually_exclusive_group()
    editor.add_argument("--local-studio", action="store_true", help="Include the loopback preview editor")
    editor.add_argument("--local-cms", action="store_true", help="Enable Decap's local development proxy")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists() and any(output.iterdir()):
        parser.error("Choose an empty output directory for this build")
    records = read_records()
    output.mkdir(parents=True, exist_ok=True)
    for name in ("index.html", "index.en.html", ".nojekyll"):
        shutil.copy2(ROOT / name, output / name)
    shutil.copytree(ROOT / "static", output / "static", ignore=skip_retired_assets)
    shutil.copytree(ROOT / MEETING, output / MEETING)
    config = source_record("content/models/go2.json")["data"]
    if args.local_studio or args.local_cms:
        shutil.copytree(ROOT / "admin", output / "admin")
        output_local_admin(output, args.local_cms)
        write_local_catalog(records, output)
    if config["active"] != "original":
        current = next(v for v in config["versions"] if v["id"] == config["active"])
        for entry in records["news"]:
            if entry["slug"] == "go2-mid360":
                entry["cover"] = upload(current["poster"])
    render_collections(records, output)
    apply_assembly(output, config)
    print(f"Built {sum(len(group) for group in records.values())} bilingual CMS records in {output}")


if __name__ == "__main__":
    main()
