"""Shared navigation, research connections, and content indexes for the bilingual site."""

import posixpath
import re
from html import escape as esc

from bs4 import BeautifulSoup

MENU = {
    "major": ("项目概览", "Overview"),
    "individual": ("研究方向", "Research"),
    "experiments": ("实验与演示", "Experiments"),
    "news": ("项目动态", "Updates"),
    "resources": ("项目资料", "Resources"),
}
EDGES = [
    ("vision", "adaptive-sampling", "设备位置与视觉线索", "Equipment locations and visual cues"),
    ("adaptive-sampling", "navigation", "采样目标与通行约束", "Sampling goals and constraints"),
    ("navigation", "sensing", "到达状态与采样位姿", "Arrival and sampling pose"),
    ("sensing", "adaptive-sampling", "读数与采样状态", "Readings and sample status"),
    ("navigation", "adaptive-sampling", "路线受阻信息", "Blocked routes"),
    ("vision", "digital-twin", "图像与目标标注", "Annotated images"),
    ("navigation", "digital-twin", "轨迹与地图", "Trajectories and maps"),
    ("sensing", "digital-twin", "带时间戳的观测", "Time-stamped readings"),
    ("digital-twin", "adaptive-sampling", "漏查点与复查范围", "Missed locations and follow-up areas"),
]
DOCS = {"meeting", "pqa", "document"}
EXTENSIONS = {"jpg", "jpeg", "png", "gif", "webp", "pdf", "glb", "ply", "mp4", "webm"}


def put(node, html):
    node.clear()
    node.extend(list(BeautifulSoup(html, "html5lib").body.contents))


def upload(path):
    if not re.fullmatch(r"[a-f0-9]{32}\.[a-z0-9]+", path) or path.split(".")[-1] not in EXTENSIONS:
        raise ValueError("无效的上传文件名")
    return "../../../static/uploads/" + path


def media(entry, lang):
    out = []
    for file in entry.get("files", []):
        src = upload(file["id"])
        ext = src.split(".")[-1]
        name = esc(file.get("caption") or file["name"])
        link = f'<a href="{src}">{name} ↗</a>'
        if ext in {"mp4", "webm"}:
            view = f'<video src="{src}" controls playsinline preload="metadata"></video>'
        elif ext == "glb":
            view = f'<div class="model" data-model="{src}"><button class="button">{"查看三维模型" if lang == "zh" else "View 3D model"}</button></div>'
        elif ext == "pdf":
            view = f'<iframe title="{name}" loading="lazy" src="{src}"></iframe>'
        else:
            view = f'<img loading="lazy" src="{src}" alt="{name}">'
        out.append(f'<figure class="media">{view}<figcaption>{link}</figcaption></figure>')
    return "".join(out)


