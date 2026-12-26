#!/usr/bin/env python3
"""Render guide/*.md into the two HTML views, both written beside their sources.

    python guide/build.py

    guide/ai-native-build-guide.html   standalone page — open this in a browser
    guide/artifact.html                body-only variant, for publishing as an Artifact

Markdown is the source of truth. Edit the Markdown, run this, never edit the HTML.

Design notes
------------
Palette is achromatic (matching the app's shadcn theme); the only colour is the six
node accents lifted from features/workflows/nodes/node-registry.ts, one per track.
Progress states reuse the app's own RunStep vocabulary: pending / running / done.
"""

from __future__ import annotations

import html
import re
from pathlib import Path

GUIDE = Path(__file__).parent
# Both outputs live beside their sources. OUT is the standalone page you open in a
# browser; ART is the same content without the document skeleton, for publishing as
# an Artifact (the host supplies its own doctype/head/body).
OUT = GUIDE / "ai-native-build-guide.html"
ART = GUIDE / "artifact.html"

# ---------------------------------------------------------------- config

VIEWS = [
    ("start", "Start here", ["03-start-here.md"]),
    ("overview", "Overview", ["00-brief.md", "02-map.md"]),
    ("protocol", "Protocol", ["01-protocol.md"]),
    ("units", "Units", [
        "10-track-ground.md", "20-track-shell.md", "30-track-canvas.md",
        "40-track-runtime.md", "50-track-nodes.md", "60-track-ops.md",
    ]),
    ("reference", "Reference", [
        "90-appendix-patterns.md", "91-appendix-failures.md", "92-appendix-v1-map.md",
    ]),
]

TRACKS = {
    "G": ("Ground", "#3b82f6"),
    "S": ("Shell", "#10b981"),
    "C": ("Canvas", "#8b5cf6"),
    "R": ("Runtime", "#f59e0b"),
    "N": ("Nodes", "#0ea5e9"),
    "O": ("Ops", "#f43f5e"),
}
TRACK_ORDER = ["G", "S", "C", "R", "N", "O"]

# Dependency graph — mirrors the Needs field on each unit.
DAG: dict[str, list[str]] = {
    "G1": [], "G2": ["G1"], "G3": ["G2"], "G4": ["G3", "G1"],
    "S1": ["G3"], "S2": ["S1", "G4"],
    "C1": ["S2", "G4"], "C2": ["C1"], "C3": ["C2"],
    "R1": ["G4", "C1"], "R2": ["R1"], "R3": ["R2", "C2"], "R4": ["R2"],
    "N1": ["R1"], "N2": ["N1"], "N3": ["N1"],
    "O1": ["C2", "N2"], "O2": ["R4"], "O3": ["O2"],
}
GATES = {"C1": ("A", "First light"), "N1": ("B", "First run"), "O3": ("C", "Ship")}

# Diagrams injected after a given heading.
INSERT_AFTER = {
    ("00-brief.md", "Domain model"): "domain",
    ("02-map.md", "The three gates"): "gates",
    ("92-appendix-v1-map.md", "The arithmetic"): "shift",
}


# ---------------------------------------------------------------- inline md

def inline(text: str) -> str:
    spans: list[str] = []

    def stash(m: re.Match[str]) -> str:
        spans.append(m.group(1))
        return f"\x00{len(spans) - 1}\x00"

    text = re.sub(r"`([^`]+)`", stash, text)
    text = html.escape(text, quote=False)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"<em>\1</em>", text)
    text = text.replace("★", '<span class="key">★</span>')
    # Cross-references like I3, G4, R2 become chips.
    text = re.sub(r"\b(I[1-8])\b", r'<b class="inv">\1</b>', text)

    def pop(m: re.Match[str]) -> str:
        return f"<code>{html.escape(spans[int(m.group(1))], quote=False)}</code>"

    return re.sub(r"\x00(\d+)\x00", pop, text)


def esc(s: str) -> str:
    return html.escape(s, quote=False)


# ---------------------------------------------------------------- blocks

class Ctx:
    def __init__(self, slug: str) -> None:
        self.slug = slug
        self.n = 0

    def cid(self) -> str:
        self.n += 1
        return f"{self.slug}-c{self.n}"


def blocks(md: str, ctx: Ctx, headings: list | None = None) -> str:
    out: list[str] = []
    lines = md.split("\n")
    i, n = 0, len(lines)

    while i < n:
        line = lines[i]

        if line.startswith("```"):
            lang = line[3:].strip()
            i += 1
            buf: list[str] = []
            while i < n and not lines[i].startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            if lang == "mermaid":
                out.append(svg_dag())
            else:
                cid = ctx.cid()
                out.append(
                    f'<figure class="code" id="{cid}">'
                    f'<figcaption><span>{esc(lang or "text")}</span>'
                    f'<button class="copy" data-t="{cid}" type="button">Copy</button>'
                    f"</figcaption><pre><code>{esc(chr(10).join(buf))}</code></pre></figure>"
                )
            continue

        m = re.match(r"^(#{2,4})\s+(.*)$", line)
        if m:
            lvl, title = len(m.group(1)), m.group(2).strip()
            plain = re.sub(r"[`*]", "", title)
            if lvl == 2:
                a = slugify(ctx.slug, plain)
                if headings is not None:
                    headings.append((a, plain))
                out.append(f'<h2 id="{a}">{inline(title)}</h2>')
                key = (ctx.slug + ".md", plain)
                if key in INSERT_AFTER:
                    out.append(DIAGRAMS[INSERT_AFTER[key]]())
            elif lvl == 3:
                out.append(f"<h3>{inline(title)}</h3>")
            else:
                out.append(f"<h4>{inline(title)}</h4>")
            i += 1
            continue

        if re.match(r"^#\s+", line):
            i += 1
            continue

        if re.match(r"^---+\s*$", line):
            out.append("<hr>")
            i += 1
            continue

        if line.strip().startswith("|") and i + 1 < n and re.match(
            r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]
        ):
            def cells(r: str) -> list[str]:
                return [c.strip() for c in r.strip().strip("|").split("|")]

            head = cells(line)
            i += 2
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append(cells(lines[i]))
                i += 1
            th = "".join(f"<th>{inline(c)}</th>" for c in head)
            tb = "".join(
                "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>"
                for r in rows
            )
            out.append(
                f'<div class="scroll"><table><thead><tr>{th}</tr></thead>'
                f"<tbody>{tb}</tbody></table></div>"
            )
            continue

        if line.startswith(">"):
            buf = []
            while i < n and lines[i].startswith(">"):
                buf.append(lines[i][1:].lstrip())
                i += 1
            out.append(f'<aside class="note">{blocks(chr(10).join(buf), ctx)}</aside>')
            continue

        if re.match(r"^\s*[-*]\s+", line) or re.match(r"^\s*\d+\.\s+", line):
            ordered = bool(re.match(r"^\s*\d+\.\s+", line))
            items: list[str] = []
            while i < n and (
                re.match(r"^\s*[-*]\s+", lines[i])
                or re.match(r"^\s*\d+\.\s+", lines[i])
                or (
                    lines[i].startswith("  ")
                    and lines[i].strip()
                    and not lines[i].lstrip().startswith("```")
                    and items
                )
            ):
                if re.match(r"^\s*([-*]|\d+\.)\s+", lines[i]):
                    items.append(re.sub(r"^\s*([-*]|\d+\.)\s+", "", lines[i]))
                else:
                    items[-1] += " " + lines[i].strip()
                i += 1
            tag = "ol" if ordered else "ul"
            out.append(
                f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>"
            )
            continue

        if not line.strip():
            i += 1
            continue

        buf = []
        while i < n and lines[i].strip() and not re.match(
            r"^(#{1,4}\s|```|>|\||\s*[-*]\s|\s*\d+\.\s|---+\s*$)", lines[i]
        ):
            buf.append(lines[i])
            i += 1
        out.append(f"<p>{inline(' '.join(buf))}</p>")

    return "\n".join(out)


