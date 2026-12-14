#!/usr/bin/env python3
"""Publish the bilingual website from Git-backed editorial content."""
import argparse
import json
import os
import re
import shutil
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import markdown
import yaml
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
MEETING = Path("output/group-meeting")
ASSET_PREFIX = "/FA-RBPF_GSL.github.io/output/group-meeting/assets/"
LANGUAGES = {"zh": ".html", "en": ".en.html"}
COLLECTIONS = ("news", "individual", "research")
SHELLS = {"news": "quadruped-navigation-2026-12-14", "individual": "adaptive-sampling", "research": "campus-exchange"}
CATEGORIES = {
    "major": ("主线任务", "Major project"),
    "individual": ("个人进展", "Individual progress"),
    "research": ("调研任务", "Field research"),
    "coordination": ("组会与 PQA", "Meetings and PQA"),
}
ALLOWED_TAGS = set(
    "a abbr article aside b blockquote br button caption code dd del details div dl dt em "
    "figcaption figure h2 h3 h4 h5 h6 hr i img li mark ol p picture pre s section small source span "
    "strong sub summary sup table tbody td th thead time tr u ul video".split()
)
ALLOWED_ATTRS = set(
    "alt class controls datetime height hidden href id loading media playsinline poster preload "
    "role scope src srcset tabindex title type width colspan rowspan".split()
)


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
        reduced = f'<source media="(prefers-reduced-motion: reduce)" srcset="{escape(safe_url(poster), quote=True)}">' if poster else ""
        caption = f'<figcaption><strong>{escape(item["title"])}</strong>{escape(item.get("caption") or "")}</figcaption>'
        size = ""
        if item.get("width") and item.get("height"):
            width, height = int(item["width"]), int(item["height"])
            if min(width, height) < 1:
                raise ValueError("Gallery image dimensions must be positive")
            size = f' width="{width}" height="{height}"'
        image = f'<img src="{source}" alt="{escape(item["alt"], quote=True)}"{size} loading="lazy">'
        items.append(f'<figure class="media"><a href="{source}"><picture>{reduced}{image}</picture></a>{caption}</figure>')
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
            if entry.get("category", collection) not in CATEGORIES and collection == "news":
                raise ValueError(f"Unknown news category: {path}")
            if collection == "news" and not entry.get("category"):
                raise ValueError(f"News category is required: {path}")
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
            entries.append(entry)
    if not any(e["slug"] == "index" for e in records["research"]):
        raise ValueError("The research overview is required")
    return records


def news_item(entry, lang, collection, *, rel_prefix=""):
    section = entry[lang]
    category = entry.get("category") or collection
    default_link = f"{rel_prefix}{entry['slug']}{LANGUAGES[lang]}"
    return {
        "date": entry.get("date") or "",
        "category": category,
        "category_label": section.get("label") or CATEGORIES[category][lang == "en"],
        "href": safe_url(section.get("link") or default_link),
        "title": section["title"],
        "summary": section["summary"],
    }


def news_card(item, *, heading="h2"):
    day = escape(item["date"])
    category = escape(item["category"], quote=True)
    href = escape(item["href"], quote=True)
    stamp = f'<time datetime="{day}">{day}</time>' if day else ""
    return (
        f'<article class="news-row" data-category="{category}"><div class="record-meta">'
        f'{stamp}<span>{escape(item["category_label"])}</span></div><div><{heading}><a href="{href}">'
        f'{escape(item["title"])}</a></{heading}><p>{escape(item["summary"])}</p></div></article>'
    )


def workstream_card(entry, lang):
    info = entry[lang]
    href = f"{entry['slug']}{LANGUAGES[lang]}"
    url = f"{href}#{escape(info['feature_anchor'], quote=True)}" if info.get("feature_anchor") else ""
    result = escape(info.get("evidence") or "")
    if url:
        result = f'<a href="{url}">{result}</a>'
    return (
        f'<article class="workstream-row"><div><h3><a href="{href}">{escape(info["title"])}</a></h3>'
        f'<p>{escape(info["summary"])}</p></div><div class="workstream-evidence">'
        f'<span>{escape(info.get("label") or "")}</span><strong>{result}</strong></div></article>'
    )


def ordered_news(pairs):
    return sorted(pairs, key=lambda pair: pair[0].get("order", 100))


def newest_news(pairs):
    return sorted(ordered_news(pairs), key=lambda pair: pair[0].get("date") or "", reverse=True)


def update_toc(template, lang):
    toc = template.select_one(".toc")
    if not toc:
        return
    headings = template.select(".article > section[id] > h2")
    toc["hidden"] = "" if not headings else None
    if headings:
        del toc["hidden"]
    title = "本页内容" if lang == "zh" else "On this page"
    entries = [f'<p>{title}</p>']
    for heading in headings:
        anchor = escape(heading.parent["id"], quote=True)
        entries.append(f'<a href="#{anchor}">{escape(heading.get_text(" ", strip=True))}</a>')
    replace_contents(toc, fragment("".join(entries)))


