"""Static vector plates for the manuscript. All probabilities are exact until layout."""

from fractions import Fraction
from xml.etree import ElementTree as ET

from gnn_models.catalog import json_object
from gnn_models.controlled import ControlledReference, compare_actions

PAPER, INK, MUTE, RULE = "#fcfcfc", "#121212", "#4c4c4c", "#b2b2b2"
TEAL, RUST, BLUE = "#262626", "#646464", "#434343"
GOLD, MINT = "#ffffff", "#a7a7a7"


class Plate:
    """A single fixed drawing area. The paper template supplies page headings."""

    def __init__(self, title, description, dark=False):
        self.root = ET.Element(
            "svg",
            xmlns="http://www.w3.org/2000/svg",
            viewBox="0 0 900 960",
            width="900",
            height="960",
            role="img",
        )
        self.add("title").text = title
        self.add("desc").text = description
        self.add("rect", width=900, height=960, fill=INK if dark else PAPER)

    def add(self, tag, **attrs):
        return ET.SubElement(
            self.root, tag, {k.replace("_", "-"): str(v) for k, v in attrs.items()}
        )

    def text(
        self,
        x,
        y,
        value,
        size=24,
        color=INK,
        anchor="start",
        *,
        bold=False,
        serif=False,
    ):
        self.add(
            "text",
            x=x,
            y=y,
            font_family="serif" if serif else "sans-serif",
            font_size=size,
            fill=color,
            text_anchor=anchor,
            font_weight="bold" if bold else "normal",
        ).text = str(value)

    def line(self, x, y, end_x, end_y, color=RULE, width=2):
        self.add(
            "line", x1=x, y1=y, x2=end_x, y2=end_y, stroke=color, stroke_width=width
        )

    def banner(self, label, right):
        self.text(44, 58, label, 20, TEAL, bold=True)
        self.text(856, 58, right, 20, MUTE, "end")
        self.line(44, 82, 856, 82)

    def serialize(self):
        ET.indent(self.root)
        return ET.tostring(self.root, encoding="unicode") + "\n"


def cover(tie):
    """One highlighted sector in fifteen encodes the exact tie prior."""
    page = Plate(
        "One prior, three ties",
        "One white sector in fifteen marks the common crossing of three comparisons.",
        True,
    )
    page.text(44, 62, "GNN   /   REFERENCE MODELS", 21, MINT, bold=True)
    page.text(856, 62, "PRIOR SENSITIVITY", 21, PAPER, "end")
    page.line(44, 89, 856, 89, "#5c5c5c")
    for radius in (160, 231, 300, 344):
        page.add("circle", cx=450, cy=455, r=radius, fill="none", stroke="#454545")
    for sector in range(tie.denominator):
        color = GOLD if sector < tie.numerator else MINT
        angle = 360 * sector / tie.denominator
        for j in range(11):
            page.add(
                "ellipse",
                cx=450,
                cy=227,
                rx=7 + 4 * j,
                ry=99,
                transform=f"rotate({angle:g} 450 455) rotate({(j - 5) * 2} 450 227)",
                fill="none",
                stroke=color,
                stroke_width=3.5 if sector < tie.numerator else 1.4,
            )
        page.add(
            "circle",
            cx=450,
            cy=111,
            r=10 if sector < tie.numerator else 6,
            fill=color,
            data_sector=sector,
            transform=f"rotate({angle:g} 450 455)",
        )
    page.add("circle", cx=450, cy=455, r=127, fill=INK, stroke=MINT, stroke_width=2)
    page.text(450, 441, "TIE PRIOR", 18, MINT, "middle", bold=True)
    page.text(450, 509, tie, 76, GOLD, "middle", serif=True)
    page.text(450, 859, "One prior, three ties", 49, PAPER, "middle", serif=True)
    page.text(
        450, 911, "Both actions agree for every second reading.", 25, MINT, "middle"
    )
    return page


