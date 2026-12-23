"""Interactive illustration of the proposed handoffs in Project Brief, Fig. 2."""

from html import escape

# Module ID -> localised name, public credit or bilingual caption, position.
ROLES = {
    "vision": ("图像分析", "Image analysis", "Jinchi Yao", 40, 54),
    "adaptive-sampling": ("采样决策", "Sampling decisions", "Yingjiu Zheng", 425, 99),
    "digital-twin": ("三维数字孪生", "3D digital twin", "Jingken Chen", 830, 54),
    "sensing": ("机载采样", "Onboard sampling", "Shaojie Zheng", 40, 246),
    "estimate": ("气源估计", "Source estimate", ("团队共同任务", "Shared team task"), 440, 258),
    "navigation": ("局部导航", "Local navigation", ("路径规划", "Path planning"), 830, 246),
}

# The board labels the exchanges for the selected patrol step.
# Source, destination, type, route, label centre, Chinese and English.
EXCHANGES = [
    ("sensing", "vision", "data", "M165 246V142", (165, 194), "机载相机图像", "Camera frames"),
    (
        "vision",
        "adaptive-sampling",
        "data",
        "M290 98C365 98 350 132 425 132",
        (358, 114),
        "设备线索与图像编号",
        "Cues and image ID",
    ),
    (
        "vision",
        "digital-twin",
        "data",
        "M218 54V49Q218 23 244 23H876Q902 23 902 49V54",
        (560, 23),
        "图像编号与标签",
        "Image ID and label",
    ),
    (
        "digital-twin",
        "adaptive-sampling",
        "data",
        "M830 88C760 88 765 125 695 125",
        (762, 105),
        "地图与准入限制",
        "Map & access rules",
    ),
    (
        "estimate",
        "adaptive-sampling",
        "shared",
        "M560 258V197",
        (560, 228),
        "气源估计",
        "Source estimate",
    ),
    (
        "adaptive-sampling",
        "navigation",
        "command",
        "M673 197C721 240 771 274 830 274",
        (763, 255),
        "目标、重试或停止",
        "Goal, retry or stop",
    ),
    (
        "navigation",
        "sensing",
        "command",
        "M902 334V339Q902 365 876 365H244Q218 365 218 339V334",
        (560, 365),
        "运动指令",
        "Motion command",
    ),
    (
        "navigation",
        "adaptive-sampling",
        "data",
        "M830 312C713 312 705 258 636 197",
        (755, 300),
        "到达或受阻",
        "Arrival or blockage",
    ),
    ("sensing", "estimate", "data", "M290 294H440", (365, 294), "有效气体读数", "Valid gas readings"),
    (
        "sensing",
        "adaptive-sampling",
        "data",
        "M290 256C366 256 356 172 425 172",
        (356, 216),
        "采样故障",
        "Sampling fault",
    ),
    (
        "navigation",
        "digital-twin",
        "data",
        "M955 246V142",
        (955, 194),
        "停驻位姿与状态",
        "Stop pose and status",
    ),
    (
        "adaptive-sampling",
        "digital-twin",
        "command",
        "M695 165C771 165 764 125 830 125",
        (762, 146),
        "目标及估计结果",
        "Goal and estimate",
    ),
    (
        "sensing",
        "digital-twin",
        "data",
        "M265 246Q265 227 293 227H792Q861 227 861 162V142",
        (554, 227),
        "上报读数、时间与位置",
        "Sample report with time and position",
    ),
]

# The final tuple selects the EXCHANGES to illuminate together.
STEPS = [
    (
        "识别设备",
        "Detect equipment",
        "图像分析模块将门牌和设备与相机位置关联，把视觉线索和图像编号交给采样决策模块。",
        "Image analysis links room signs and equipment to the camera position and sends the planner visual cues and the image ID.",
        (0, 1),
    ),
    (
        "选择采样点",
        "Select a stop",
        "巡检点须在许可范围内。在受控气源试验中，任务规划还会参考气源估计选点。",
        "The planner selects a permitted stop. In controlled gas trials, it can also use the source estimate.",
        (3, 4),
    ),
    (
        "前往目标",
        "Navigate",
        "机器人向采样点移动。若途中受阻，局部导航会通知决策模块，后者可以重试或改选目标。",
        "Navigation guides the robot to the goal and reports arrival or blockage. The planner can retry or choose another stop.",
        (5, 6, 7),
    ),
    (
        "停稳采样",
        "Take a sample",
        "机器狗停稳后采集气体读数，连同时间和位置上报巡检系统。有效读数也用于气源估计，采样故障反馈给决策模块。",
        "The robot steadies itself and reports the gas reading, time and position to the patrol system. Valid readings also inform source estimates. Sampling faults go to the planner.",
        (8, 9, 12),
    ),
    (
        "报警与复查",
        "Alert and review",
        "读数有效且达到报警条件时，巡检系统通知值班人员。地图标出机器狗的采样位置，供值班人员查看读数和现场图像。",
        "The system alerts duty staff when a valid reading meets the alarm rule. Staff can use the map to check where the sample was taken and review the reading and images.",
        (2, 10, 12),
    ),
]