def slugify(slug: str, title: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return f"{slug}--{base}"[:70]


# ---------------------------------------------------------------- units

def parse_units(md: str, slug: str) -> tuple[str, list[dict]]:
    """Split a track file into an intro and a list of unit dicts."""
    parts = re.split(r"^## ", md, flags=re.M)
    intro_raw = re.sub(r"^# .*$", "", parts[0], flags=re.M).strip()
    units: list[dict] = []

    for chunk in parts[1:]:
        head, _, body = chunk.partition("\n")
        m = re.match(r"^([A-Z]\d)\s*·\s*(.+)$", head.strip())
        if not m:
            continue
        uid, title = m.group(1), m.group(2).strip()
        keystone = "★" in title
        title = title.replace("★", "").replace("keystone", "").strip(" ·—-")

        meta_txt = ""
        rest_lines: list[str] = []
        for ln in body.split("\n"):
            if ln.startswith("**Needs**") or ln.startswith("**Skills**"):
                meta_txt += " " + ln
            else:
                rest_lines.append(ln)
        rest = "\n".join(rest_lines).strip()

        def grab(pat: str) -> str:
            g = re.search(pat, meta_txt)
            return g.group(1).strip() if g else ""

        needs_raw = grab(r"\*\*Needs\*\*\s*—\s*([^·]*)")
        needs = re.findall(r"[A-Z]\d", needs_raw)
        skills_raw = grab(r"\*\*Skills\*\*\s*—\s*(.*)$")
        skills = re.findall(r"`([^`]+)`", skills_raw)

        sections: list[tuple[str, str]] = []
        for sm in re.finditer(r"^### (.+)$", rest, flags=re.M):
            name = sm.group(1).strip()
            start = sm.end()
            nxt = re.search(r"^### ", rest[start:], flags=re.M)
            sections.append((name, rest[start:start + nxt.start()] if nxt else rest[start:]))

        units.append({
            "id": uid,
            "track": uid[0],
            "title": title,
            "keystone": keystone,
            "needs": needs,
            "needs_label": "—" if not needs else ", ".join(needs),
            "mode": grab(r"\*\*Mode\*\*\s*`?([^·*`]+)`?"),
            "effort": grab(r"\*\*Effort\*\*\s*`([a-z]+)`"),
            "parallel": "parallel-safe" in meta_txt,
            "skills": skills,
            "sections": sections,
        })
    return intro_raw, units


SECTION_CLASS = {
    "Intent": "s-intent",
    "Constraints": "s-constraints",
    "Non-goals": "s-nongoals",
    "Done when": "s-done",
    "Watch for": "s-watch",
}


def render_unit(u: dict) -> str:
    ctx = Ctx(f"u{u['id'].lower()}")
    name, colour = TRACKS[u["track"]]
    chips = "".join(
        f'<a class="chip dep" href="#unit-{d}">{d}</a>' for d in u["needs"]
    ) or '<span class="chip muted">none</span>'
    skills = "".join(f'<span class="chip sk">{esc(s)}</span>' for s in u["skills"]) \
        or '<span class="chip muted">none</span>'
    mode = esc(u["mode"] or "direct")
    eff = esc(u["effort"] or "high")

    body = []
    for sec, txt in u["sections"]:
        cls = SECTION_CLASS.get(sec, "s-plain")
        body.append(
            f'<section class="{cls}"><h4>{esc(sec)}</h4>{blocks(txt, ctx)}</section>'
        )

    gate = ""
    if u["id"] in GATES:
        g, gl = GATES[u["id"]]
        gate = f'<span class="gatetag">Gate {g} · {esc(gl)}</span>'

    return f"""<article class="unit" id="unit-{u['id']}" data-track="{u['track']}"
 data-effort="{eff}" data-mode="{mode.split()[0]}" style="--tc:{colour}">
<header class="uhead">
  <button class="state" type="button" data-unit="{u['id']}" aria-label="Cycle status for {u['id']}"><i></i></button>
  <span class="uid">{u['id']}</span>
  <h3>{esc(u['title'])}{' <span class="key">★ keystone</span>' if u['keystone'] else ''}</h3>
  {gate}
</header>
<div class="umeta">
  <span class="pair"><i class="ml">Track</i><span class="tk">{esc(name)}</span></span>
  <span class="pair"><i class="ml">Needs</i>{chips}</span>
  <span class="pair"><i class="ml">Mode</i><span class="chip mo">{mode}</span></span>
  <span class="pair"><i class="ml">Effort</i><span class="chip ef ef-{eff}">{eff}</span></span>
  {'<span class="pair"><i class="ml">Runs</i><span class="chip par">parallel-safe</span></span>' if u['parallel'] else ''}
  <span class="pair"><i class="ml">Skills</i>{skills}</span>
</div>
<div class="ubody">{''.join(body)}</div>
</article>"""


# ---------------------------------------------------------------- diagrams

def layers() -> list[list[str]]:
    depth: dict[str, int] = {}

    def d(u: str) -> int:
        if u not in depth:
            depth[u] = 1 + max((d(p) for p in DAG[u]), default=-1)
        return depth[u]

    for u in DAG:
        d(u)
    out: list[list[str]] = [[] for _ in range(max(depth.values()) + 1)]
    for u, k in depth.items():
        out[k].append(u)
    for col in out:
        col.sort(key=lambda u: (TRACK_ORDER.index(u[0]), u))
    return out


def svg_dag() -> str:
    cols = layers()
    CW, NW, NH, RH, PAD = 88, 74, 34, 48, 24
    # Extra right margin so the last gate's label is not clipped by the viewBox.
    W = PAD * 2 + (len(cols) - 1) * CW + NW + 34
    tallest = max(len(c) for c in cols)
    H = PAD * 2 + tallest * RH + 34
    mid = PAD + 24 + (tallest * RH) / 2

    pos: dict[str, tuple[float, float]] = {}
    for ci, col in enumerate(cols):
        x = PAD + ci * CW
        top = mid - (len(col) * RH) / 2
        for ri, u in enumerate(col):
            pos[u] = (x, top + ri * RH)

    edges = []
    for u, deps in DAG.items():
        for p in deps:
            x1, y1 = pos[p][0] + NW, pos[p][1] + NH / 2
            x2, y2 = pos[u][0], pos[u][1] + NH / 2
            c = max(24, (x2 - x1) * 0.45)
            edges.append(
                f'<path class="e" data-a="{p}" data-b="{u}" '
                f'd="M{x1:.0f} {y1:.0f} C{x1 + c:.0f} {y1:.0f} {x2 - c:.0f} {y2:.0f} {x2:.0f} {y2:.0f}"/>'
            )

    gates = []
    for u, (g, label) in GATES.items():
        gx = pos[u][0] + NW + (CW - NW) / 2
        gates.append(
            f'<g class="gate"><line x1="{gx:.0f}" y1="{PAD + 14:.0f}" x2="{gx:.0f}" y2="{H - 26:.0f}"/>'
            f'<text x="{gx:.0f}" y="{PAD + 6:.0f}" text-anchor="middle">GATE {g}</text>'
            f'<text class="gl" x="{gx:.0f}" y="{H - 12:.0f}" text-anchor="middle">{esc(label)}</text></g>'
        )

    nodes = []
    for u, (x, y) in pos.items():
        colour = TRACKS[u[0]][1]
        nodes.append(
            f'<g class="n" data-u="{u}" transform="translate({x:.0f},{y:.0f})" style="--tc:{colour}">'
            f'<a href="#unit-{u}">'
            f'<rect width="{NW}" height="{NH}" rx="4"/>'
            f'<rect class="bar" width="3" height="{NH}" rx="1.5"/>'
            f'<text x="12" y="{NH / 2 + 4:.0f}">{u}</text></a></g>'
        )

    legend = " ".join(
        f'<span style="--tc:{c}"><i></i>{n}</span>' for _, (n, c) in
        sorted(TRACKS.items(), key=lambda kv: TRACK_ORDER.index(kv[0]))
    )

    return f"""<figure class="dia dag">
<div class="scroll"><svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img"
 aria-label="Dependency graph of the 19 units">
<g class="edges">{''.join(edges)}</g>{''.join(gates)}<g class="nodes">{''.join(nodes)}</g>
</svg></div>
<figcaption><span class="lg">{legend}</span>
<span class="hint">Hover a unit to trace its dependencies · click to open it</span></figcaption>
</figure>"""


def svg_gates() -> str:
    items = [
        ("A", "First light", "after C1",
         "Create a workflow, open it, see a Start node that survives a reload.",
         "Tenancy, persistence, routing and the registry are all correct."),
        ("B", "First run", "after R2 + N1",
         "Draw start → open-url, hit Run. The node spins, then settles. A bad URL paints red.",
         "The vertical slice. Everything after this is additive."),
        ("C", "Ship", "after O3",
         "The full Definition of Done, on the deployed instance.",
         "Web app and Trigger.dev task deployed against the same schema."),
    ]
    cards = "".join(
        f'<li><span class="g">Gate {g}</span><h4>{esc(t)}</h4>'
        f'<span class="when">{esc(w)}</span>'
        f'<p class="obs">{esc(o)}</p><p class="means">{esc(m)}</p></li>'
        for g, t, w, o, m in items
    )
    return f'<figure class="dia gates"><ol>{cards}</ol></figure>'


def svg_domain() -> str:
    return """<figure class="dia domain">
<div class="scroll"><svg viewBox="0 0 760 250" width="760" height="250" role="img"
 aria-label="Domain model: organization owns workflows, whose graph is registry-driven">
<defs><marker id="ar" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7"
 orient="auto"><path d="M0 0 L8 4 L0 8 z"/></marker></defs>
<g class="ln">
<path d="M118 46 L188 46" marker-end="url(#ar)"/>
<path d="M300 46 L370 46" marker-end="url(#ar)"/>
<path d="M430 66 L430 108" marker-end="url(#ar)"/>
<path d="M430 168 L430 206" marker-end="url(#ar)"/>
<path d="M512 130 L596 130" marker-end="url(#ar)"/>
<path d="M660 152 L660 196 L512 196" marker-end="url(#ar)"/>
<path d="M240 66 L240 130 L348 130" marker-end="url(#ar)"/>
</g>
<g class="bx">
<g transform="translate(20,28)" style="--tc:#3b82f6"><rect width="98" height="36" rx="4"/>
<text x="49" y="23">Organization</text></g>
<g transform="translate(190,28)" style="--tc:#10b981"><rect width="110" height="36" rx="4"/>
<text x="55" y="23">Workflow row</text></g>
<g transform="translate(372,28)" style="--tc:#8b5cf6"><rect width="116" height="36" rx="4"/>
<text x="58" y="23">graph jsonb</text></g>
<g transform="translate(350,110)" style="--tc:#8b5cf6"><rect width="162" height="58" rx="4"/>
<text x="81" y="25">StepNode + Edge</text>
<text class="sm" x="81" y="44">React Flow's own types</text></g>
<g transform="translate(350,206)" style="--tc:#f59e0b"><rect width="162" height="36" rx="4"/>
<text x="81" y="23">Run → RunStep[]</text></g>
<g transform="translate(596,108)" style="--tc:#0ea5e9"><rect width="128" height="44" rx="4"/>
<text x="64" y="20">node-registry</text>
<text class="sm" x="64" y="36">the only manifest</text></g>
<g transform="translate(596,178)" style="--tc:#f43f5e"><rect width="128" height="36" rx="4"/>
<text x="64" y="23">executors</text></g>
</g>
<g class="lb">
<text x="153" y="40" text-anchor="middle">owns</text>
<text x="335" y="40" text-anchor="middle">holds</text>
<text x="440" y="92" text-anchor="middle">is</text>
<text x="556" y="122" text-anchor="middle">type keys into</text>
<text x="440" y="192" text-anchor="middle">produces</text>
</g></svg></div>
<figcaption><span class="hint">Storage format equals render format — no adapter between
the canvas and the row. <b class="inv">I1</b> keeps the registry the single description of a node
type; <b class="inv">I2</b> makes a missing executor a compile error.</span></figcaption>
</figure>"""


def svg_shift() -> str:
    rows = [
        ("Node convention documented", 73, 21, "ch 19 of 26", "G4 — unit 4 of 19"),
        ("First real execution", 58, 47, "ch 15 of 26", "Gate B — unit 9 of 19"),
        ("Work that is pure setup", 46, 32, "12 of 26 chapters", "6 of 19 units"),
    ]
    out = []
    for label, a, b, al, bl in rows:
        out.append(
            f'<li><span class="lb">{esc(label)}</span>'
            f'<span class="track"><i class="old" style="width:{a}%"></i>'
            f'<i class="new" style="width:{b}%"></i></span>'
            f'<span class="vals"><b class="o">{a}%</b> <span>{esc(al)}</span>'
            f'<b class="n">{b}%</b> <span>{esc(bl)}</span></span></li>'
        )
    return (
        '<figure class="dia shift"><ol>' + "".join(out) + "</ol>"
        '<figcaption><span class="k"><i class="o"></i>Old playbook</span>'
        '<span class="k"><i class="n"></i>This guide</span>'
        '<span class="hint">Lower is earlier in the build — earlier is better for all three.</span>'
        "</figcaption></figure>"
    )


DIAGRAMS = {"gates": svg_gates, "domain": svg_domain, "shift": svg_shift}


# ---------------------------------------------------------------- css

CSS = r"""
*,*::before,*::after{box-sizing:border-box;min-width:0}
:root{
  --bg:#fafafa; --panel:#fff; --sunk:#f2f3f4; --ink:#16181a; --dim:#5f656a;
  --faint:#8b9196; --line:#e2e5e7; --line2:#eceeef;
  --ok:#0f9d63; --warn:#c9860a; --stop:#e11d48; --link:#1a1c1e;
  --shadow:0 1px 2px rgba(16,20,24,.05),0 8px 24px -12px rgba(16,20,24,.14);
  --r:4px;
  --f-display:"Iowan Old Style","Palatino Linotype",Palatino,"Book Antiqua",Georgia,ui-serif,serif;
  --f-text:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  --f-mono:ui-monospace,SFMono-Regular,"SF Mono",Menlo,Consolas,"Liberation Mono",monospace;
}
@media (prefers-color-scheme:dark){:root{
  --bg:#0d0f11; --panel:#15181b; --sunk:#101315; --ink:#e8eaec; --dim:#98a0a6;
  --faint:#6d757b; --line:#24282c; --line2:#1c2023;
  --ok:#34d399; --warn:#fbbf24; --stop:#fb7185; --link:#e8eaec;
  --shadow:0 1px 2px rgba(0,0,0,.4),0 10px 30px -14px rgba(0,0,0,.7);
}}
:root[data-theme=dark]{
  --bg:#0d0f11; --panel:#15181b; --sunk:#101315; --ink:#e8eaec; --dim:#98a0a6;
  --faint:#6d757b; --line:#24282c; --line2:#1c2023;
  --ok:#34d399; --warn:#fbbf24; --stop:#fb7185; --link:#e8eaec;
  --shadow:0 1px 2px rgba(0,0,0,.4),0 10px 30px -14px rgba(0,0,0,.7);
}
:root[data-theme=light]{
  --bg:#fafafa; --panel:#fff; --sunk:#f2f3f4; --ink:#16181a; --dim:#5f656a;
  --faint:#8b9196; --line:#e2e5e7; --line2:#eceeef;
  --ok:#0f9d63; --warn:#c9860a; --stop:#e11d48; --link:#1a1c1e;
  --shadow:0 1px 2px rgba(16,20,24,.05),0 8px 24px -12px rgba(16,20,24,.14);
}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}
  *,*::before,*::after{animation-duration:.01ms!important;transition-duration:.01ms!important}}
body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--f-text);
  font-size:16px;line-height:1.7;-webkit-font-smoothing:antialiased}
a{color:var(--link);text-decoration:none;border-bottom:1px solid var(--line);
  transition:border-color .15s}
a:hover{border-bottom-color:currentColor}
:focus-visible{outline:2px solid var(--ok);outline-offset:2px;border-radius:2px}
code{font-family:var(--f-mono);font-size:.855em;background:var(--sunk);
  border:1px solid var(--line2);padding:.06em .34em;border-radius:3px;
  word-break:break-word}
b.inv{font-family:var(--f-mono);font-size:.82em;font-weight:600;color:var(--ok);
  border:1px solid color-mix(in srgb,var(--ok) 40%,transparent);
  border-radius:3px;padding:.02em .3em;white-space:nowrap}
.key{color:var(--warn);font-family:var(--f-mono);font-size:.7em;
  letter-spacing:.08em;text-transform:uppercase;font-weight:600}

/* ---------- shell ---------- */
.app{display:grid;grid-template-columns:248px minmax(0,1fr);min-height:100vh}
.rail{position:sticky;top:0;height:100vh;display:flex;flex-direction:column;
  border-right:1px solid var(--line);background:var(--panel)}
.brand{padding:20px 18px 14px;border-bottom:1px solid var(--line)}
.brand b{display:block;font-family:var(--f-display);font-size:17px;font-weight:600;
  letter-spacing:-.01em;line-height:1.25}
.brand span{display:block;font-family:var(--f-mono);font-size:10px;letter-spacing:.14em;
  text-transform:uppercase;color:var(--faint);margin-top:5px}
.views{display:flex;flex-direction:column;padding:10px;gap:1px;border-bottom:1px solid var(--line)}
.views button{display:flex;align-items:center;justify-content:space-between;gap:8px;
  font-family:var(--f-mono);font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;
  padding:7px 10px;border:0;border-radius:var(--r);background:transparent;color:var(--dim);
  cursor:pointer;text-align:left;transition:background .15s,color .15s}
.views button:hover{background:var(--sunk);color:var(--ink)}
.views button[aria-selected=true]{background:var(--ink);color:var(--panel)}
.views button em{font-style:normal;font-size:10px;opacity:.6;font-variant-numeric:tabular-nums}
.toc{flex:1;overflow-y:auto;padding:12px 10px 28px}
.toc a{display:block;font-size:12.5px;line-height:1.45;color:var(--dim);padding:5px 10px;
  border:0;border-left:1px solid var(--line);border-radius:0}
.toc a:hover{color:var(--ink);border-left-color:var(--ink);background:var(--sunk)}
.toc a.on{color:var(--ink);border-left:2px solid var(--ok);font-weight:500}
.toc .grp{font-family:var(--f-mono);font-size:9.5px;letter-spacing:.16em;text-transform:uppercase;
  color:var(--faint);padding:14px 10px 5px}
.toc a.u{font-family:var(--f-mono);font-size:11.5px;display:flex;gap:8px;align-items:baseline}
.toc a.u i{font-style:normal;color:var(--tc,var(--faint));font-weight:700;width:20px}
.toc a.u.done{opacity:.5}
.prog{padding:12px 16px;border-top:1px solid var(--line);font-family:var(--f-mono);font-size:10.5px;
  letter-spacing:.1em;text-transform:uppercase;color:var(--faint);
  display:flex;align-items:center;gap:10px}
.prog .bar{flex:1;height:3px;background:var(--sunk);border-radius:2px;overflow:hidden}
.prog .bar i{display:block;height:100%;background:var(--ok);width:0;transition:width .3s}
.prog b{color:var(--ink);font-variant-numeric:tabular-nums}
.prog button{margin-left:auto;border:0;background:none;color:var(--faint);cursor:pointer;
  font:inherit;letter-spacing:inherit;text-transform:inherit;padding:0}
.prog button:hover{color:var(--stop)}

main{min-width:0}
.bar-top{position:sticky;top:0;z-index:20;display:flex;align-items:center;gap:14px;
  padding:12px 32px;background:color-mix(in srgb,var(--bg) 88%,transparent);
  backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
.bar-top h1{font-family:var(--f-display);font-size:19px;font-weight:600;margin:0;
  letter-spacing:-.01em;flex:1}
.search{position:relative;display:flex;align-items:center}
.search input{font:inherit;font-size:13px;font-family:var(--f-mono);width:230px;
  padding:6px 10px 6px 30px;border:1px solid var(--line);border-radius:var(--r);
  background:var(--panel);color:var(--ink)}
.search input::placeholder{color:var(--faint)}
.search svg{position:absolute;left:9px;width:13px;height:13px;stroke:var(--faint);fill:none;
  stroke-width:2}
.tgl{border:1px solid var(--line);background:var(--panel);color:var(--dim);cursor:pointer;
  width:32px;height:31px;border-radius:var(--r);display:grid;place-items:center}
.tgl:hover{color:var(--ink)}
.tgl svg{width:15px;height:15px;stroke:currentColor;fill:none;stroke-width:1.8}
.tgl .sun{display:none}
:root[data-theme=dark] .tgl .sun{display:block}
:root[data-theme=dark] .tgl .moon{display:none}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]) .tgl .sun{display:block}
  :root:not([data-theme=light]) .tgl .moon{display:none}}

.view{display:none;padding:8px 32px 120px}
.view.on{display:block}
/* Prose stays at a readable measure; diagrams, tables and code break out wider. */
.doc{max-width:1080px}
.doc>p,.doc>ul,.doc>ol,.doc>h2,.doc>h3,.doc>h4,.doc>.note{max-width:72ch}
.doc.wide{max-width:none}
.doc.wide>*{max-width:none}

/* ---------- typography ---------- */
h2{font-family:var(--f-display);font-size:26px;font-weight:600;letter-spacing:-.015em;
  line-height:1.25;margin:52px 0 12px;text-wrap:balance;scroll-margin-top:70px}
h2:first-of-type{margin-top:26px}
h3{font-family:var(--f-mono);font-size:11px;letter-spacing:.16em;text-transform:uppercase;
  color:var(--faint);font-weight:600;margin:30px 0 6px}
h4{font-size:15.5px;font-weight:650;margin:20px 0 4px}
p{margin:12px 0}
hr{border:0;border-top:1px solid var(--line);margin:40px 0}
ul,ol{margin:12px 0;padding-left:20px}
li{margin:6px 0}
li::marker{color:var(--faint)}
li>ul,li>ol{margin:6px 0}
strong{font-weight:650}
.note{margin:20px 0;padding:2px 0 2px 18px;border-left:2px solid var(--warn)}
.note p{color:var(--dim);margin:8px 0}
.note p:first-child{margin-top:0}
.note p:last-child{margin-bottom:0}

/* ---------- code ---------- */
figure.code{margin:18px 0;border:1px solid var(--line);border-radius:var(--r);
  background:var(--panel);overflow:hidden}
figure.code figcaption{display:flex;align-items:center;justify-content:space-between;
  padding:6px 10px 6px 12px;border-bottom:1px solid var(--line);background:var(--sunk)}
figure.code figcaption span{font-family:var(--f-mono);font-size:9.5px;letter-spacing:.16em;
  text-transform:uppercase;color:var(--faint)}
figure.code pre{margin:0;padding:14px;overflow-x:auto}
figure.code code{background:none;border:0;padding:0;font-size:12.5px;line-height:1.7;
  white-space:pre;color:var(--ink)}
button.copy{font-family:var(--f-mono);font-size:10px;letter-spacing:.12em;text-transform:uppercase;
  padding:3px 9px;border:1px solid var(--line);border-radius:3px;background:var(--panel);
  color:var(--dim);cursor:pointer}
button.copy:hover{color:var(--ink);border-color:var(--faint)}
button.copy.ok{color:var(--ok);border-color:var(--ok)}

/* ---------- tables ---------- */
.scroll{overflow-x:auto;max-width:100%}
table{width:100%;border-collapse:collapse;font-size:13.5px;margin:18px 0;
  border:1px solid var(--line);border-radius:var(--r)}
thead tr{background:var(--sunk)}
th{text-align:left;padding:8px 12px;font-family:var(--f-mono);font-size:9.5px;
  letter-spacing:.14em;text-transform:uppercase;color:var(--faint);font-weight:600;
  border-bottom:1px solid var(--line);white-space:nowrap}
td{padding:9px 12px;border-bottom:1px solid var(--line2);vertical-align:top;color:var(--dim);
  line-height:1.6}
tbody tr:last-child td{border-bottom:0}
td:first-child{color:var(--ink)}
td code,th code{font-size:11.5px}

/* ---------- unit cards ---------- */
.filters{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:18px 0 8px;
  padding-bottom:16px;border-bottom:1px solid var(--line)}
.filters .fl{font-family:var(--f-mono);font-size:9.5px;letter-spacing:.16em;
  text-transform:uppercase;color:var(--faint);margin-right:2px}
.filters button{font-family:var(--f-mono);font-size:11px;padding:4px 10px;border-radius:99px;
  border:1px solid var(--line);background:var(--panel);color:var(--dim);cursor:pointer;
  display:inline-flex;align-items:center;gap:6px}
.filters button i{width:7px;height:7px;border-radius:2px;background:var(--tc,var(--faint));
  display:block}
.filters button:hover{color:var(--ink)}
.filters button[aria-pressed=true]{background:var(--ink);color:var(--panel);border-color:var(--ink)}
.filters .count{margin-left:auto;font-family:var(--f-mono);font-size:11px;color:var(--faint);
  font-variant-numeric:tabular-nums}

.trackhead{display:flex;align-items:baseline;gap:12px;margin:44px 0 2px}
.trackhead h2{margin:0;font-size:22px}
.trackhead .rule{flex:1;height:1px;background:var(--line)}
.trackintro{color:var(--dim);max-width:72ch}

.unit{border:1px solid var(--line);border-radius:var(--r);background:var(--panel);
  margin:18px 0;overflow:hidden;box-shadow:var(--shadow);scroll-margin-top:70px}
.unit[hidden]{display:none}
.uhead{display:flex;align-items:center;gap:12px;padding:14px 18px;
  border-bottom:1px solid var(--line);border-left:3px solid var(--tc)}
.uhead h3{font-family:var(--f-text);font-size:16.5px;font-weight:650;color:var(--ink);
  margin:0;letter-spacing:0;text-transform:none;flex:1}
.uid{font-family:var(--f-mono);font-size:12px;font-weight:700;color:var(--tc);
  letter-spacing:.04em}
.gatetag{font-family:var(--f-mono);font-size:9.5px;letter-spacing:.12em;text-transform:uppercase;
  color:var(--ok);border:1px solid color-mix(in srgb,var(--ok) 40%,transparent);
  padding:3px 8px;border-radius:99px;white-space:nowrap}
.state{width:20px;height:20px;flex:none;border-radius:50%;border:1.5px solid var(--line);
  background:var(--panel);cursor:pointer;display:grid;place-items:center;padding:0}
.state i{width:8px;height:8px;border-radius:50%;background:var(--line);display:block;
  transition:background .2s}
.unit[data-state=running] .state{border-color:#3b82f6}
.unit[data-state=running] .state i{background:#3b82f6;animation:pulse 1.4s ease-in-out infinite}
.unit[data-state=done] .state{border-color:var(--ok);background:var(--ok)}
.unit[data-state=done] .state i{background:var(--panel)}
.unit[data-state=done] .uhead h3{opacity:.55}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.35}}

.umeta{display:flex;flex-wrap:wrap;align-items:center;gap:8px 20px;
  padding:11px 18px;background:var(--sunk);border-bottom:1px solid var(--line);
  font-size:12.5px}
.umeta .pair{display:inline-flex;align-items:center;gap:7px;min-width:0}
.umeta .ml{font-family:var(--f-mono);font-size:9.5px;letter-spacing:.14em;text-transform:uppercase;
  color:var(--faint);font-style:normal;white-space:nowrap}
.umeta .chip{margin-right:0}
.umeta .pair>.chip+.chip,.umeta .pair>a+a{margin-left:4px}
.umeta .tk{font-family:var(--f-mono);font-size:11.5px;color:var(--tc);font-weight:600}
.chip{display:inline-block;font-family:var(--f-mono);font-size:11px;padding:1px 7px;
  border:1px solid var(--line);border-radius:3px;margin-right:5px;color:var(--dim);
  background:var(--panel)}
a.chip.dep{color:var(--ink);border-bottom:1px solid var(--line)}
a.chip.dep:hover{border-color:var(--ink)}
.chip.muted{color:var(--faint);border-style:dashed}
.chip.ef-xhigh{color:var(--stop);border-color:color-mix(in srgb,var(--stop) 45%,transparent)}
.chip.ef-high{color:var(--warn);border-color:color-mix(in srgb,var(--warn) 45%,transparent)}
.chip.ef-medium{color:var(--dim)}
.chip.par{color:var(--ok);border-color:color-mix(in srgb,var(--ok) 45%,transparent)}

.ubody{padding:4px 18px 20px}
.ubody section{padding:14px 0;border-bottom:1px solid var(--line2)}
.ubody section:last-child{border-bottom:0;padding-bottom:2px}
.ubody h4{font-family:var(--f-mono);font-size:9.5px;letter-spacing:.16em;text-transform:uppercase;
  color:var(--faint);margin:0 0 6px;font-weight:600}
.ubody p{margin:8px 0}
.ubody>section>p:first-of-type{margin-top:0}
.s-intent>p{font-size:17px;line-height:1.65;color:var(--ink)}
.s-nongoals{color:var(--dim)}
.s-nongoals p{color:var(--dim);font-size:14.5px}
.s-done,.s-watch{border-radius:var(--r);padding:14px 16px;margin:14px 0;border-bottom:0}
.s-done{background:color-mix(in srgb,var(--ok) 7%,transparent);
  border:1px solid color-mix(in srgb,var(--ok) 26%,transparent)}
.s-done h4{color:var(--ok)}
.s-watch{background:color-mix(in srgb,var(--warn) 7%,transparent);
  border:1px solid color-mix(in srgb,var(--warn) 26%,transparent)}
.s-watch h4{color:var(--warn)}
.ubody section:last-child{border-bottom:0}

/* ---------- diagrams ---------- */
.dia{margin:24px 0}
.dia figcaption{display:flex;flex-wrap:wrap;gap:8px 18px;align-items:center;margin-top:10px;
  font-size:12.5px;color:var(--dim)}
.dia .hint{font-family:var(--f-mono);font-size:11px;color:var(--faint)}
.dag{border:1px solid var(--line);border-radius:var(--r);background:var(--panel);padding:14px}
.dag svg{display:block}
.dag .e{fill:none;stroke:var(--line);stroke-width:1.2;transition:stroke .15s,stroke-width .15s}
.dag .n rect{fill:var(--sunk);stroke:var(--line);stroke-width:1;transition:stroke .15s,fill .15s}
.dag .n rect.bar{fill:var(--tc);stroke:none}
.dag .n text{font-family:var(--f-mono);font-size:12px;font-weight:600;fill:var(--ink)}
.dag .n a{cursor:pointer}
.dag .gate line{stroke:var(--line);stroke-width:1;stroke-dasharray:2 4}
.dag .gate text{font-family:var(--f-mono);font-size:8.5px;letter-spacing:.14em;fill:var(--faint)}
.dag .gate .gl{font-size:9px;letter-spacing:.04em;fill:var(--dim)}
.dag.lit .e{stroke:var(--line2)}
.dag.lit .n rect{stroke:var(--line2)}
.dag .n.hot rect{stroke:var(--tc);stroke-width:1.6;fill:var(--panel)}
.dag .n.rel rect{stroke:var(--tc)}
.dag .e.hot{stroke:var(--ink);stroke-width:1.8}
.dag .n.done rect{fill:color-mix(in srgb,var(--ok) 16%,var(--sunk))}
.dag .lg{display:flex;flex-wrap:wrap;gap:12px;font-family:var(--f-mono);font-size:10.5px;
  letter-spacing:.06em;color:var(--dim)}
.dag .lg span{display:inline-flex;align-items:center;gap:5px}
.dag .lg i{width:8px;height:8px;border-radius:2px;background:var(--tc)}

.gates ol{list-style:none;margin:0;padding:0;display:grid;gap:12px;
  grid-template-columns:repeat(auto-fit,minmax(230px,1fr))}
.gates li{border:1px solid var(--line);border-radius:var(--r);padding:16px;background:var(--panel);
  border-top:2px solid var(--ok)}
.gates .g{font-family:var(--f-mono);font-size:9.5px;letter-spacing:.16em;text-transform:uppercase;
  color:var(--ok)}
.gates h4{margin:6px 0 2px;font-size:16px}
.gates .when{font-family:var(--f-mono);font-size:10.5px;color:var(--faint)}
.gates .obs{font-size:14px;margin:10px 0 0;color:var(--ink)}
.gates .means{font-size:13px;color:var(--dim);margin:8px 0 0;padding-top:8px;
  border-top:1px solid var(--line2)}

.domain svg{display:block;margin:0 auto}
.domain .bx rect{fill:var(--sunk);stroke:var(--tc);stroke-width:1.2}
.domain .bx text{font-family:var(--f-mono);font-size:11.5px;fill:var(--ink);text-anchor:middle;
  font-weight:600}
.domain .bx text.sm{font-size:9.5px;fill:var(--faint);font-weight:400}
.domain .ln path{fill:none;stroke:var(--line);stroke-width:1.2}
.domain .ln marker path,.domain marker path{fill:var(--faint);stroke:none}
.domain .lb text{font-family:var(--f-mono);font-size:9px;letter-spacing:.1em;fill:var(--faint);
  text-transform:uppercase}

.shift ol{list-style:none;margin:0;padding:0;display:grid;gap:18px}
.shift li{display:grid;gap:6px}
.shift .lb{font-size:14px;font-weight:600}
.shift .track{position:relative;height:26px;background:var(--sunk);border-radius:3px;
  border:1px solid var(--line);overflow:hidden}
.shift .track i{position:absolute;left:0;height:11px;border-radius:2px}
.shift .track i.old{top:1px;background:color-mix(in srgb,var(--stop) 55%,transparent)}
.shift .track i.new{top:13px;background:var(--ok)}
.shift .vals{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:baseline;
  font-family:var(--f-mono);font-size:11px;color:var(--faint)}
.shift .vals b{font-variant-numeric:tabular-nums}
.shift .vals b.o{color:var(--stop)} .shift .vals b.n{color:var(--ok)}
.shift figcaption .k{display:inline-flex;align-items:center;gap:6px;font-family:var(--f-mono);
  font-size:11px}
.shift figcaption .k i{width:14px;height:6px;border-radius:2px}
.shift figcaption .k i.o{background:color-mix(in srgb,var(--stop) 55%,transparent)}
.shift figcaption .k i.n{background:var(--ok)}

.empty{padding:60px 0;text-align:center;color:var(--faint);font-family:var(--f-mono);
  font-size:12px}

/* ---------- responsive ---------- */
@media (max-width:1000px){
  .app{grid-template-columns:1fr}
  .rail{position:static;height:auto;border-right:0;border-bottom:1px solid var(--line)}
  .toc{max-height:220px}
  .bar-top{padding:10px 18px;flex-wrap:wrap}
  .bar-top h1{width:100%;flex:none}
  .search input{width:100%}
  .search{flex:1}
  .view{padding:8px 18px 90px}
}
@media print{
  .rail,.bar-top,.filters,.state{display:none}
  .view{display:block!important;padding:0}
  .unit{break-inside:avoid;box-shadow:none}
}
"""

# ---------------------------------------------------------------- js

JS = r"""
(function(){
var root=document.documentElement, LS='anbg';
function store(){try{return JSON.parse(localStorage.getItem(LS)||'{}')}catch(e){return {}}}
function save(o){try{localStorage.setItem(LS,JSON.stringify(o))}catch(e){}}
var st=store();

/* theme */
if(st.theme)root.setAttribute('data-theme',st.theme);
document.querySelector('.tgl').addEventListener('click',function(){
  var cur=root.getAttribute('data-theme');
  if(!cur)cur=matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light';
  var next=cur==='dark'?'light':'dark';
  root.setAttribute('data-theme',next); st.theme=next; save(st);
});

/* views */
var views=[].slice.call(document.querySelectorAll('.view'));
var tabs=[].slice.call(document.querySelectorAll('.views button'));
var tocs=[].slice.call(document.querySelectorAll('.toc .tocgrp'));
function show(id,push){
  views.forEach(function(v){v.classList.toggle('on',v.id==='view-'+id)});
  tabs.forEach(function(b){b.setAttribute('aria-selected',b.dataset.view===id)});
  tocs.forEach(function(t){t.hidden=t.dataset.view!==id});
  var t=tabs.filter(function(b){return b.dataset.view===id})[0];
  document.querySelector('.bar-top h1').textContent=t?t.dataset.title:'';
  if(push)history.replaceState(null,'','#'+id);
  st.view=id; save(st);
}
tabs.forEach(function(b){b.addEventListener('click',function(){show(b.dataset.view,true);scrollTo(0,0)})});

/* deep link: a hash pointing at a unit or heading opens its view */
function viewOf(el){var v=el.closest('.view');return v?v.id.replace('view-',''):null}
function goHash(){
  var h=location.hash.slice(1); if(!h)return false;
  var el=document.getElementById(h);
  if(!el){var t=tabs.filter(function(b){return b.dataset.view===h})[0];
    if(t){show(h,false);return true} return false}
  var v=viewOf(el); if(v)show(v,false);
  reveal(el);
  return true;
}
function reveal(el){
  requestAnimationFrame(function(){requestAnimationFrame(function(){
    el.scrollIntoView({block:'start'});
  })});
}
if(!goHash())show(st.view&&document.getElementById('view-'+st.view)?st.view:'start',false);
addEventListener('hashchange',goHash);
addEventListener('load',function(){goHash()});
document.addEventListener('click',function(e){
  var a=e.target.closest('a[href^="#"]'); if(!a)return;
  var id=a.getAttribute('href').slice(1); var el=document.getElementById(id); if(!el)return;
  e.preventDefault(); var v=viewOf(el); if(v)show(v,false);
  history.replaceState(null,'','#'+id);
  reveal(el);
});

/* copy */
document.addEventListener('click',function(e){
  var b=e.target.closest('button.copy'); if(!b)return;
  var txt=document.getElementById(b.dataset.t).querySelector('code').textContent;
  var ok=function(){b.textContent='Copied';b.classList.add('ok');
    setTimeout(function(){b.textContent='Copy';b.classList.remove('ok')},1500)};
  if(navigator.clipboard&&isSecureContext){navigator.clipboard.writeText(txt).then(ok,function(){fb(txt,ok)})}
  else fb(txt,ok);
});
function fb(t,cb){var a=document.createElement('textarea');a.value=t;a.style.position='fixed';
  a.style.opacity=0;document.body.appendChild(a);a.select();
  try{document.execCommand('copy');cb()}catch(e){}document.body.removeChild(a)}

/* unit status: pending -> running -> done */
var STATES=['pending','running','done'];
st.units=st.units||{};
function paint(){
  var done=0,total=0;
  document.querySelectorAll('.unit').forEach(function(u){
    total++;
    var s=st.units[u.id.replace('unit-','')]||'pending';
    u.dataset.state=s; if(s==='done')done++;
  });
  document.querySelectorAll('.toc a.u').forEach(function(a){
    a.classList.toggle('done',st.units[a.dataset.u]==='done')});
  document.querySelectorAll('.dag .n').forEach(function(g){
    g.classList.toggle('done',st.units[g.dataset.u]==='done')});
  var pc=total?Math.round(done/total*100):0;
  document.querySelector('.prog b').textContent=done+'/'+total;
  document.querySelector('.prog .bar i').style.width=pc+'%';
}
document.addEventListener('click',function(e){
  var b=e.target.closest('.state'); if(!b)return;
  var id=b.dataset.unit, cur=st.units[id]||'pending';
  st.units[id]=STATES[(STATES.indexOf(cur)+1)%3]; save(st); paint();
});
document.querySelector('.prog button').addEventListener('click',function(){
  st.units={}; save(st); paint();
});
paint();

/* filters + search */
var q='', tf=new Set();
function apply(){
  var shown=0;
  document.querySelectorAll('.unit').forEach(function(u){
    var okT=!tf.size||tf.has(u.dataset.track);
    var okQ=!q||u.textContent.toLowerCase().indexOf(q)>-1;
    u.hidden=!(okT&&okQ); if(!u.hidden)shown++;
  });
  document.querySelectorAll('.trackgrp').forEach(function(g){
    g.hidden=!g.querySelector('.unit:not([hidden])')});
  var c=document.querySelector('.filters .count');
  if(c)c.textContent=shown+' of 19 units';
  var e=document.querySelector('.empty'); if(e)e.hidden=shown>0;
  document.querySelectorAll('#view-overview .doc>*,#view-protocol .doc>*,#view-reference .doc>*')
    .forEach(function(n){
      if(!q){n.hidden=false;return}
      n.hidden=(n.textContent||'').toLowerCase().indexOf(q)===-1;
    });
}
var inp=document.querySelector('.search input');
inp.addEventListener('input',function(){q=inp.value.trim().toLowerCase();apply()});
addEventListener('keydown',function(e){
  if(e.key==='/'&&document.activeElement!==inp){e.preventDefault();inp.focus()}
  if(e.key==='Escape'&&document.activeElement===inp){inp.value='';q='';apply();inp.blur()}
});
document.querySelectorAll('.filters button[data-track]').forEach(function(b){
  b.addEventListener('click',function(){
    var t=b.dataset.track;
    if(tf.has(t))tf.delete(t); else tf.add(t);
    b.setAttribute('aria-pressed',tf.has(t)); apply();
  });
});

/* dag hover */
var dag=document.querySelector('.dag');
if(dag){
  dag.querySelectorAll('.n').forEach(function(g){
    g.addEventListener('mouseenter',function(){
      var u=g.dataset.u; dag.classList.add('lit'); g.classList.add('hot');
      dag.querySelectorAll('.e').forEach(function(e){
        if(e.dataset.a===u||e.dataset.b===u){e.classList.add('hot');
          var o=e.dataset.a===u?e.dataset.b:e.dataset.a;
          var n=dag.querySelector('.n[data-u="'+o+'"]'); if(n)n.classList.add('rel')}
      });
    });
    g.addEventListener('mouseleave',function(){
      dag.classList.remove('lit');
      dag.querySelectorAll('.hot,.rel').forEach(function(x){x.classList.remove('hot','rel')});
    });
  });
}

/* scrollspy */
var links=[].slice.call(document.querySelectorAll('.toc a[href^="#"]'));
var map={}; links.forEach(function(a){map[a.getAttribute('href').slice(1)]=a});
var io=new IntersectionObserver(function(es){
  es.forEach(function(en){
    var a=map[en.target.id]; if(!a)return;
    if(en.isIntersecting){links.forEach(function(l){l.classList.remove('on')});a.classList.add('on')}
  });
},{rootMargin:'-70px 0px -70% 0px'});
Object.keys(map).forEach(function(id){var el=document.getElementById(id);if(el)io.observe(el)});
})();
"""


# ---------------------------------------------------------------- assemble

def main() -> None:
    view_html: list[str] = []
    toc_html: list[str] = []
    counts: dict[str, int] = {}

    for vid, vlabel, files in VIEWS:
        toc_parts: list[str] = []
        body_parts: list[str] = []
        n_units = 0

        if vid == "units":
            body_parts.append(filters_bar())
            for f in files:
                slug = f[:-3]
                md = (GUIDE / f).read_text(encoding="utf-8")
                intro, units = parse_units(md, slug)
                n_units += len(units)
                tkey = units[0]["track"] if units else "G"
                tname, tcol = TRACKS[tkey]
                ctx = Ctx(slug)
                toc_parts.append(f'<div class="grp">{esc(tname)}</div>')
                cards = []
                for u in units:
                    cards.append(render_unit(u))
                    toc_parts.append(
                        f'<a class="u" href="#unit-{u["id"]}" data-u="{u["id"]}" '
                        f'style="--tc:{tcol}"><i>{u["id"]}</i>{esc(u["title"])}</a>'
                    )
                head = re.search(r"^# (.+)$", md, flags=re.M)
                title = head.group(1) if head else tname
                body_parts.append(
                    f'<div class="trackgrp" data-track="{tkey}" style="--tc:{tcol}">'
                    f'<div class="trackhead"><h2 id="track-{tkey}">{esc(title)}</h2>'
                    f'<span class="rule"></span></div>'
                    f'<div class="trackintro">{blocks(intro, ctx)}</div>'
                    f'{"".join(cards)}</div>'
                )
            body_parts.append('<div class="empty" hidden>No units match that search.</div>')
            inner = f'<div class="doc wide">{"".join(body_parts)}</div>'
        else:
            for f in files:
                slug = f[:-3]
                md = (GUIDE / f).read_text(encoding="utf-8")
                ctx = Ctx(slug)
                heads: list[tuple[str, str]] = []
                rendered = blocks(md, ctx, heads)
                title = re.search(r"^# (.+)$", md, flags=re.M)
                if title:
                    tid = f"{slug}--top"
                    heads.insert(0, (tid, title.group(1)))
                    rendered = f'<h2 id="{tid}">{inline(title.group(1))}</h2>' + rendered
                body_parts.append(rendered)
                for a, t in heads:
                    toc_parts.append(f'<a href="#{a}">{esc(t)}</a>')
            inner = f'<div class="doc">{"".join(body_parts)}</div>'

        counts[vid] = n_units
        view_html.append(f'<section class="view" id="view-{vid}">{inner}</section>')
        toc_html.append(
            f'<div class="tocgrp" data-view="{vid}" hidden>{"".join(toc_parts)}</div>'
        )

    tabs = "".join(
        f'<button data-view="{v}" data-title="{esc(t)}" role="tab" aria-selected="false">'
        f'{esc(t)}{f"<em>{counts[v]}</em>" if counts.get(v) else ""}</button>'
        for v, t, _ in VIEWS
    )

    body = (
        '<div class="app">\n<aside class="rail">\n'
        '<div class="brand"><b>AI-Native Build Guide</b>'
        "<span>19 units · 6 tracks · 3 gates</span></div>\n"
        f'<div class="views" role="tablist">{tabs}</div>\n'
        f'<nav class="toc">{"".join(toc_html)}</nav>\n'
        '<div class="prog">Built <b>0/19</b><span class="bar"><i></i></span>'
        '<button type="button" title="Reset progress">reset</button></div>\n'
        "</aside>\n<main>\n"
        '<div class="bar-top"><h1></h1>'
        '<label class="search"><svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/>'
        '<path d="M20 20l-3.5-3.5"/></svg>'
        '<input type="search" placeholder="Search…  /" aria-label="Search the guide"></label>'
        '<button class="tgl" type="button" aria-label="Toggle colour theme">'
        '<svg class="moon" viewBox="0 0 24 24"><path d="M21 12.8A9 9 0 1111.2 3a7 7 0 009.8 9.8z"/></svg>'
        '<svg class="sun" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/>'
        '<path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4'
        'M19.1 4.9l-1.4 1.4M6.3 17.7l-1.4 1.4"/></svg></button></div>\n'
        f'{"".join(view_html)}\n</main>\n</div>\n'
    )
    title = "AI-Native Build Guide — Workflow Builder"

    page = (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{title}</title>\n<style>{CSS}</style>\n</head>\n<body>\n"
        f"{body}<script>{JS}</script>\n</body>\n</html>\n"
    )
    OUT.write_text(page, encoding="utf-8")
    print(f"units rendered: {counts.get('units')}")
    print(f"wrote {OUT}  ({len(page) / 1024:.0f} KB)")

    frag = f"<title>{title}</title>\n<style>{CSS}</style>\n{body}<script>{JS}</script>\n"
    ART.write_text(frag, encoding="utf-8")
    print(f"wrote {ART}  ({len(frag) / 1024:.0f} KB)")


def filters_bar() -> str:
    btns = "".join(
        f'<button data-track="{k}" style="--tc:{c}" aria-pressed="false" type="button">'
        f"<i></i>{esc(n)}</button>"
        for k in TRACK_ORDER
        for n, c in [TRACKS[k]]
    )
    return (
        '<div class="filters"><span class="fl">Track</span>' + btns +
        '<span class="count">19 of 19 units</span></div>'
    )


if __name__ == "__main__":
    main()
