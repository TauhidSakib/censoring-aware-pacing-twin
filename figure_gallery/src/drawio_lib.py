"""Minimal draw.io (mxGraph) writer with geometric checks and CLI export.

Checks before export:
  * no two leaf nodes (boxes / free text) intersect (with a margin);
  * every child lies inside its container;
  * estimated wrapped-text height fits inside each box (no text spill);
  * straight / waypoint edges do not pass through unrelated boxes.
Export: draw.io desktop CLI (-x) to vector PDF and 300-dpi-equivalent PNG.
"""
import html
import itertools
import os
import re
import subprocess

DRAWIO = "/opt/homebrew/bin/drawio"
FONT = "Helvetica"
PAL = dict(blue="#DCEAF7", blue_s="#0072B2", orange="#FCEBD0", orange_s="#E69F00", green="#D5F0E6", green_s="#009E73",
           red="#FBE0D3", red_s="#D55E00", purple="#F5E1EE", purple_s="#CC79A7", grey="#EEEEEE", grey_s="#666666",
           yellow="#FBF7D0", yellow_s="#B8A900", white="#FFFFFF", sky="#E3F2FB", sky_s="#56B4E9")


def box_style(c="blue", rounded=True, bold=False, fs=11, dashed=False, shape=None, align="center", extra=""):
    s = (f"rounded={1 if rounded else 0};whiteSpace=wrap;html=1;fillColor={PAL[c]};strokeColor={PAL.get(c + '_s', '#333333')};"
         f"fontFamily={FONT};fontSize={fs};arcSize=8;spacing=6;align={align};verticalAlign=middle;"
         f"{'fontStyle=1;' if bold else ''}{'dashed=1;' if dashed else ''}")
    if shape:
        s += f"shape={shape};"
    return s + extra


def text_style(fs=10, align="center", color="#333333", bold=False, italic=False):
    st = (1 if bold else 0) + (2 if italic else 0)
    return (f"text;html=1;whiteSpace=wrap;fontFamily={FONT};fontSize={fs};align={align};verticalAlign=middle;"
            f"fontColor={color};fontStyle={st};spacing=2;")


def edge_style(color="#333333", dashed=False, width=1.4, orth=True, end="block", start="none"):
    return (f"endArrow={end};endFill=1;startArrow={start};startFill=1;html=1;strokeColor={color};strokeWidth={width};"
            f"{'edgeStyle=orthogonalEdgeStyle;' if orth else ''}rounded=1;{'dashed=1;' if dashed else ''}"
            f"fontFamily={FONT};fontSize=10;")


def _plain(label):
    t = re.sub(r"<br\s*/?>", "\n", label)
    t = re.sub(r"<[^>]+>", "", t)
    return html.unescape(t)


