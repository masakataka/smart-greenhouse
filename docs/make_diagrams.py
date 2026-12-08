"""
Builds the Logic diagrams for the report:
  docs/flowchart.png     - flowchart picture
  docs/flowchart.drawio  - the same flowchart, editable in draw.io (app.diagrams.net -> File -> Open)
  docs/truth_table.png   - truth table picture

Run from the project root:  python docs/make_diagrams.py
"""
from xml.sax.saxutils import escape

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Ellipse

W, H = 920, 1190
MAIN_X, ACT_X, BUS_X = 300, 640, 830

C_TERM, C_PROC, C_DEC, C_ACT, C_IO = "#d5e8d4", "#dae8fc", "#fff2cc", "#f8cecc", "#e1d5e7"

# id: (shape, cx, cy, w, h, text, color)
NODES = {
    "start": ("oval", MAIN_X, 40, 170, 46, "START", C_TERM),
    "setup": ("rect", MAIN_X, 120, 300, 58, "Setup: pump OFF, alarm OFF\ninit LCD and DHT22", C_PROC),
    "read":  ("rect", MAIN_X, 210, 300, 58, "Read T, H (DHT22) and raw (A0)\nsoil = raw * 100 / 1023", C_IO),
    "d1": ("dia", MAIN_X, 320, 270, 92, "raw < 10  or\nraw > 1013 ?", C_DEC),
    "d2": ("dia", MAIN_X, 440, 270, 92, "state = REST and\nrest < 30 s ?", C_DEC),
    "d3": ("dia", MAIN_X, 560, 270, 92, "state = WATERING\nand soil >= 60 % ?", C_DEC),
    "d4": ("dia", MAIN_X, 680, 270, 92, "state = WATERING and\npump ON >= 10 s ?", C_DEC),
    "d5": ("dia", MAIN_X, 800, 270, 92, "soil < 30 %  or\nstate = WATERING ?", C_DEC),
    "a1": ("rect", ACT_X, 320, 270, 72, "state = FAULT\npump OFF, alarm BLINKS\nLCD: SENSOR FAULT!", C_ACT),
    "a2": ("rect", ACT_X, 440, 270, 62, "stay in REST\npump OFF, alarm ON", C_ACT),
    "a3": ("rect", ACT_X, 560, 270, 62, "state = IDLE\npump OFF (soil is wet)", C_PROC),
    "a4": ("rect", ACT_X, 680, 270, 72, "state = REST\npump OFF, alarm ON\nstart 30 s rest timer", C_ACT),
    "a5": ("rect", ACT_X, 800, 270, 72, "state = WATERING\npump ON\n(start 10 s timer if new)", C_PROC),
    "a6": ("rect", MAIN_X, 915, 270, 58, "state = IDLE\npump OFF, alarm OFF", C_PROC),
    "show": ("rect", MAIN_X, 1030, 300, 58, "Show T, H, soil, state on LCD\nprint CSV line to Serial", C_IO),
    "wait": ("rect", MAIN_X, 1130, 200, 46, "wait 1 s", C_PROC),
}

# (from, to, label, waypoints)
EDGES = [
    ("start", "setup", "", []), ("setup", "read", "", []), ("read", "d1", "", []),
    ("d1", "a1", "yes", []), ("d1", "d2", "no", []),
    ("d2", "a2", "yes", []), ("d2", "d3", "no", []),
    ("d3", "a3", "yes", []), ("d3", "d4", "no", []),
    ("d4", "a4", "yes", []), ("d4", "d5", "no", []),
    ("d5", "a5", "yes", []), ("d5", "a6", "no", []),
    ("a6", "show", "", []), ("show", "wait", "", []),
] + [(a, "show", "", [(BUS_X, NODES[a][2]), (BUS_X, 1030)]) for a in ("a1", "a2", "a3", "a4", "a5")] + [
    ("wait", "read", "", [(60, 1130), (60, 210)]),
]


def side_point(node, toward):
    """Point on the node border in the direction of `toward` (orthogonal: left/right/top/bottom)."""
    _, cx, cy, w, h, _, _ = NODES[node]
    tx, ty = toward
    if abs(tx - cx) > abs(ty - cy):
        return (cx + w / 2, cy) if tx > cx else (cx - w / 2, cy)
    return (cx, cy + h / 2) if ty > cy else (cx, cy - h / 2)