def render_article(collection, entry, lang, output, research_cards):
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
    if related and existing:
        article.append(related)
    update_toc(page, lang)
    (output / target).write_text(str(page), encoding="utf-8")


def render_collections(records, output):
    pairs = [(entry, "news") for entry in records["news"]]
    pairs.extend(
        (entry, collection)
        for collection in ("individual", "research") for entry in records[collection]
        if entry.get("announce") and entry["slug"] != "index"
    )
    archive = f"{MEETING.as_posix()}/news/"
    ordered = newest_news(pairs)
    feed = {"schema_version": 1, "locales": {}}
    for lang, suffix in LANGUAGES.items():
        items = [
            news_item(entry, lang, collection, rel_prefix="" if collection == "news" else f"../{collection}/")
            for entry, collection in ordered
        ]
        archive_url = f"{archive}index{suffix}"
        feed["locales"][lang] = [dict(item, href=urljoin(archive_url, item["href"])) for item in items]
        homepage = output / f"index{suffix}"
        home = soup(homepage.read_text(encoding="utf-8"))
        recent = feed["locales"][lang][:3]
        latest_list = home.select_one("[data-latest-list]")
        if recent:
            replace_contents(latest_list, fragment("".join(news_card(item, heading="h3") for item in recent)))
            latest_list.attrs.pop("hidden", None)
        homepage.write_text(str(home), encoding="utf-8")

        news_list = output / MEETING / "news" / f"index{suffix}"
        page = soup(news_list.read_text(encoding="utf-8"))
        rows = page.select_one("[data-archive] .archive-list")
        replace_contents(rows, fragment("".join(map(news_card, items))))
        count = len(items)
        label = f"{count} 条记录" if lang == "zh" else f"{count} {'update' if count == 1 else 'updates'}"
        replace_contents(page.select_one("[data-results]"), label)
        news_list.write_text(str(page), encoding="utf-8")

        individual_list = output / MEETING / "individual" / f"index{suffix}"
        page = soup(individual_list.read_text(encoding="utf-8"))
        workstreams = [workstream_card(entry, lang) for entry, _ in ordered_news([(e, "individual") for e in records["individual"]])]
        replace_contents(page.select_one(".workstream-list"), fragment("".join(workstreams)))
        individual_list.write_text(str(page), encoding="utf-8")

        activities = newest_news([(entry, "research") for entry in records["research"] if entry["slug"] != "index"])
        research_cards = "".join(news_card(news_item(entry, lang, "research"), heading="h3") for entry, _ in activities)
        for collection in COLLECTIONS:
            expected = {f"{entry['slug']}{suffix}" for entry in records[collection] if not entry[lang].get("link")}
            expected.add(f"index{suffix}")
            for page_path in (output / MEETING / collection).glob(f"*{suffix}"):
                if (lang == "en" or not page_path.name.endswith(LANGUAGES["en"])) and page_path.name not in expected:
                    page_path.unlink()
            for entry in records[collection]:
                if not entry[lang].get("link"):
                    render_article(collection, entry, lang, output, research_cards)
    (output / "updates.json").write_text(json.dumps(feed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def output_admin(output, oauth_base_url, local_cms):
    with (ROOT / "admin/config.yml").open(encoding="utf-8") as config_file:
        config = yaml.safe_load(config_file)
    if local_cms:
        config["local_backend"] = True
    if oauth_base_url:
        parsed = urlsplit(oauth_base_url)
        if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
                or parsed.path not in {"", "/"} or parsed.query or parsed.fragment):
            raise ValueError("DECAP_OAUTH_BASE_URL must be an HTTPS service origin without a path")
        config["backend"]["base_url"] = oauth_base_url.rstrip("/")
    (output / "admin/config.yml").write_text(
        yaml.safe_dump(config, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )
    page = output / "admin/index.html"
    html = page.read_text(encoding="utf-8")
    if oauth_base_url or local_cms:
        html = html.replace('data-cms-mode="pending"', f'data-cms-mode="{"local" if local_cms else "github"}"')
    page.write_text(html, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "_site", help="Empty output directory")
    parser.add_argument("--local-cms", action="store_true", help="Enable Decap's local development proxy")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists() and any(output.iterdir()):
        parser.error("Choose an empty output directory for this build")
    records = read_records()
    output.mkdir(parents=True, exist_ok=True)
    for name in ("index.html", "index.en.html", ".nojekyll"):
        shutil.copy2(ROOT / name, output / name)
    for name in ("static", "output", "admin"):
        shutil.copytree(ROOT / name, output / name)
    render_collections(records, output)
    output_admin(output, os.environ.get("DECAP_OAUTH_BASE_URL", "").strip(), args.local_cms)
    print(f"Built {sum(len(group) for group in records.values())} bilingual CMS records in {output}")


if __name__ == "__main__":
    main()