class Sections:
    def __init__(self, records, lang, items):
        self.lang = lang
        self.en = lang == "en"
        self.s = ".en.html" if self.en else ".html"
        self.areas = {
            e["slug"]: e[lang] for e in sorted(records["individual"], key=lambda e: e.get("order", 100))
        }
        self.items = items

    def t(self, zh, en):
        return en if self.en else zh

    def title(self, key):
        return esc(self.areas[key]["title"])

    def areas_html(self):
        rows = []
        for key, area in self.areas.items():
            href = f"{key}{self.s}"
            evidence = esc(area.get("evidence") or "")
            anchor = esc(area.get("feature_anchor") or "")
            if anchor:
                evidence = f'<a href="{href}#{anchor}">{evidence}</a>'
            rows.append(
                f'<article class="workstream-row"><div><h3><a href="{href}">{self.title(key)}</a></h3>'
                f'<p>{esc(area["summary"])}</p></div><div class="workstream-evidence">'
                f'<span>{esc(area.get("label") or "")}</span><strong>{evidence}</strong></div></article>'
            )
        return "".join(rows)

    def area_cards(self, base):
        cards = []
        for key, area in self.areas.items():
            title = esc(area["title"])
            question = esc(area.get("question") or area["summary"])
            cards.append(
                f'<a class="area-card" href="{base}individual/{key}{self.s}">'
                f'<h3>{title}</h3><p>{question}</p><span aria-hidden="true">↗</span></a>'
            )
        return "".join(cards)

    def system(self, base):
        steps = [
            ("vision", "识别设备", "Identify equipment"),
            ("adaptive-sampling", "选择采样点", "Choose a sampling site"),
            ("navigation", "规划并执行路线", "Plan and follow a route"),
            ("sensing", "采集气体读数", "Measure gas"),
        ]

        def area_link(key, zh, en):
            return f'<a href="{base}individual/{key}{self.s}">{self.t(zh,en)}</a>'

        nodes = [f"<li>{area_link(key, zh, en)}</li>" for key, zh, en in steps]
        twin = area_link("digital-twin", "数字孪生", "Digital twin")
        records = self.t(
            "识别、导航和采样产生的设备图像、轨迹与读数汇入数字孪生，供现场复查。",
            "Equipment images, routes and gas readings feed into the digital twin for follow-up.",
        )
        feedback = self.t(
            "路线受阻、气体读数更新或发现漏查点后，任务规划会重新选择采样位置。",
            "Blocked routes, new readings and missed locations inform the next sampling decision.",
        )
        return (
            f'<div class="system-flow"><ol class="system-steps">{"".join(nodes)}</ol>'
            f'<div class="system-record"><strong>{twin}</strong><p>{records}</p></div>'
            f'<p class="system-feedback"><span aria-hidden="true">↶</span> {feedback}</p></div>'
        )

    def links(self, key):
        connections = []
        for a, b, zh, en in EDGES:
            if key in (a, b):
                inbound = key == b
                other = a if inbound else b
                verb = self.t("来自", "From") if inbound else self.t("发往", "To")
                connections.append(
                    f'<a href="{other}{self.s}"><small>{verb}</small><strong>{self.title(other)}</strong><span>{self.t(zh,en)}</span></a>'
                )
        return (
            '<section id="connections"><h2>'
            + self.t("模块协作", "Connections")
            + '</h2><div class="connections">'
            + "".join(connections)
            + "</div></section>"
        )

    def cards(self, entries, base="../"):
        def resolve(path):
            if path.startswith(("https://", "http://", "/")):
                return esc(path)
            return esc(posixpath.normpath(base + "news/" + path))

        cards = []
        for item in entries:
            href = resolve(item["href"])
            cover = item.get("cover")
            image = f'<img loading="lazy" alt="" src="{resolve(cover)}">' if cover else ""
            cards.append(
                f'<a class="exhibit" href="{href}">{image}<span>{esc(item["category_label"])} · {esc(item["date"])}</span><h3>{esc(item["title"])}</h3><p>{esc(item["summary"])}</p></a>'
            )
        return "".join(cards)

    def demos(self, base="../", *, anchor=""):
        id_attr = f' id="{anchor}"' if anchor else ""
        return (
            f'<a class="exhibit"{id_attr} href="{base}individual/navigation{self.s}#demo"><img alt="" loading="lazy" src="{base}assets/navigation-demo.jpg">'
            f'<span>{self.t("系统集成 · RViz","Integration · RViz")}</span><h3>{self.t("四足机器人导航回放","Quadruped navigation replay")}</h3>'
            f'<p>{self.t("对照点云、规划路径与机器人位置，查看导航执行过程。","Compare the point cloud, path and robot position during a run.")}</p></a>'
        )

    def library(self, section):
        if section == "experiments":
            filters = [
                ("simulation", "仿真实验", "Simulation"),
                ("hardware", "实机实验", "Hardware"),
                ("integration", "系统集成", "Integration"),
                ("model", "三维模型", "3D models"),
            ]
            text = self.t(
                "查看仿真记录、实机实验、系统联调和交互模型。",
                "Explore simulations, hardware tests, integrated systems and 3D models.",
            )
            parts = []
            for kind, zh, en in filters:
                cards = self.cards([i for i in self.items if i.get("kind") == kind])
                if kind == "integration":
                    cards += self.demos()
                if cards:
                    parts.append(
                        f'<section id="{kind}"><h2>{self.t(zh,en)}</h2><div class="showcase">{cards}</div></section>'
                    )
            body = "".join(parts)
        else:
            text = self.t(
                "查看项目提案、组会记录与答辩材料。",
                "Browse project documents, meeting notes and assessment materials.",
            )
            files = [
                ("Project_Brief.pdf", "项目提案", "Project brief"),
                ("pqa-outline.pdf", "PQA 大纲", "PQA outline"),
                ("proposal-template.zip", "提案模板", "Proposal template"),
            ]
            body = "<section><h2>" + self.t("文档与附件", "Downloads") + '</h2><div class="file-list">'
            for file, zh, en in files:
                body += f'<a href="../assets/{file}">{self.t(zh,en)} <small>{file.split(".")[-1].upper()} ↗</small></a>'
            body += (
                "</div></section><section><h2>"
                + self.t("组会与资料", "Meetings and materials")
                + '</h2><div class="showcase">'
            )
            body += self.cards([i for i in self.items if i.get("kind") in DOCS]) + "</div></section>"
        return f'<header class="wrap page-heading"><h1>{MENU[section][self.en]}</h1><p class="lead">{text}</p></header><div class="wrap library">{body}</div>'

    def frame(self, page, section):
        root = "../../../" if section else ""
        base = "../" if section else "output/group-meeting/"
        selected = ' aria-current="page"' if not section else ""
        nav = [f'<a href="{root}index{self.s}"{selected}>{self.t("主页","Home")}</a>']
        for folder, labels in MENU.items():
            current = (
                ' aria-current="page"'
                if folder == section or (section == "research" and folder == "news")
                else ""
            )
            nav.append(f'<a href="{base}{folder}/index{self.s}"{current}>{labels[self.en]}</a>')
        put(page.select_one(".global-nav"), "".join(nav))
        footer = page.select_one(".footer-inner")
        for old in footer.select("a"):
            old.decompose()
        footer_links = [
            (f"{base}research/index{self.s}", self.t("实地调研", "Field research")),
            (f"{root}admin/", self.t("内容管理", "Content studio")),
        ]
        if not section:
            footer_links[0:0] = [(f"{base}resources/index{self.s}", self.t("项目资料", "Resources"))]
        for url, label in footer_links:
            link = page.new_tag("a", href=url)
            link.string = label
            footer.append(link)
        for link in page.select("main a[href]"):
            href = link["href"].split("#")[0]
            if href in (
                "index" + self.s,
                "../individual/index" + self.s,
            ) and "global-nav" not in link.parent.get("class", []):
                if link.get_text(strip=True) in {
                    "个人进展",
                    "研究进展",
                    "Research updates",
                    "Workstreams",
                    "Individual progress",
                    "Team updates",
                    "团队动态",
                    "All workstreams",
                }:
                    link.string = (
                        MENU["individual" if "individual" in href else section][self.en]
                        if section in MENU
                        else self.t("项目动态", "Updates")
                    )
