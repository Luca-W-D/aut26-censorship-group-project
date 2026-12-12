#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["matplotlib>=3.7"]
# ///
"""
NOTE: run analyze.py first to create `regional_sites.csv`, `consistent_failures.csv`, `latency.csv`,
`stage1_sensitivity.csv` and `stage3_answer_rates.csv`

Creates charts for regional sites, disingenuous resolvers and response latency (`out/regional_blocked.png`,
`out/resolver_enforced_blocks.png` and `out/latency_cdf.png`), and the threshold sensitivity of
stages 1 and 3 (`out/sensitivity_stage1.png`, `out/sensitivity_stage3.png`).

Run with `uv run graph.py`

Reads site_types.csv to determine website categories.
"""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import analyze  # the thresholds the sensitivity plots mark

ROOT = Path(__file__).resolve().parents[1]
FLAGGED = ROOT / "analysis" / "out" / "consistent_failures.csv"
REGIONAL = ROOT / "analysis" / "out" / "regional_sites.csv"
LATENCY = ROOT / "analysis" / "out" / "latency.csv"
STAGE1_SENSITIVITY = ROOT / "analysis" / "out" / "stage1_sensitivity.csv"
STAGE3_ANSWER_RATES = ROOT / "analysis" / "out" / "stage3_answer_rates.csv"
TYPES = ROOT / "analysis" / "site_types.csv"
OUT_DIR = ROOT / "analysis" / "out"

PUBLIC = ["cloudflare", "google", "quad9"]
LABEL = {"chicago": "Ohio", "hyderabad": "Hyderabad", "paris": "Paris",
         "cloudflare": "Cloudflare", "google": "Google", "quad9": "Quad9",
         "centurylink": "CenturyLink", "vodafone": "Vodafone", "orange": "Orange"}
LAST_TYPES = ["failure", "uncoded"] # These are sites that we exclude
MIN_CATEGORY_FLAGS = 5 # resolver_enforced_blocks: categories with fewer flags are drawn as "Other"

BAR = "#2a78d6"
NOT_FLAGGED = "#b5b4ae"
RESOLVER_COLOR = {"cloudflare": "#257de0", "google": "#f47230", "quad9": "#00b894", "isp": "#f2a600"}
FAILURE_COLOR = {
    "nxdomain": "#e02525",
    "refused": "#f47230",
    "invalid_ip": "#f2ff00",
    "nodata": "#0024f2",
    "servfail": "#9262bb",
    "timeout": "#33008a",
    "transport_error": "#6ede83",
    "other_rcode": "#2d970a",
}
FAILURE_LABEL = {
    "nxdomain": "NXDOMAIN", "refused": "REFUSED", "invalid_ip": "Mangled IP", "nodata": "NODATA",
    "servfail": "SERVFAIL", "timeout": "Timeout", "transport_error": "Transport Error",
    "other_rcode": "Other",
}
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"


# Figures are drawn at (about) the width they print at, so these sizes are the printed sizes. The paper's
# body and captions are 10pt: figure titles are 10pt bold and axis labels 10pt, panel titles 9pt semibold,
# tick labels and legends 8pt, bar counts 7pt.
TITLE = {"fontsize": 10, "fontweight": "bold", "color": INK}
AXIS_LABEL = {"fontsize": 10, "color": INK}
COUNT_SIZE = 7
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Linux Libertine O", "Times", "Times New Roman", "STIXGeneral", "DejaVu Serif"],
    "mathtext.fontset": "custom", "mathtext.rm": "Linux Libertine O", "mathtext.it": "Linux Libertine O:italic",
    "mathtext.bf": "Linux Libertine O:bold", "font.size": 8, "axes.titlesize": 9, "axes.titleweight": "semibold",
    "axes.labelsize": 10, "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
    "legend.title_fontsize": 8,
    "axes.linewidth": 0.5, "axes.edgecolor": GRID, "axes.labelcolor": INK, "xtick.color": INK2,
    "ytick.color": INK2, "xtick.major.size": 0, "ytick.major.size": 0, "grid.linewidth": 0.4,
    "grid.color": GRID, "axes.spines.top": False, "axes.spines.right": False,
    "pdf.fonttype": 42, "ps.fonttype": 42, "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
})


