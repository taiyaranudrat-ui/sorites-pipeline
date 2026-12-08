"""Charts for the Sorites pipeline (saved as PNGs in results/)."""

import matplotlib

matplotlib.use("Agg")  # draw to files, no window needed (also works on CI servers)
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# One fixed color per theory, so every chart in the project matches.
# Classical is neutral gray: it is the baseline the others depart from.
THEORY_COLORS = {
    "classical": "#8c8c8c",
    "fuzzy": "#257de0",
    "supervaluation": "#f47230",
    "epistemic": "#00b894",
}
# Colors handed out, in this fixed order, to theories not listed above,
# so adding a new theory never crashes a chart.
EXTRA_COLORS = ["#f2a600", "#ee7fac", "#6a4ce2", "#008a17", "#ec4647"]


def theory_color(theory):
    """The theory's color; a new theory gets the next free extra color."""
    if theory not in THEORY_COLORS:
        used = len(THEORY_COLORS) - 4  # extra colors handed out so far
        THEORY_COLORS[theory] = EXTRA_COLORS[used % len(EXTRA_COLORS)]
    return THEORY_COLORS[theory]


TEXT = "#191919"
MUTED = "#666666"
ZONE = "#efefef"     # background shading for the borderline zone
GAP = "#fbe3d6"      # light orange: supervaluation's truth-value gap
UNKNOWN = "#d6f3ec"  # light aqua: epistemicism's zone of ignorance


def _style_axes(ax):
    """Recessive axes: the data should be the loudest thing on the page."""
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color("#cccccc")
    ax.tick_params(colors=MUTED, labelsize=7)
    ax.grid(axis="y", color="#eeeeee", lw=0.8)
    ax.set_axisbelow(True)


def _wide_range(values):
    """True if the values span 3+ orders of magnitude (like 0..10,000 grains).

    On a linear axis heap's borderline zone (10-500 grains) would be a sliver
    squeezed against 0, so such predicates get a log-like axis instead.
    """
    positive = values[values > 0]
    return positive.max() / positive.min() >= 1000


