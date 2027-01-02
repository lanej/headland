"""Publish the same measured relationships and annotated examples to GitHub and Hugo."""
from html import escape
import json
import re

from sage_core import read
from theme_palette_variants import contrast
from theme_semantic_matrix import distance, validate_matrix


def tokens(line, roles):
    cursor = 0
    for match in re.finditer(r"\[([a-z.]+)\|([^\]]+)\]", line):
        if match.start() > cursor:
            yield ["variable", line[cursor:match.start()]]
        role, text = match.groups()
        if "syntax." + role not in roles:
            raise ValueError(f"Unknown syntax role {role}")
        yield [role, text]
        cursor = match.end()
    if cursor < len(line):
        yield ["variable", line[cursor:]]


def score(row, roles):
    span = distance(roles[row["from"]], roles[row["to"]])
    low = row["minimum_oklab"] or 0
    high = 0 if row["kind"] == "alias" else row["maximum_oklab"]
    result = "close" if span < low else "far" if high is not None and span > high else "pass"
    return {"value": f"{span:.4f}", "result": result}


def svg(width, height, content, roles, title):
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'<title>{title}</title>',
        f'<rect width="100%" height="100%" fill="{roles["surface"]}"/>',
        f'<g font-family="monospace" font-size="14" fill="{roles["text"]}">',
        *content, '</g></svg>', '',
    ])


def specimens(group, roles):
    content = []
    width = max(400, 36 + 9 * max(sum(len(text) for _, text in line)
                                for lines in group.values() for line in lines))
    for col, (lang, lines) in enumerate(group.items()):
        x = 16 + col * width
        content.append(f'<text x="{x}" y="28" fill="{roles["accent"]}" font-weight="bold">{lang}</text>')
        for i, line in enumerate(lines):
            spans = []
            for role, text in line:
                style = ' font-style="italic"' if role in ("lifetime", "null") else ""
                ink = roles["syntax." + role]
                spans.append(f'<tspan fill="{ink}"{style}>{escape(text)}</tspan>')
            content.append(f'<text x="{x}" y="{58+i*20}" xml:space="preserve">{"".join(spans)}</text>')
    return svg(width * len(group), 66 + 20 * max(map(len, group.values())), content, roles,
               "Headland syntax in Rust, Go and TypeScript")


def heatmap(rows, labels, roles):
    content = []
    for x, label in zip((18, 446, 610, 768, 926), ["Relationship", "OKLab target", *labels], strict=True):
        content.append(f'<text x="{x}" y="28" font-weight="bold">{label}</text>')
    for i, row in enumerate(rows):
        y = 58 + 26 * i
        for x, key in [(18, "from"), (226, "to")]:
            role = row[key]
            label = role.removeprefix("syntax.")
            content.append(f'<text x="{x}" y="{y}" fill="{roles[role]}">{label}</text>')
        content.append(f'<text x="446" y="{y}">{row["target"]}</text>')
        for j, cell in enumerate(row["scores"]):
            x = 610 + 158 * j
            mark, ink = {"close": ("↓", "status.warning"), "far": ("↑", "syntax.abort"),
                         "pass": ("✓", "status.success")}[cell["result"]]
            content.append(f'<rect x="{x-6}" y="{y-16}" width="148" height="23" fill="{roles[ink]}" opacity=".13"/>')
            content.append(f'<text x="{x}" y="{y}" fill="{roles[ink]}">{mark} {cell["value"]}</text>')
    return svg(1080, 52 + len(rows) * 26, content, roles, "Headland · OKLab distance · ↓ too close / ↑ too far")


def review_exports(source, colors):
    roles, palette = colors["roles"], colors["palette"]
    matrix = validate_matrix(read(source / "semantic-matrix.toml"), roles, palette, "sage")
    cases = {"Lavender": roles,
             "Two blues": roles | {"syntax.boolean.true": palette["blue"], "syntax.boolean.false": palette["blue.variant"]},
             "Fern / Lichen": roles | {"syntax.boolean.true": palette["success"], "syntax.boolean.false": palette["lichen"]}}
    rows = []
    for row in matrix["relations"]:
        if not all(row[k].startswith("syntax.") for k in ("from", "to")):
            continue
        lo, hi = row["minimum_oklab"], row["maximum_oklab"]
        row["target"] = "Same" if lo is None else f"≥ {lo:.3f}" if hi is None else f"{lo:.3f}–{hi:.3f}"
        row["scores"] = [score(row, case) for case in cases.values()]
        rows.append(row)
    rows.sort(key=lambda row: all(cell["result"] == "pass" for cell in row["scores"]))
    samples = json.loads((source / "syntax-samples.json").read_text())
    groups = {key: {lang: [list(tokens(line, roles)) for line in lines] for lang, lines in group.items()}
              for key, group in samples.items()}
    floors = {name: min(contrast(ink, roles[surface]) for role, ink in roles.items() if role.startswith("syntax."))
              for name, surface in zip(("Midnight", "Pine", "Spruce"), ("surface", "surface.raised", "surface.selected"))}
    review = dict(labels=list(cases), rows=rows, samples=groups,
                  contrast={name: f"{ratio:.2f}" for name, ratio in floors.items()})
    return {"syntax-review.json": json.dumps(review, ensure_ascii=False, indent=2) + "\n",
            "syntax-matrix.svg": heatmap(rows, list(cases), roles),
            "syntax-retry.svg": specimens(groups["Retry policy"], roles),
            "syntax-delivery.svg": specimens(groups["Delivery"], roles)}