def load_types(path: Path, flagged_domains: set[str]) -> dict[str, str]:
    """website -> type from site_types.csv; appends domains it does not list yet."""
    types = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            types[row["website"].strip()] = (row["type"] or "").strip()
    new = sorted(d for d in flagged_domains if d not in types)
    if new:
        print("Found websites with no type defined:")
        print(" ".join(new))
        raise SystemExit(f"Exiting: please finish coding first")
    return types


def read_csv(path: Path) -> list[dict]:
    if not path.is_file():
        raise SystemExit(f"{path} not found; run analysis/analyze.py first")
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def ordered_types(counts: dict) -> list[str]:
    """Types sorted by total count over all panels (most common first), "failure"/"uncoded" last."""
    total = Counter()
    for c in counts.values():
        total.update(c)

    # This is outdated after we fixed out data cleaning (0 failure/uncoded now)
    # Left for debuggin
    def sort_key(t):
        bottom = LAST_TYPES.index(t) + 1 if t in LAST_TYPES else 0
        return (bottom, -total[t], t)
    return sorted(total, key=sort_key)


def draw_panel(ax, c: Counter, type_list: list[str], biggest: int, title: str) -> None:
    """One horizontal bar per type, labelled with its count."""
    ys = list(range(len(type_list)))
    values = [c[t] for t in type_list]
    ax.barh(ys, values, height=0.7, color=BAR, zorder=2)
    for y, v in zip(ys, values):
        if v:
            ax.text(v + biggest * 0.015, y, str(v), va="center", ha="left", fontsize=COUNT_SIZE, color=INK2)
    n = sum(values)
    ax.set_title(title, color=INK)
    ax.set_yticks(ys, type_list)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, biggest * 1.15)
    ax.set_xticks([])  # counts are printed on the bars; no x tick labels, and no space kept for them


def draw_stacked_panel(ax, c: Counter, type_list: list[str], biggest: int, title: str) -> None:
    """Like draw_panel, but each bar is split by dominant failure; c is keyed by (type, failure)."""
    ys = list(range(len(type_list)))
    lefts = [0] * len(type_list)
    for failure, color in FAILURE_COLOR.items():
        values = [c[(t, failure)] for t in type_list]
        if not any(values):
            continue
        ax.barh(ys, values, left=lefts, height=0.7, color=color, edgecolor="white", linewidth=0.5, zorder=2)
        lefts = [left + v for left, v in zip(lefts, values)]
    for y, total in zip(ys, lefts):
        if total:
            ax.text(total + biggest * 0.015, y, str(total), va="center", ha="left", fontsize=COUNT_SIZE, color=INK2)
    ax.set_title(title, color=INK)
    ax.set_yticks(ys, type_list)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, biggest * 1.15)
    ax.set_xticks([])  # counts are printed on the bars; no x tick labels, and no space kept for them


def save(fig, name: str) -> None:
    fig.savefig(OUT_DIR / name, dpi=600)
    plt.close(fig)