class Diagram:
    def __init__(self, name, title=""):
        self.name, self.title = name, title
        self.nodes, self.edges = {}, []

    def node(self, nid, label, x, y, w, h, style=None, parent=None, container=False, fs=None, decor=False):
        style = style or box_style()
        if fs:
            style = re.sub(r"fontSize=\d+", f"fontSize={fs}", style)
        self.nodes[nid] = dict(id=nid, label=label, x=x, y=y, w=w, h=h, style=style, parent=parent, container=container,
                               decor=decor)
        return nid

    def badge(self, nid, num, x, y, color="#0072B2", r=22):
        st = (f"ellipse;whiteSpace=wrap;html=1;fillColor={color};strokeColor=#FFFFFF;strokeWidth=2;fontColor=#FFFFFF;"
              f"fontStyle=1;fontFamily={FONT};fontSize=11;")
        return self.node(nid, str(num), x, y, r, r, style=st, decor=True)

    def dot(self, nid, x, y, r, fill="#FFFFFF", stroke="#333333", label="", fs=9, shape="ellipse"):
        st = (f"{shape};whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};fontFamily={FONT};fontSize={fs};"
              f"strokeWidth=1;")
        return self.node(nid, label, x, y, r, r, style=st, decor=True)

    def line(self, p0, p1, color="#999999", width=0.8, dashed=False, end="none", start="none", label=""):
        st = (f"endArrow={end};endFill=1;startArrow={start};startFill=1;html=1;strokeColor={color};strokeWidth={width};"
              f"{'dashed=1;' if dashed else ''}fontFamily={FONT};fontSize=10;labelBackgroundColor=#FFFFFF;")
        self.edges.append(dict(s=None, t=None, label=label, style=st, points=[], p0=p0, p1=p1))

    def text(self, nid, label, x, y, w, h, **kw):
        return self.node(nid, label, x, y, w, h, style=text_style(**kw))

    def group(self, nid, label, x, y, w, h, c="grey", fs=11):
        st = (f"rounded=1;whiteSpace=wrap;html=1;fillColor={PAL[c]};strokeColor={PAL.get(c + '_s', '#999999')};dashed=1;"
              f"fontFamily={FONT};fontSize={fs};fontStyle=1;verticalAlign=top;align=left;spacingLeft=8;spacingTop=4;arcSize=4;"
              f"opacity=60;")
        return self.node(nid, label, x, y, w, h, style=st, container=True)

    def edge(self, s, t, label="", style=None, points=None, exit=None, entry=None):
        st = style or edge_style()
        if exit:
            st += f"exitX={exit[0]};exitY={exit[1]};exitDx=0;exitDy=0;"
        if entry:
            st += f"entryX={entry[0]};entryY={entry[1]};entryDx=0;entryDy=0;"
        self.edges.append(dict(s=s, t=t, label=label, style=st, points=points or []))

    # ------------------------------------------------------------------ checks
    def _abs(self, n):
        return n["x"], n["y"], n["w"], n["h"]

    def check(self, margin=4):
        bad = []
        leaves = [n for n in self.nodes.values() if not n["container"] and not n["decor"]]
        conts = [n for n in self.nodes.values() if n["container"]]
        for a, b in itertools.combinations(leaves, 2):
            ax, ay, aw, ah = self._abs(a)
            bx, by_, bw, bh = self._abs(b)
            if ax < bx + bw + margin and bx < ax + aw + margin and ay < by_ + bh + margin and by_ < ay + ah + margin:
                bad.append(f"overlap {a['id']} x {b['id']}")
        for a, b in itertools.combinations(conts, 2):
            ax, ay, aw, ah = self._abs(a)
            bx, by_, bw, bh = self._abs(b)
            inside = (ax >= bx and ay >= by_ and ax + aw <= bx + bw and ay + ah <= by_ + bh) or \
                     (bx >= ax and by_ >= ay and bx + bw <= ax + aw and by_ + bh <= ay + ah)
            if not inside and ax < bx + bw and bx < ax + aw and ay < by_ + bh and by_ < ay + ah:
                bad.append(f"container overlap {a['id']} x {b['id']}")
        for n in leaves:  # leaves must not straddle a container border
            x, y, w, h = self._abs(n)
            for c in conts:
                cx, cy, cw, ch = self._abs(c)
                inter = x < cx + cw and cx < x + w and y < cy + ch and cy < y + h
                top = 18 if c["label"].strip() else 3
                inside = x >= cx + 2 and y >= cy + top and x + w <= cx + cw - 2 and y + h <= cy + ch - 2
                if inter and not inside:
                    bad.append(f"{n['id']} straddles container {c['id']}")
        for n in leaves:  # text fit estimate
            m_ = re.search(r"fontSize=([\d.]+)", n["style"])
            if not m_ or not n["label"].strip():
                continue
            fs = float(m_.group(1))
            pad = 4 if n["style"].startswith("text;") else 12
            cpl = max(1, int((n["w"] - pad) / (fs * 0.56)))
            lines = 0
            for ln in _plain(n["label"]).split("\n"):
                lines += max(1, -(-len(ln) // cpl))
            need = lines * fs * 1.22 + pad
            if need > n["h"] + 1:
                bad.append(f"text spill {n['id']} (need {need:.0f}px, have {n['h']}px)")
        for e in self.edges:  # waypoint polyline vs unrelated boxes
            if not e["points"]:
                continue
            for (x0, y0), (x1, y1) in zip(e["points"][:-1], e["points"][1:]):
                for n in leaves:
                    if n["id"] in (e["s"], e["t"]):
                        continue
                    x, y, w, h = self._abs(n)
                    if min(x0, x1) < x + w and max(x0, x1) > x and min(y0, y1) < y + h and max(y0, y1) > y:
                        bad.append(f"edge {e['s']}->{e['t']} crosses {n['id']}")
        return bad

    # ------------------------------------------------------------------ write / export
    def xml(self):
        cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
        order = sorted(self.nodes.values(), key=lambda n: (not n["container"]))
        cont = [n for n in order if n["container"]]
        rest = [n for n in order if not n["container"]]
        free = [e for e in self.edges if e["s"] is None]
        self.edges = free + [e for e in self.edges if e["s"] is not None]
        self._rest = rest
        for n in cont:
            cells.append(f'<mxCell id="{n["id"]}" value="{html.escape(n["label"], quote=True)}" style="{n["style"]}" '
                         f'vertex="1" parent="1"><mxGeometry x="{n["x"]}" y="{n["y"]}" width="{n["w"]}" height="{n["h"]}" '
                         f'as="geometry"/></mxCell>')
        nfree = len(free)
        for i, e in enumerate(self.edges):
            if i == nfree:
                for n in rest:
                    cells.append(f'<mxCell id="{n["id"]}" value="{html.escape(n["label"], quote=True)}" style="{n["style"]}" '
                                 f'vertex="1" parent="1"><mxGeometry x="{n["x"]}" y="{n["y"]}" width="{n["w"]}" height="{n["h"]}" '
                                 f'as="geometry"/></mxCell>')
            if e["s"] is None:
                cells.append(f'<mxCell id="e{i}" value="{html.escape(e["label"], quote=True)}" style="{e["style"]}" edge="1" '
                             f'parent="1"><mxGeometry relative="1" as="geometry"><mxPoint x="{e["p0"][0]}" y="{e["p0"][1]}" '
                             f'as="sourcePoint"/><mxPoint x="{e["p1"][0]}" y="{e["p1"][1]}" as="targetPoint"/></mxGeometry></mxCell>')
                continue
            pts = "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in e["points"])
            arr = f'<Array as="points">{pts}</Array>' if pts else ""
            cells.append(f'<mxCell id="e{i}" value="{html.escape(e["label"], quote=True)}" style="{e["style"]}" edge="1" '
                         f'parent="1" source="{e["s"]}" target="{e["t"]}"><mxGeometry relative="1" as="geometry">{arr}'
                         f'</mxGeometry></mxCell>')
        if nfree == len(self.edges):
            for n in rest:
                cells.append(f'<mxCell id="{n["id"]}" value="{html.escape(n["label"], quote=True)}" style="{n["style"]}" '
                             f'vertex="1" parent="1"><mxGeometry x="{n["x"]}" y="{n["y"]}" width="{n["w"]}" height="{n["h"]}" '
                             f'as="geometry"/></mxCell>')
        return ('<mxfile host="figure_gallery"><diagram name="' + html.escape(self.name) + '"><mxGraphModel dx="1200" dy="800" '
                'grid="0" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="0" pageScale="1" '
                'background="#FFFFFF" math="0" shadow="0"><root>' + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>")

    def export(self, outdir, strict=True):
        bad = self.check()
        if bad and strict:
            raise SystemExit(f"[{self.name}] layout problems:\n  " + "\n  ".join(bad))
        os.makedirs(outdir, exist_ok=True)
        src = os.path.join(outdir, self.name + ".drawio")
        open(src, "w").write(self.xml())
        for fmt, extra in (("pdf", ["--crop"]), ("png", ["--scale", "3", "--border", "12"]), ("svg", [])):
            out = os.path.join(outdir, f"{self.name}.{fmt}")
            subprocess.run([DRAWIO, "-x", "-f", fmt, *extra, "-o", out, src], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"{self.name:40s} nodes={len(self.nodes):3d} edges={len(self.edges):3d} layout-issues={len(bad)}")
        return bad