def team_diagram(areas, base, suffix, *, english):
    def t(zh, en):
        return en if english else zh

    def name(key):
        return escape(ROLES[key][english])

    nodes = []
    for key, (_, _, caption, x, y) in ROLES.items():
        detail = escape(t(*caption) if isinstance(caption, tuple) else caption)
        pos = f"--x:{x / 1120:.5%};--y:{y / 388:.5%}"
        attrs = f'class="team-node team-node--{key}" data-role="{key}" style="{pos}"'
        label = (
            f'<svg aria-hidden="true" viewBox="0 0 64 64"><use href="static/images/roles.svg#{key}"/></svg>'
            f"<div><strong>{name(key)}</strong><span>{detail}</span></div>"
        )
        if key in areas:
            area = escape(areas[key]["title"])
            nodes.append(
                f'<a {attrs} href="{base}individual/{key}{suffix}" '
                f'aria-label="{name(key)} · {detail} · {area}">{label}</a>'
            )
        else:
            nodes.append(f"<div {attrs}>{label}</div>")

    markers = "".join(
        f'<marker id="arrow-{kind}" markerWidth="9" markerHeight="10" refX="8" refY="5" orient="auto" '
        f'markerUnits="userSpaceOnUse"><path class="kind-{kind}" fill="currentColor" d="M0 1L9 5 0 9Z"/></marker>'
        for kind in ("data", "command", "shared")
    )
    edges, labels, descriptions = [], [], []
    for i, (source, destination, kind, route, (x, y), zh, en) in enumerate(EXCHANGES):
        text = escape(t(zh, en))
        edges.append(
            f'<g class="exchange kind-{kind}" data-from="{source}" data-to="{destination}">'
            f'<path class="assignment-edge" d="{route}" marker-end="url(#arrow-{kind})"/>'
            f'<path class="signal" d="{route}" pathLength="100"/></g>'
        )
        labels.append(f'<text x="{x}" y="{y}" data-label-for="{i}" class="kind-{kind}">{text}</text>')
        descriptions.append(f"<li><span>{name(source)} → {name(destination)}</span> {text}</li>")

    buttons = []
    for n, (zh, en, note, translation, indexes) in enumerate(STEPS, 1):
        ids = " ".join(map(str, indexes))
        buttons.append(
            f'<button type="button" data-edges="{ids}" data-note="{escape(t(note,translation))}" '
            f'aria-pressed="false"><span>0{n}</span>{t(zh,en)}</button>'
        )
    play = t("播放流程", "Play")
    pause = t("暂停播放", "Pause")
    intro = t(
        "机器狗把气体读数、时间和位置上报巡检系统。选择步骤查看各课题如何配合。",
        "The robot reports each gas reading, time and position to the patrol system. Select a step to see how the team works together.",
    )
    return (
        '<figure class="team-diagram">'
        f'<div class="walkthrough" role="group" aria-label="{t("巡检流程演示","Inspection walkthrough")}" hidden>'
        f'<button type="button" class="play-flow" data-play="{play}" data-pause="{pause}">{play}</button>'
        f'{"".join(buttons)}</div>'
        '<div class="team-diagram-board">'
        '<svg class="assignment-wires" viewBox="0 0 1120 388" aria-hidden="true">'
        f'<defs>{markers}</defs>{"".join(edges)}{"".join(labels)}</svg>'
        f'{"".join(nodes)}</div>'
        f'<p class="step-note" role="status" hidden>{intro}</p>'
        '<figcaption class="assignment-caption">'
        f'<details class="assignment-details"><summary>{t("查看拟定接口","Proposed handoffs")}</summary>'
        f'<ul>{"".join(descriptions)}</ul></details>'
        '<span class="flow-key">'
        f'<span class="kind-data">{t("观测与状态","Observations and status")}</span>'
        f'<span class="kind-command">{t("指令与结果","Commands and results")}</span>'
        "</span>"
        f'<a href="{base}major/index{suffix}#system">{t("巡检与交接","Inspection and handover")} →</a>'
        f'<a id="validation" href="{base}major/index{suffix}#validation">{t("验证计划","Validation plan")} →</a>'
        "</figcaption></figure>"
    )