def draw_png(path):
    fig = plt.figure(figsize=(W / 100, H / 100), dpi=130)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")

    for shape, cx, cy, w, h, text, color in NODES.values():
        if shape == "oval":
            p = Ellipse((cx, cy), w, h, fc=color, ec="#333", lw=1.4)
        elif shape == "dia":
            p = Polygon([(cx, cy - h / 2), (cx + w / 2, cy), (cx, cy + h / 2), (cx - w / 2, cy)],
                        fc=color, ec="#333", lw=1.4)
        else:
            p = FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle="round,pad=0,rounding_size=8",
                               fc=color, ec="#333", lw=1.4)
        ax.add_patch(p)
        ax.text(cx, cy, text, ha="center", va="center", fontsize=9.5,
                fontweight="bold" if shape == "oval" else "normal")

    for src, dst, label, pts in EDGES:
        first = pts[0] if pts else (NODES[dst][1], NODES[dst][2])
        last = pts[-1] if pts else (NODES[src][1], NODES[src][2])
        path_pts = [side_point(src, first)] + pts + [side_point(dst, last)]
        xs, ys = zip(*path_pts)
        ax.plot(xs[:-1] + (xs[-1],), ys, color="#333", lw=1.3)
        ax.annotate("", xy=path_pts[-1], xytext=path_pts[-2],
                    arrowprops=dict(arrowstyle="-|>", color="#333", lw=1.3, shrinkA=0, shrinkB=0))
        if label:
            (x0, y0), (x1, y1) = path_pts[0], path_pts[1]
            if y0 == y1:   # horizontal -> label above
                ax.text(x0 + 12, y0 - 8, label, fontsize=9, color="#1a7f37", fontweight="bold")
            else:          # vertical -> label at right
                ax.text(x0 + 8, y0 + 16, label, fontsize=9, color="#b42318", fontweight="bold")

    ax.text(W / 2, H - 12, "Smart Greenhouse - control loop (runs every second)",
            ha="center", fontsize=10, style="italic", color="#555")
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def write_drawio(path):
    style = {
        "oval": "ellipse;whiteSpace=wrap;html=1;fontStyle=1;",
        "rect": "rounded=1;whiteSpace=wrap;html=1;",
        "dia": "rhombus;whiteSpace=wrap;html=1;",
    }
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    for nid, (shape, cx, cy, w, h, text, color) in NODES.items():
        val = escape(text).replace("\n", "&lt;br&gt;")
        cells.append(
            f'<mxCell id="{nid}" value="{val}" style="{style[shape]}fillColor={color};strokeColor=#333333;" '
            f'vertex="1" parent="1"><mxGeometry x="{cx - w / 2}" y="{cy - h / 2}" width="{w}" height="{h}" '
            f'as="geometry"/></mxCell>')
    for i, (src, dst, label, pts) in enumerate(EDGES):
        pts_xml = ""
        if pts:
            pts_xml = '<Array as="points">' + "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in pts) + "</Array>"
        color = "fontColor=#1a7f37;" if label == "yes" else "fontColor=#b42318;" if label == "no" else ""
        cells.append(
            f'<mxCell id="e{i}" value="{label}" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;'
            f'endArrow=block;fontStyle=1;{color}" edge="1" parent="1" source="{src}" target="{dst}">'
            f'<mxGeometry relative="1" as="geometry">{pts_xml}</mxGeometry></mxCell>')
    xml = (
        '<mxfile host="app.diagrams.net"><diagram name="Smart Greenhouse flowchart" id="flow">'
        f'<mxGraphModel dx="1000" dy="1200" grid="1" gridSize="10" page="1" pageWidth="{W}" pageHeight="{H}">'
        "<root>" + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>\n"
    )
    with open(path, "w", encoding="utf-8") as f:
        f.write(xml)


TRUTH_HEAD = ["F\nsensor\nfault", "D\nsoil\n< 30 %", "W\nsoil\n>= 60 %", "T\npump ON\n>= 10 s",
              "Current\nstate", "Next\nstate", "Pump", "Alarm"]
TRUTH_ROWS = [
    ["1", "x", "x", "x", "any", "FAULT", "0", "blink"],
    ["0", "0", "0", "x", "IDLE", "IDLE", "0", "0"],
    ["0", "0", "1", "x", "IDLE", "IDLE", "0", "0"],
    ["0", "1", "0", "x", "IDLE", "WATERING", "1", "0"],
    ["0", "1", "0", "0", "WATERING", "WATERING", "1", "0"],
    ["0", "0", "0", "0", "WATERING", "WATERING", "1", "0"],
    ["0", "0", "1", "x", "WATERING", "IDLE", "0", "0"],
    ["0", "x", "0", "1", "WATERING", "REST", "0", "1"],
    ["0", "x", "x", "x", "REST (< 30 s)", "REST", "0", "1"],
    ["0", "x", "x", "x", "REST (>= 30 s)", "IDLE", "0", "0"],
    ["0", "x", "x", "x", "FAULT", "IDLE", "0", "0"],
]


def draw_truth_table(path):
    fig, ax = plt.subplots(figsize=(10, 5.2), dpi=130)
    ax.axis("off")
    ax.set_title("Smart Greenhouse - truth table", fontsize=14, fontweight="bold", pad=12)
    tbl = ax.table(cellText=TRUTH_ROWS, colLabels=TRUTH_HEAD, loc="center", cellLoc="center",
                    colWidths=[0.1, 0.1, 0.1, 0.1, 0.19, 0.15, 0.08, 0.08])
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(10)
    tbl.scale(1, 1.75)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("#888")
        if r == 0:
            cell.set_facecolor("#dae8fc")
            cell.set_text_props(fontweight="bold")
            cell.set_height(cell.get_height() * 1.9)
        else:
            val = cell.get_text().get_text()
            if c == 6 and val == "1":
                cell.set_facecolor("#cfe8ff")
            elif c == 7 and val != "0":
                cell.set_facecolor("#f8cecc")
            elif c < 4:
                cell.set_facecolor("#fafafa")
    fig.text(0.5, 0.035,
             "x = does not matter.   D and W cannot both be 1.   Between 30 % and 60 % the pump keeps its "
             "previous state (hysteresis).", ha="center", fontsize=9, color="#444")
    fig.savefig(path, facecolor="white", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    draw_png("docs/flowchart.png")
    write_drawio("docs/flowchart.drawio")
    draw_truth_table("docs/truth_table.png")
    print("Saved: docs/flowchart.png, docs/flowchart.drawio, docs/truth_table.png")