def census_plate(census, catalog):
    paths = census["paths"]
    selected = {m["upstream_path"]: m["id"] for m in catalog.manifest["models"]}
    if (
        len(paths) != 40
        or len(set(paths)) != 40
        or len(selected) != 3
        or not selected.keys() <= set(paths)
    ):
        raise ValueError("Revisit the census layout for a changed selection")
    page = Plate(
        "Three selected files",
        "Each numbered circle identifies one candidate in census order.",
    )
    page.banner("CORPUS   /   SOURCE FILES", census["revision"][:12])
    page.text(44, 180, f"{len(selected)} of {len(paths)}", 88, TEAL, serif=True)
    page.text(856, 174, f"{len(selected) / len(paths):.1%} included", 33, INK, "end")
    page.text(44, 229, "Candidate files in manifest order, numbered from one", 26)
    for i, path in enumerate(paths):
        x, y = 86 + 81 * (i % 10), 306 + 81 * (i // 10)
        picked = path in selected
        page.add(
            "circle",
            cx=x,
            cy=y,
            r=31,
            fill=TEAL if picked else "#dedede",
            data_path=path,
            data_selected=int(picked),
        )
        page.text(
            x,
            y + 8,
            f"{i + 1:02d}",
            23,
            PAPER if picked else MUTE,
            "middle",
            bold=picked,
        )
    page.line(44, 620, 856, 620)
    for i, (path, model) in enumerate(selected.items()):
        y = 683 + i * 62
        page.text(48, y, paths.index(path) + 1, 28, TEAL, bold=True)
        page.text(127, y, model, 29, INK)
        page.text(852, y, path.split("/")[-2], 24, MUTE, "end")
    page.line(44, 849, 856, 849)
    page.text(
        44, 903, "Purposive selection measures inclusion only.", 28, RUST, serif=True
    )
    return page


def updates(catalog, cases):
    page = Plate(
        "Two numerical updates and a structural check",
        "Each horizontal strip totals one. The bottom row preserves two distinct axes.",
    )
    page.banner("CONDITIONING   /   ONE READING", "State indices start at zero")
    colors = (TEAL, RUST, BLUE, INK)
    for i, (case, name) in enumerate(
        zip(cases[:2], ("Simple MDP", "Bistable"), strict=True)
    ):
        key, result = case["id"], case["result"]
        prior = json_object(catalog.asset(key, "record"))["extraction"]["D_vector"]
        top = 153 + 307 * i
        page.text(44, top, name, 44, INK, serif=True)
        page.text(856, top, f"Observation {result['observation']}", 23, MUTE, "end")
        for j, (label, values) in enumerate(
            (("Prior", prior), ("Posterior", result["posterior"]))
        ):
            y, left = top + 35 + 89 * j, 200
            page.text(44, y + 41, label, 24)
            for state, value in enumerate(values):
                prob = Fraction(str(value))
                width = float(prob * 650)
                if prob:
                    page.add(
                        "rect",
                        x=left,
                        y=y,
                        width=width,
                        height=65,
                        fill=colors[state],
                        data_model=key,
                        data_row=label,
                        data_state=state,
                        data_mass=prob,
                    )
                    page.text(
                        left + width / 2,
                        y + 41,
                        f"s{state} · {prob}",
                        21,
                        PAPER,
                        "middle",
                        bold=True,
                    )
                left += width
        page.line(44, top + 239, 856, top + 239)
    record = cases[2]["result"]
    page.text(44, 766, "Factorized model", 42, INK, serif=True)
    page.text(44, 828, "State factors", 24, MUTE)
    page.text(221, 828, " × ".join(map(str, record["states"])), 34, TEAL, bold=True)
    page.text(452, 828, "Observation sizes", 24, MUTE)
    page.text(
        726, 828, " × ".join(map(str, record["observations"])), 34, RUST, bold=True
    )
    page.text(
        44, 905, "Strip labels give state index and mass. Zero mass has no width.", 22
    )
    return page


def transition(row):
    page = Plate(
        "The effect of conditioning on reading two",
        "Both trials begin at one third. Labeled points show the two predictions and updates.",
    )
    page.banner("CONTROLLED FILTER   /   SEPARATE FIXTURE", "Prior for state 0 = 1/4")
    page.text(44, 154, "Probability of state 1", 47, INK, serif=True)
    x = (180, 440, 700)
    for j in range(5):
        y = 694 - j * 118
        page.line(120, y, 788, y)
        page.text(100, y + 7, f"{j / 4:g}", 20, MUTE, "end")
    for a, color in enumerate((TEAL, RUST)):
        values = (
            1 - Fraction(row["first_state_0"]),
            1 - Fraction(row["predicted_state_0"][a]),
            Fraction(row["outcomes"][2]["state_1"][a]),
        )
        ys = [round(694 - float(v) * 472, 4) for v in values]
        for j in range(2):
            page.line(x[j], ys[j], x[j + 1], ys[j + 1], color, 5)
        for j, (y, value) in enumerate(zip(ys, values, strict=True)):
            if not j and a:
                continue
            ink = color if j else INK
            page.add(
                "circle",
                cx=x[j],
                cy=y,
                r=11,
                fill=ink,
                data_stage=j,
                data_trial=a if j else "both",
                data_mass=value,
            )
            last = j == 2
            page.text(
                x[j] + (24 if last else 0),
                y + (9 if last else -25 if a or not j else 54),
                value,
                27,
                ink,
                "start" if last else "middle",
                bold=True,
            )
    for pos, title in zip(x, ("Reading 0", "Prediction", "Reading 2"), strict=True):
        page.text(pos, 742, title, 25, INK, "middle")
    for a, color in enumerate((TEAL, RUST)):
        page.line(211 + a * 280, 807, 270 + a * 280, 807, color, 5)
        page.text(288 + a * 280, 816, f"Action {a}", 25, color, bold=True)
    page.line(44, 850, 856, 850)
    page.text(
        450,
        911,
        "The last reading raises both probabilities.",
        32,
        INK,
        "middle",
        serif=True,
    )
    return page


def sensitivity(rows):
    page = Plate(
        "Action contrast by prior and second reading",
        "Action one minus action zero for the probability of state one. All lines cross at zero.",
    )
    page.banner("PRIOR SENSITIVITY   /   ACTION 1 MINUS 0", "State 1 probability")
    page.text(44, 151, "A shared change of sign", 47, INK, serif=True)
    page.text(44, 201, "Second reading", 23, MUTE)
    colors = (BLUE, TEAL, RUST)
    for j, color in enumerate(colors):
        page.line(297 + j * 166, 193, 361 + j * 166, 193, color, 5)
        page.text(376 + j * 166, 201, j, 24, color, bold=True)
    for k in range(-1, 4):
        y = 550 - 94 * k
        page.text(88, y + 7, f"{k / 5:g}", 20, MUTE, "end")
        page.line(108, y, 828, y, RULE if k else INK)
    for k in range(5):
        page.text(108 + k * 180, 742, k / 4 if k % 4 else k // 4, 21, MUTE, "middle")
    page.text(468, 786, "Initial probability of state 0", 23, INK, "middle")
    for j, color in enumerate(colors):
        points = []
        for row in rows:
            x = 108 + 720 * Fraction(row["prior_state_0"])
            y = 550 - 470 * Fraction(row["outcomes"][j]["difference"])
            points.append(f"{float(x):g},{float(y):.5f}")
        page.add(
            "polyline",
            points=" ".join(points),
            fill="none",
            stroke=color,
            stroke_width=5,
            data_reading=j,
        )
        page.text(842, round(float(y)) + 8, j, 24, color, bold=True)
    x = 108 + float(Fraction(rows[0]["tie_prior"])) * 720
    page.add("circle", cx=x, cy=550, r=10, fill=INK, stroke=PAPER, stroke_width=3)
    page.line(x, 539, x, 350, INK)
    page.text(x, 326, "1/15", 27, INK, "middle", bold=True)
    page.line(44, 821, 856, 821)
    page.text(
        44, 873, "121 priors × 3 readings = 363 exact comparisons", 29, TEAL, bold=True
    )
    page.text(44, 919, "A posterior contrast alone cannot rank actions by utility.", 24)
    return page


def plates(census, catalog, cases):
    expected = ["simple_mdp", "two_state_bistable", "factorized_posterior"]
    if [case["id"] for case in cases] != expected:
        raise ValueError("Revisit the labels for a changed case order")
    reference = ControlledReference().verify()
    rows = [compare_actions(reference, Fraction(i, 120)) for i in range(121)]
    tie = Fraction(rows[0]["tie_prior"])
    if tie != Fraction(1, 15) or Fraction(reference["D"][0]) != Fraction(1, 4):
        raise ValueError("Revisit the annotated prior and tie")
    pages = {
        "cover": cover(tie),
        "census": census_plate(census, catalog),
        "updates": updates(catalog, cases),
        "prediction": transition(rows[30]),
        "sensitivity": sensitivity(rows),
    }
    return {f"{stem}.svg": page.serialize() for stem, page in pages.items()}
