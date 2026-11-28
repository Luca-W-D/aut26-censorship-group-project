#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["matplotlib>=3.7"]
# ///
"""
Charts of blocked sites by hand-coded type. Run analyze.py first.

    uv run analysis/graph.py
      -> analysis/out/resolver_enforced_blocks.png   one panel per (resolver, region), from consistent_failures.csv
      -> analysis/out/regional_blocked.png           one panel per region, from regional_sites.csv

Each domain is joined to its type in analysis/site_types.csv (website,type), which you code by hand.
Sites from either CSV that are missing from site_types.csv are appended to it with an empty type so
you can code them; existing rows are never changed. Empty types are shown as "uncoded".

resolver_enforced_blocks: rows are the public resolvers, then each region's ISP resolver (any
resolver that is not public); columns are regions. Each bar is split by the dominant failure.
regional_blocked: a site counts once in every region listed in its blocked_regions.
In both charts, types are ordered by total count, the same in every panel of that chart.
"""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FLAGGED = ROOT / "analysis" / "out" / "consistent_failures.csv"
REGIONAL = ROOT / "analysis" / "out" / "regional_sites.csv"
TYPES = ROOT / "analysis" / "site_types.csv"
OUT_DIR = ROOT / "analysis" / "out"

PUBLIC = ["cloudflare", "google", "quad9"]
LABEL = {"chicago": "Chicago", "hyderabad": "Hyderabad", "paris": "Paris",
         "cloudflare": "Cloudflare", "google": "Google", "quad9": "Quad9",
         "centurylink": "CenturyLink", "vodafone": "Vodafone", "orange": "Orange"}
LAST_TYPES = ["failure", "uncoded"]   # not censorship categories: always at the bottom

BAR = "#2a78d6"
FAILURE_COLOR = {
    "nxdomain": "#257de0",
    "refused": "#f47230",
    "invalid_ip": "#00b894",
    "nodata": "#f2a600",
    "servfail": "#ee7fac",
    "timeout": "#008a17",
    "transport_error": "#6a4ce2",
    "other_rcode": "#ec4647",
}
FAILURE_LABEL = {
    "nxdomain": "NXDOMAIN", "refused": "REFUSED", "invalid_ip": "invalid IP", "nodata": "NODATA",
    "servfail": "SERVFAIL", "timeout": "timeout", "transport_error": "transport error",
    "other_rcode": "other rcode",
}
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times", "Times New Roman", "STIXGeneral", "DejaVu Serif"],
    "mathtext.fontset": "stix", "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8,
    "xtick.labelsize": 7, "ytick.labelsize": 7,
    "axes.linewidth": 0.5, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
    "ytick.color": INK2, "xtick.major.width": 0.25, "ytick.major.width": 0.25, "grid.linewidth": 0.4,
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
        with open(path, "a", newline="") as f:
            writer = csv.writer(f)
            for domain in new:
                writer.writerow([domain, ""])
                types[domain] = ""
    print(f"site_types.csv: {len(new)} new sites appended; "
          f"{sum(1 for d in flagged_domains if not types[d])} charted sites still uncoded")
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
            ax.text(v + biggest * 0.015, y, str(v), va="center", ha="left", fontsize=6, color=INK2)
    n = sum(values)
    ax.set_title(f"{title}  ({n} site{'s' if n != 1 else ''})", color=INK)
    ax.set_yticks(ys, type_list)
    ax.xaxis.grid(True, zorder=0)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, biggest * 1.15)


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
            ax.text(total + biggest * 0.015, y, str(total), va="center", ha="left", fontsize=6, color=INK2)
    n = sum(lefts)
    ax.set_title(f"{title}  ({n} site{'s' if n != 1 else ''})", color=INK)
    ax.set_yticks(ys, type_list)
    ax.xaxis.grid(True, zorder=0)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, biggest * 1.15)


def save(fig, name: str) -> None:
    fig.savefig(OUT_DIR / name, dpi=200)
    plt.close(fig)
    print(f"analysis/out/{name}")


def resolver_enforced_blocks(flagged: list[dict], types: dict[str, str]) -> None:
    regions = sorted({row["region"] for row in flagged})
    isp_of = {}                              # region -> its ISP resolver
    for row in flagged:
        if row["resolver"] not in PUBLIC:
            isp_of[row["region"]] = row["resolver"]

    # counts[(region, panel row)][type] = number of flagged sites; panel row is a public resolver or "isp"
    # by_failure[(region, panel row)][(type, dominant failure)] = the same sites, split by failure
    counts = defaultdict(Counter)
    by_failure = defaultdict(Counter)
    for row in flagged:
        panel_row = row["resolver"] if row["resolver"] in PUBLIC else "isp"
        site_type = types[row["domain"]] or "uncoded"
        counts[(row["region"], panel_row)][site_type] += 1
        by_failure[(row["region"], panel_row)][(site_type, row["dominant_failure"])] += 1
    type_list = ordered_types(counts)
    biggest = max(n for c in counts.values() for n in c.values())

    panel_rows = PUBLIC + ["isp"]
    fig, axes = plt.subplots(len(panel_rows), len(regions), figsize=(7.0, 8.2), sharex=True, sharey=True,
                             squeeze=False)
    for i, panel_row in enumerate(panel_rows):
        for j, region in enumerate(regions):
            if panel_row == "isp":
                isp = isp_of.get(region, "")
                name = LABEL.get(isp, isp) + " (ISP)" if isp else "ISP"
            else:
                name = LABEL[panel_row]
            ax = axes[i][j]
            draw_stacked_panel(ax, by_failure[(region, panel_row)], type_list, biggest,
                               f"{LABEL.get(region, region)} · {name}")
            if j == len(regions) - 1:            # repeat the type labels on the right edge
                ax.tick_params(axis="y", labelright=True)
            if i == len(panel_rows) - 1:
                ax.set_xlabel("blocked sites")
    axes[0][0].invert_yaxis()                    # shared y axis: most common type at the top everywhere

    failures_present = {row["dominant_failure"] for row in flagged}
    handles = []
    for failure, color in FAILURE_COLOR.items():
        if failure in failures_present:
            handles.append(plt.Rectangle((0, 0), 1, 1, color=color, label=FAILURE_LABEL[failure]))
    fig.legend(handles=handles, title="dominant failure", loc="upper center", ncol=len(handles),
               frameon=False, fontsize=7, title_fontsize=7, bbox_to_anchor=(0.5, 1.03))
    fig.tight_layout(h_pad=1.0, w_pad=1.0)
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

    fig, axes = plt.subplots(1, len(regions), figsize=(7.0, 0.6 + 0.16 * len(type_list)), sharex=True,
                             sharey=True, squeeze=False)
    for j, region in enumerate(regions):
        ax = axes[0][j]
        draw_panel(ax, counts[region], type_list, biggest, LABEL.get(region, region))
        ax.set_xlabel("regionally blocked sites")
        if j == len(regions) - 1:
            ax.tick_params(axis="y", labelright=True)
    axes[0][0].invert_yaxis()
    fig.tight_layout(w_pad=1.0)
    save(fig, "regional_blocked.png")


def main() -> None:
    flagged = read_csv(FLAGGED)
    regional = read_csv(REGIONAL)
    types = load_types(TYPES, {row["domain"] for row in flagged} | {row["domain"] for row in regional})
    resolver_enforced_blocks(flagged, types)
    regional_blocked(regional, types)


if __name__ == "__main__":
    main()