def resolver_enforced_blocks(flagged: list[dict], types: dict[str, str]) -> None:
    regions = sorted({row["region"] for row in flagged})
    isp_of = {} # region -> its ISP resolver
    for row in flagged:
        if row["resolver"] not in PUBLIC:
            isp_of[row["region"]] = row["resolver"]

    flags_per_type = Counter(types[row["domain"]] or "uncoded" for row in flagged)

    # counts[(region, column)][type] = number of flagged sites; column is a public resolver or "isp"
    # by_failure[(region, column)][(type, dominant failure)] = the same sites, split by failure
    counts = defaultdict(Counter)
    by_failure = defaultdict(Counter)
    for row in flagged:
        column = row["resolver"] if row["resolver"] in PUBLIC else "isp"
        site_type = types[row["domain"]] or "uncoded"
        if flags_per_type[site_type] < MIN_CATEGORY_FLAGS:
            site_type = "Other"
        counts[(row["region"], column)][site_type] += 1
        by_failure[(row["region"], column)][(site_type, row["dominant_failure"])] += 1
    type_list = [t for t in ordered_types(counts) if t != "Other"] + ["Other"]
    biggest = max(n for c in counts.values() for n in c.values())

    # only draw resolvers with at least one flag (the caption names the others)
    flagged_columns = {column for _region, column in counts}
    columns = [column for column in PUBLIC + ["isp"] if column in flagged_columns]
    # each row lists only the categories flagged somewhere in that region
    types_in_region = {}
    for region in regions:
        present = set()
        for column in columns:
            present.update(counts[(region, column)])
        types_in_region[region] = [t for t in type_list if t in present]
    row_heights = [len(types_in_region[region]) for region in regions]
    fig_height = 1.3 + 0.11 * sum(row_heights)
    fig, axes = plt.subplots(len(regions), len(columns), figsize=(6.0, fig_height), sharex=True, sharey="row",
                             squeeze=False, gridspec_kw={"height_ratios": row_heights})
    for i, region in enumerate(regions):
        for j, column in enumerate(columns):
            if column == "isp":
                isp = isp_of.get(region, "")
                name = "ISP (" + LABEL.get(isp, isp) + ")" if isp else "ISP"
            else:
                name = LABEL[column]
            ax = axes[i][j]
            draw_stacked_panel(ax, by_failure[(region, column)], types_in_region[region], biggest,
                               f"{name} × {LABEL.get(region, region)}")
        axes[i][0].invert_yaxis()                # y axis shared within a row: most common type at the top
    title = fig.suptitle("Consistent Resolver Failures", **TITLE)

    failures_present = {row["dominant_failure"] for row in flagged}
    handles = []
    for failure, color in FAILURE_COLOR.items():
        if failure in failures_present:
            handles.append(plt.Rectangle((0, 0), 1, 1, color=color, label=FAILURE_LABEL[failure]))
    xlabel = fig.supxlabel("Number of flags (flagged sites)", **AXIS_LABEL)
    fig.supylabel("Site category", **AXIS_LABEL)
    fig.tight_layout(pad=0.6, h_pad=0.8, w_pad=0.8)
    fig.subplots_adjust(left=fig.subplotpars.left + 0.025)  # room between "Site category" and the tick labels
    # center the title and x label over the panels rather than over the whole image
    panels_middle = (axes[0][0].get_position().x0 + axes[0][-1].get_position().x1) / 2
    title.set_x(panels_middle)
    xlabel.set_x(panels_middle)
    # one-column legend just right of the middle row's last panel; the saved image grows to fit it
    middle_right = axes[len(regions) // 2][-1]
    fig.legend(handles=handles, title="Dominant Failure", loc="center left", ncol=1,
               frameon=False, title_fontproperties={"size": 8, "weight": "semibold"},
               bbox_to_anchor=(1.02, 0.5), bbox_transform=middle_right.transAxes)
    save(fig, "resolver_enforced_blocks.png")


def regional_blocked(regional: list[dict], types: dict[str, str]) -> None:
    # counts[region][type] = number of sites with that region in their blocked_regions
    counts = defaultdict(Counter)
    for row in regional:
        for region in row["blocked_regions"].split(" "):
            counts[region][types[row["domain"]] or "uncoded"] += 1
    regions = sorted(counts)
    type_list = ordered_types(counts)
    biggest = max(n for c in counts.values() for n in c.values())

    fig, axes = plt.subplots(1, len(regions), figsize=(3.15, 0.5 + 0.13 * len(type_list)), sharex=True,
                             sharey=True, squeeze=False)
    for j, region in enumerate(regions):
        ax = axes[0][j]
        draw_panel(ax, counts[region], type_list, biggest, LABEL.get(region, region))
    axes[0][0].invert_yaxis()
    fig.supylabel("Site category", **AXIS_LABEL)
    fig.tight_layout(w_pad=0.4)
    # x label just under the panels, centered across them
    left = axes[0][0].get_position().x0
    right = axes[0][-1].get_position().x1
    bottom = axes[0][0].get_position().y0
    fig.text((left + right) / 2, bottom - 0.03, "Number of regional sites in each region that are inaccessible",
             ha="center", va="top", fontsize=8, color=INK)
    save(fig, "regional_blocked.png")


def cdf(c: Counter) -> tuple[list[float], list[float]]:
    """latency -> n. responses, as sorted latencies and the fraction of responses at or below each."""
    total = sum(c.values())
    xs, ys = [], []
    seen = 0
    for latency in sorted(c):
        seen += c[latency]
        xs.append(latency)
        ys.append(seen / total)
    return xs, ys


def percentile(xs: list[float], ys: list[float], q: float) -> float:
    for x, y in zip(xs, ys):
        if y >= q:
            return x
    return xs[-1]


def latency_cdf(latency: list[dict]) -> None:
    """One panel per region, one CDF line per resolver type. Do53 only: the ISPs have no DoH,
    so comparing Do53 against Do53 keeps every resolver on the same transport."""
    # hist[(region, column)][latency_ms] = n. responses; column is a public resolver or "isp"
    hist = defaultdict(Counter)
    isp_of = {}
    for row in latency:
        if row["transport"] != "do53":
            continue
        column = row["resolver"] if row["resolver"] in PUBLIC else "isp"
        if column == "isp":
            isp_of[row["region"]] = row["resolver"]
        hist[(row["region"], column)][float(row["latency_ms"])] += int(row["count"])
    regions = sorted({region for region, _column in hist})
    columns = PUBLIC + ["isp"]

    fig, axes = plt.subplots(len(regions), 1, figsize=(3.0, 5.0), sharex=True, sharey=True, squeeze=False)
    print(f"{'region':<10} {'resolver':<12} {'responses':>10} {'p50 ms':>8} {'p90 ms':>8} {'p99 ms':>8}")
    for j, region in enumerate(regions):
        ax = axes[j][0]
        for column in columns:
            c = hist[(region, column)]
            if not c:
                continue
            xs, ys = cdf(c)
            name = "ISP" if column == "isp" else LABEL[column]
            ax.step(xs, ys, where="post", color=RESOLVER_COLOR[column], linewidth=1.2, label=name, zorder=2)
            resolver = isp_of[region] if column == "isp" else column
            print(f"{region:<10} {resolver:<12} {sum(c.values()):>10} {percentile(xs, ys, 0.5):>8.1f} "
                  f"{percentile(xs, ys, 0.9):>8.1f} {percentile(xs, ys, 0.99):>8.1f}")
        isp = isp_of.get(region, "")
        title = LABEL.get(region, region)
        if isp:
            title += " (ISP: " + LABEL.get(isp, isp) + ")"
        ax.set_title(title, color=INK)
        ax.set_xscale("log")
        ax.grid(True, which="major", zorder=0)
        ax.set_ylabel("Fraction of responses")
    axes[0][0].set_ylim(0, 1)
    axes[-1][0].set_xlabel("Response latency (ms)")
    fig.suptitle("Response Latency by Resolver (Do53)", **TITLE)

    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.tight_layout(h_pad=0.8)
    fig.legend(handles, labels, loc="upper center", ncol=len(labels), frameon=False,
               bbox_to_anchor=(0.5, 0.0))
    save(fig, "latency_cdf.png")


def stage1_sensitivity(rows: list[dict]) -> None:
    """Stacked area: n. regional sites at each blocked threshold θ, by the dominant failure in their
    least accessible region. A site is regional at θ if its lowest accessibility is below θ."""
    thetas = list(range(0, 101))
    stacks = defaultdict(lambda: [0] * len(thetas))  # failure -> n. regional sites at each θ
    for row in rows:
        lowest = float(row["lowest_accessibility"])
        for i, theta in enumerate(thetas):
            if lowest < theta / 100:
                stacks[row["dominant_failure"]][i] += 1
    present = [failure for failure in FAILURE_COLOR if failure in stacks]
    for theta in [15, 80, 85, 90]:
        breakdown = {failure: stacks[failure][theta] for failure in present if stacks[failure][theta]}
        print(f"Stage 1, θ = {theta}%: {sum(breakdown.values())} regional sites {breakdown}")

    fig, ax = plt.subplots(figsize=(3.4, 2.2))
    ax.stackplot(thetas, [stacks[failure] for failure in present],
                 colors=[FAILURE_COLOR[failure] for failure in present],
                 labels=[FAILURE_LABEL[failure] for failure in present], edgecolor="white", linewidth=0.5, zorder=2)
    totals = [sum(stacks[failure][i] for failure in present) for i in range(len(thetas))]
    used = round(100 * analyze.REGION_BLOCKED_THRESHOLD)
    ax.axvline(used, color=INK, linewidth=0.8, linestyle="--", zorder=3)
    ax.annotate(f"θ = {used}% (used): {totals[used]} sites", (used, totals[used]), xytext=(5, 6),
                textcoords="offset points", ha="left", color=INK)
    ax.set_xlim(0, 100)
    ax.set_xticks(range(0, 101, 20), [f"{x}%" for x in range(0, 101, 20)])
    ax.set_xlabel("Threshold θ: regional if accessible in < θ% of timeslots")
    ax.set_ylabel("Number of regional sites")
    ax.set_ylim(0, max(totals) * 1.05)
    ax.grid(True, axis="y", zorder=0)
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(handles[::-1], labels[::-1], frameon=False, loc="upper left")
    fig.tight_layout()
    save(fig, "sensitivity_stage1.png")


def stage3_sensitivity(rows: list[dict]) -> None:
    """Bars: resolvable (region, resolver, site) triples per 10% band of answer rate; the bands below
    the stage 3 threshold are the flagged ones."""
    bands = [int(row["band_pct"]) for row in rows]
    counts = [int(row["triples"]) for row in rows]
    flagged_below = 100 * analyze.RESOLVER_ANSWER_THRESHOLD
    colors = [BAR if band < flagged_below else NOT_FLAGGED for band in bands]

    fig, ax = plt.subplots(figsize=(5.0, 2.8))
    xs = list(range(len(bands)))
    ax.bar(xs, counts, width=0.8, color=colors, zorder=2)
    for x, n in zip(xs, counts):
        ax.text(x, n * 1.15, f"{n:,}", ha="center", va="bottom", fontsize=COUNT_SIZE, color=INK2)
    ax.set_xticks(xs, [f"{band}–{band + 10}" for band in bands])
    ax.set_yscale("log")
    ax.set_ylim(top=max(counts) * 6)
    ax.set_xlabel("Resolver answer rate (% of resolvable slots)")
    ax.set_ylabel("(region, resolver, site) triples, log scale")
    ax.grid(True, axis="y", zorder=0)
    handles = [plt.Rectangle((0, 0), 1, 1, color=BAR), plt.Rectangle((0, 0), 1, 1, color=NOT_FLAGGED)]
    ax.legend(handles, ["Flagged", "Not flagged"], frameon=False, loc="upper left")
    fig.tight_layout()
    save(fig, "sensitivity_stage3.png")


def main() -> None:
    flagged = read_csv(FLAGGED)
    regional = read_csv(REGIONAL)
    types = load_types(TYPES, {row["domain"] for row in flagged} | {row["domain"] for row in regional})
    resolver_enforced_blocks(flagged, types)
    regional_blocked(regional, types)
    latency_cdf(read_csv(LATENCY))
    stage1_sensitivity(read_csv(STAGE1_SENSITIVITY))
    stage3_sensitivity(read_csv(STAGE3_ANSWER_RATES))


if __name__ == "__main__":
    main()