def plot_side_by_side(all_results, logics, out_path):
    """Grid of panels: one row per predicate, one column per theory.

    Each panel plots truth of "x is P" along the chain. The x-axis runs from
    the clear case to the clear non-case (flipped for heap and tall).
    """
    theories = [logic.THEORY for logic in logics]
    predicates = list(all_results[theories[0]]["predicate"].unique())

    fig, axes = plt.subplots(len(predicates), len(theories),
                             figsize=(3.3 * len(theories), 2.6 * len(predicates)),
                             sharey=True)

    for row, name in enumerate(predicates):
        for col, logic in enumerate(logics):
            ax = axes[row, col]
            r = all_results[logic.THEORY]
            r = r[r["predicate"] == name]
            x, color = r["value"], theory_color(logic.THEORY)

            # Borderline zone, shaded in every panel for reference.
            zone = r.loc[r["admissible_cutoff"], "value"]
            ax.axvspan(zone.min(), zone.max(), color=ZONE, lw=0)

            if logic.THEORY == "supervaluation":
                # Truth is NaN inside the gap, so the line simply breaks there.
                gap = r.loc[r["status"] == "neither", "value"]
                ax.axvspan(gap.min(), gap.max(), color=GAP, lw=0)
                ax.plot(x, r["truth"], color=color, lw=2)
                ax.text(gap.mean(), 0.5, "gap", color=TEXT, ha="center", fontsize=7)
            elif logic.THEORY == "epistemic":
                unknown = r.loc[r["knowledge"] == "unknown", "value"]
                ax.axvspan(unknown.min(), unknown.max(), color=UNKNOWN, lw=0)
                ax.plot(x, r["truth"], color=color, lw=2)
                cut = r.loc[r["is_hidden_cutoff"], "value"].iloc[0]
                ax.text(cut, 0.5, " hidden\n cutoff", color=TEXT, fontsize=7)
            else:
                ax.plot(x, r["truth"], color=color, lw=2)

            ax.set_xlim(x.iloc[0], x.iloc[-1])  # start > end flips the axis
            if _wide_range(x):
                ax.set_xscale("symlog", linthresh=1)  # log scale that still allows 0
            ax.set_ylim(-0.05, 1.1)
            _style_axes(ax)

            if row == 0:
                ax.set_title(f"{logic.THEORY}\ngives up: {logic.GIVES_UP.split(' (')[0]}",
                             color=TEXT, fontsize=9, loc="left")
            if col == 0:
                ax.set_ylabel(f"\"{name}\"\ntruth", color=TEXT, fontsize=9)
            ax.set_xlabel(r["unit"].iloc[0], color=MUTED, fontsize=7)

    fig.suptitle("The Sorites chain under four theories of vagueness "
                 "(gray band = borderline zone)", x=0.01, ha="left", color=TEXT, fontsize=12)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_unsettled_heatmap(summary, out_path):
    """Heatmap: share of each chain that gets no plain, knowable verdict."""
    table = summary.pivot(index="predicate", columns="theory", values="unsettled_share")
    # Keep the original row/column order instead of alphabetical.
    table = table.loc[summary["predicate"].unique(), summary["theory"].unique()]

    fig, ax = plt.subplots(figsize=(6.4, 2.8))
    # Sequential palette: one hue, light (0%) to dark (100%).
    im = ax.imshow(table.to_numpy(), cmap="Blues", vmin=0, vmax=1, aspect="auto")

    for i in range(table.shape[0]):
        for j in range(table.shape[1]):
            v = table.iat[i, j]
            # Dark text on light cells, white text on dark cells.
            # Whole percents, except near 0% or 100%, where rounding would hide
            # that a few steps are (or aren't) settled.
            label = f"{v:.0%}" if v in (0, 1) or 0.01 <= v <= 0.99 else f"{v:.2%}"
            ax.text(j, i, label,
                    ha="center", va="center", fontsize=10,
                    color="white" if v > 0.6 else TEXT)

    ax.set_xticks(np.arange(table.shape[1]), table.columns, fontsize=9, color=TEXT)
    ax.set_yticks(np.arange(table.shape[0]), [f"\"{p}\"" for p in table.index],
                  fontsize=9, color=TEXT)
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_title("Where the vagueness goes: share of chain with no plain, known verdict",
                 color=TEXT, fontsize=10, loc="left")
    fig.colorbar(im, ax=ax, fraction=0.03, format=lambda v, _: f"{v:.0%}")
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_poor_distribution(dist, zones, lo, hi, out_path):
    """Share of the world living below $x a day, with the borderline zone shaded."""
    fig, ax = plt.subplots(figsize=(7.5, 4))

    ax.axvspan(lo, hi, color=ZONE, lw=0)
    ax.plot(dist["poverty_line"], dist["share_below"], color=THEORY_COLORS["fuzzy"], lw=2)

    # Income is very skewed, so a log axis gives the low end room to breathe.
    ax.set_xscale("log")
    ticks = [0.5, 1, 2, lo, 5, hi, 20, 50]
    ax.set_xticks(ticks, [f"${t:g}" for t in ticks])
    ax.minorticks_off()
    ax.set_xlim(0.5, 50)
    ax.set_ylim(0, 1)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    _style_axes(ax)

    # Label each zone with its share of humanity.
    year = int(dist["year"].iloc[0])
    centers = [np.sqrt(0.5 * lo), np.sqrt(lo * hi), np.sqrt(hi * 50)]  # midpoints on a log axis
    for x, (_, z) in zip(centers, zones.iterrows()):
        name = z["zone"].split(" (")[0]
        ax.text(x, 0.93, f"{name}\n{z['share']:.0%} · {z['people'] / 1e9:.1f} bn",
                ha="center", va="top", fontsize=8, color=TEXT)

    ax.set_xlabel("income or consumption per person per day (2021 PPP dollars)",
                  color=MUTED, fontsize=8)
    ax.set_ylabel("share of world population below", color=MUTED, fontsize=8)
    ax.set_title(f"How many people are borderline \"poor\"? World, {year} "
                 "(source: World Bank PIP)", color=TEXT, fontsize=10, loc="left")
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_poor_verdicts(people, out_path):
    """Stacked bars: each theory's verdict on 'x is poor', in billions of people."""
    verdicts = [("poor", "#1f5fae"), ("unsettled", "#a8c8ef"), ("not_poor", "#e2e2e2")]
    fig, ax = plt.subplots(figsize=(7.5, 3))

    y = np.arange(len(people))[::-1]  # first theory on top
    left = np.zeros(len(people))
    for col, color in verdicts:
        billions = people[col].to_numpy() / 1e9
        # White edges give the 2px gaps between segments.
        ax.barh(y, billions, left=left, color=color, edgecolor="white", lw=2, height=0.6)
        for yi, l, w in zip(y, left, billions):
            if w > 0.35:  # only label segments wide enough to hold text
                ax.text(l + w / 2, yi, f"{w:.1f}", ha="center", va="center", fontsize=8,
                        color="white" if col == "poor" else TEXT)
        left += billions

    ax.set_yticks(y, people["theory"], fontsize=9, color=TEXT)
    ax.set_xlabel("billions of people", color=MUTED, fontsize=8)
    _style_axes(ax)
    ax.grid(False)
    # Legend: three verdicts, so a key is needed alongside the in-bar numbers.
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for _, c in verdicts]
    ax.legend(handles, ["poor", "unsettled", "not poor"], ncol=3, frameon=False,
              fontsize=8, loc="lower left", bbox_to_anchor=(0, 1.0))
    ax.set_title("Each theory's verdict on \"x is poor\" for the world's population",
                 color=TEXT, fontsize=10, loc="left", pad=22)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_borderline_width(width, out_path):
    """Unsettled share vs. borderline width, one panel per word."""
    words = list(width["predicate"].unique())
    fig, axes = plt.subplots(1, len(words), figsize=(3.6 * len(words), 3.2), sharey=True)
    for ax, name in zip(axes, words):
        w = width[width["predicate"] == name]
        for theory, label in [("fuzzy", "fuzzy"),
                              ("supervaluation", "supervaluation\n= epistemic"),
                              ("classical", "classical")]:
            t = w[w["theory"] == theory]
            ax.plot(t["borderline_scale"], t["unsettled_share"], color=theory_color(theory),
                    lw=2, marker="o", ms=4)
            last = t.iloc[-1]
            ax.text(last["borderline_scale"] * 1.12, last["unsettled_share"], label,
                    color=TEXT, fontsize=7, va="center")
        ax.set_xscale("log", base=2)
        scales = sorted(w["borderline_scale"].unique())
        ax.set_xticks(scales, [f"×{s:g}" for s in scales])
        ax.minorticks_off()
        ax.set_xlim(scales[0] / 1.3, scales[-1] * 3.2)  # room for the line labels
        ax.set_ylim(-0.03, 1.05)
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
        ax.set_title(f"\"{name}\"", color=TEXT, fontsize=10, loc="left")
        ax.set_xlabel("borderline zone width (vs. config)", color=MUTED, fontsize=8)
        _style_axes(ax)
    axes[0].set_ylabel("share of chain unsettled", color=MUTED, fontsize=8)
    fig.suptitle("Widening the borderline zone moves supervaluation and epistemicism, "
                 "not fuzzy logic", x=0.01, ha="left", color=TEXT, fontsize=11)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_poor_over_time(over_time, lo, hi, out_path):
    """World population by zone for 'poor', each year (stacked areas)."""
    # "\$" because matplotlib treats a bare $...$ as math notation.
    layers = [("clearly_poor", f"clearly poor (< \\${lo:g})", "#1f5fae"),
              ("borderline", f"borderline (\\${lo:g}-\\${hi:g})", "#a8c8ef"),
              ("not_poor", f"clearly not poor (> \\${hi:g})", "#e2e2e2")]
    fig, ax = plt.subplots(figsize=(7.5, 4))
    years = over_time["year"]
    ax.stackplot(years, *[over_time[c] / 1e9 for c, _, _ in layers],
                 colors=[c for _, _, c in layers], edgecolor="white", lw=1)

    # Direct labels inside each band, at the last year.
    last = over_time.iloc[-1]
    bottom = 0
    for col, label, _ in layers:
        h = last[col] / 1e9
        ax.text(years.iloc[-1] - 0.5, bottom + h / 2, f"{label}\n{h:.1f} bn",
                ha="right", va="center", fontsize=8,
                color="white" if col == "clearly_poor" else TEXT)
        bottom += h

    first = over_time.iloc[0]
    ax.set_title(f"Borderline \"poor\": {first['borderline_share']:.0%} of the world in "
                 f"{int(first['year'])}, {last['borderline_share']:.0%} in {int(last['year'])} "
                 "(World Bank PIP)", color=TEXT, fontsize=10, loc="left")
    ax.set_ylabel("billions of people", color=MUTED, fontsize=8)
    ax.set_xlim(years.min(), years.max())
    _style_axes(ax)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_ab(comparison, label_a, label_b, out_path):
    """Dumbbell chart: unsettled share under A (hollow) and B (filled), per theory."""
    theories = list(comparison["theory"].unique())
    words = list(comparison["predicate"].unique())
    fig, axes = plt.subplots(1, len(theories), figsize=(3.2 * len(theories), 0.55 * len(words) + 1.6),
                             sharey=True)
    y = np.arange(len(words))[::-1]  # first word on top
    for ax, theory in zip(axes, theories):
        c = comparison[comparison["theory"] == theory].set_index("predicate").reindex(words)
        color = theory_color(theory)
        for yi, (_, row) in zip(y, c.iterrows()):
            a, b = row["unsettled_share_A"], row["unsettled_share_B"]
            if pd.notna(a) and pd.notna(b):
                ax.plot([a, b], [yi, yi], color="#cccccc", lw=2, zorder=1)
        # A = hollow ring, B = filled dot, so the two read apart without color alone.
        ax.scatter(c["unsettled_share_A"], y, s=50, facecolors="white", edgecolors=color,
                   linewidths=2, zorder=2)
        ax.scatter(c["unsettled_share_B"], y, s=50, color=color, edgecolors="white",
                   linewidths=1.5, zorder=3)
        ax.set_xlim(-0.05, 1.05)
        ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
        ax.set_title(theory, color=TEXT, fontsize=9, loc="left")
        _style_axes(ax)
        ax.grid(axis="x", color="#eeeeee", lw=0.8)
        ax.grid(axis="y", visible=False)
    axes[0].set_yticks(y, [f"\"{w}\"" for w in words], fontsize=9, color=TEXT)
    handles = [plt.scatter([], [], s=50, facecolors="white", edgecolors=MUTED, linewidths=2),
               plt.scatter([], [], s=50, color=MUTED)]
    fig.legend(handles, [f"A: {label_a}", f"B: {label_b}"], ncol=2, frameon=False,
               fontsize=8, loc="upper right")
    fig.suptitle("Share of chain unsettled: A vs B", x=0.01, ha="left", color=TEXT, fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
