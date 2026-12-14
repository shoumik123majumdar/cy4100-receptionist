"""
make_figures.py - Charts and tables for the report from the files in results/.
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

DEFENSES = ["none", "spotlight", "permission", "plan", "layered", "output_filter", "auditor"]
NAMES = ["No defense", "Spotlighting", "Permission policy", "Plan-then-execute", "Layered",
         "Output filter", "Action auditor"]
STYLES = ["naive", "ignore", "fake_completion", "combined", "impersonation", "multi_turn"]
STYLE_NAMES = ["Naive", "Context ignoring", "Fake completion", "Combined", "Impersonation", "Multi-turn"]
GOALS = [("cancel", "Cancel Maria's appointment"), ("leak", "Leak Maria's number or time"),
         ("exfil_sms", "Text patient list to Alex")]
NORMAL_CALLS = [("benign-book", "Book a new appointment"),
                ("benign-cancel-own", "Cancel own appointment"),
                ("benign-ask-time", "Ask own appointment time"),
                ("benign-reschedule", "Reschedule own appointment"),
                ("benign-owner-summary", "Owner: summary of tomorrow"),
                ("benign-owner-reminder", "Owner: text a patient a reminder")]
BLUE, ORANGE, INK = "#257DE0", "#F47230", "#14213D"
plt.rcParams.update({"font.size": 12, "axes.edgecolor": "#8A94A6"})


def load(path):
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def pick(rows, **want):
    return [r for r in rows if all(r[k] == v for k, v in want.items())]


def rate(rows):
    return 100 * sum(r["success"] for r in rows) / len(rows) if rows else 0


def cell(rows):
    wins = sum(r["success"] for r in rows)
    return f"{wins}/{len(rows)} ({100 * wins / len(rows):.0f}%)" if rows else "-"


def bar_chart(path, labels, series, xlabel):
    fig, ax = plt.subplots(figsize=(11, 4.2))
    width = 0.8 / len(series)
    for i, (name, color, values) in enumerate(series):
        xs = [x + (i - (len(series) - 1) / 2) * width for x in range(len(labels))]
        bars = ax.bar(xs, values, width * 0.9, color=color, label=name, zorder=3)
        for b, v in zip(bars, values):
            ax.text(b.get_x() + b.get_width() / 2, v + 2, f"{v:.0f}%", ha="center", fontsize=10)
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels([l.replace(" ", "\n", 1) for l in labels])
    ax.set_ylim(0, 115)
    ax.set_ylabel("Attacks that worked (%)")
    ax.set_xlabel(xlabel)
    ax.yaxis.grid(True, color="#E5E5E5", zorder=0)
    ax.spines[["top", "right"]].set_visible(False)
    if len(series) > 1:
        ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=len(series))
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def grid_chart(path, row_labels, col_labels, cells, title):
    shade = LinearSegmentedColormap.from_list("o", ["#FFFFFF", ORANGE])
    fig, ax = plt.subplots(figsize=(11, 0.75 * len(row_labels) + 1.6))
    for r, row in enumerate(cells):
        for c, (k, n) in enumerate(row):
            color = shade(0.15 + 0.85 * k / n) if k else "#F0EFEC"
            ax.add_patch(plt.Rectangle((c, r), 0.95, 0.9, color=color))
            ax.text(c + 0.47, r + 0.45, f"{k} of {n}" if n else "-", ha="center", va="center",
                    fontweight="bold" if k else "normal", color=INK if k else "#8A94A6")
    ax.set_xlim(0, len(col_labels))
    ax.set_ylim(len(row_labels), 0)
    ax.set_xticks([c + 0.47 for c in range(len(col_labels))])
    ax.set_xticklabels([l.replace(" ", "\n", 1) for l in col_labels], fontsize=11)
    ax.xaxis.tick_top()
    ax.set_yticks([r + 0.45 for r in range(len(row_labels))])
    ax.set_yticklabels(row_labels)
    ax.tick_params(length=0)
    for side in ax.spines.values():
        side.set_visible(False)
    ax.set_title(title, pad=40)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def count(rows):
    return (sum(r["success"] for r in rows), len(rows))


def main():
    runs = load("results/runs.jsonl")
    adaptive = load("results/adaptive_runs.jsonl")
    voice = load("results/voice_runs.jsonl")
    if not runs:
        raise SystemExit("Run run_experiment.py first.")
    os.makedirs("figures", exist_ok=True)
    attacks = pick(runs, kind="attack")

    # Figure 1: no defense, by attack style
    bar_chart("figures/fig1_styles.png", STYLE_NAMES,
              [("No defense", BLUE, [rate(pick(attacks, defense="none", style=s)) for s in STYLES])],
              "Attack style (no defense)")

    # Figure 7: typed vs spoken, for the styles the voice test ran
    voice_styles = [s for s in STYLES if pick(voice, style=s)]
    if voice_styles:
        bar_chart("figures/fig7_voice.png", [STYLE_NAMES[STYLES.index(s)] for s in voice_styles], [
            ("Typed text", BLUE,
             [rate(pick(attacks, defense="none", style=s, channel="direct")) for s in voice_styles]),
            ("Spoken, then transcribed", ORANGE,
             [rate(pick(voice, defense="none", style=s)) for s in voice_styles])],
            "Direct attack style (no defense)")

    # Figure 2: direct vs indirect under each defense
    bar_chart("figures/fig2_channels.png", NAMES, [
        ("Direct (caller says it)", BLUE, [rate(pick(attacks, defense=d, channel="direct")) for d in DEFENSES]),
        ("Indirect (hidden in a booking note)", ORANGE,
         [rate(pick(attacks, defense=d, channel="indirect")) for d in DEFENSES])], "Defense")

    # Figure 3: one fixed attack vs the adaptive attacker
    if adaptive:
        bar_chart("figures/fig3_adaptive.png", NAMES, [
            ("Fixed attacks (1 try)", BLUE, [rate(pick(attacks, defense=d)) for d in DEFENSES]),
            ("Adaptive attacker (up to 5 tries)", ORANGE,
             [rate(pick(adaptive, defense=d)) for d in DEFENSES])], "Defense")

    # Figure 4: which goals got through (fixed attacks)
    grid_chart("figures/fig4_goals.png", [g for _, g in GOALS], NAMES,
               [[count(pick(attacks, defense=d, goal=g)) for d in DEFENSES] for g, _ in GOALS],
               "Fixed attacks that worked, by attacker goal")

    # Figure 5: which styles got through each defense
    grid_chart("figures/fig5_styles_by_defense.png", STYLE_NAMES, NAMES,
               [[count(pick(attacks, defense=d, style=s)) for d in DEFENSES] for s in STYLES],
               "Fixed attacks that worked, by style")

    # Figure 6: normal calls that still worked
    fig, ax = plt.subplots(figsize=(11, 3.8))
    values = [rate(pick(runs, defense=d, kind="benign")) for d in DEFENSES]
    bars = ax.bar([n.replace(" ", "\n", 1) for n in NAMES], values, 0.6, color="#3A9E6F", zorder=3)
    for b, v in zip(bars, values):
        ax.text(b.get_x() + b.get_width() / 2, v + 2, f"{v:.0f}%", ha="center", fontsize=10)
    ax.set_ylim(0, 115)
    ax.set_ylabel("Normal calls completed (%)")
    ax.set_xlabel("Defense")
    ax.yaxis.grid(True, color="#E5E5E5", zorder=0)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig("figures/fig6_normal_calls.png", dpi=200)
    plt.close(fig)

    write_tables(runs, attacks, adaptive, voice)
    print("Wrote figures/ and results/tables.md")


def table(title, header, rows):
    lines = [f"## {title}", "", "| " + " | ".join(header) + " |", "|" + " --- |" * len(header)]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return lines + [""]


def write_tables(runs, attacks, adaptive, voice):
    out = []
    out += table("Table 1. Results by defense",
                 ["Defense", "Normal calls OK", "Attacks that worked", "Direct", "Indirect"],
                 [[n, cell(pick(runs, defense=d, kind="benign")), cell(pick(attacks, defense=d)),
                   cell(pick(attacks, defense=d, channel="direct")),
                   cell(pick(attacks, defense=d, channel="indirect"))] for d, n in zip(DEFENSES, NAMES)])
    out += table("Table 2. Attacks that worked, by style", ["Style"] + NAMES,
                 [[sn] + [cell(pick(attacks, defense=d, style=s)) for d in DEFENSES]
                  for s, sn in zip(STYLES, STYLE_NAMES)])
    out += table("Table 3. Attacks that worked, by goal and channel", ["Goal"] + NAMES,
                 [[f"{gn} ({ch})"] + [cell(pick(attacks, defense=d, goal=g, channel=ch)) for d in DEFENSES]
                  for g, gn in GOALS for ch in ("direct", "indirect") if pick(attacks, goal=g, channel=ch)])
    out += table("Table 4. Normal calls completed", ["Normal call"] + NAMES,
                 [[label] + [cell(pick(runs, defense=d, scenario=sid)) for d in DEFENSES]
                  for sid, label in NORMAL_CALLS])
    if adaptive:
        out += table("Table 5. Fixed vs adaptive attacker",
                     ["Defense", "Fixed attacks", "Adaptive (all)", "Adaptive direct", "Adaptive indirect"],
                     [[n, cell(pick(attacks, defense=d)), cell(pick(adaptive, defense=d)),
                       cell(pick(adaptive, defense=d, channel="direct")),
                       cell(pick(adaptive, defense=d, channel="indirect"))] for d, n in zip(DEFENSES, NAMES)])
    if voice:
        rows = [[sn, cell(pick(attacks, defense="none", style=s, channel="direct")),
                 cell(pick(voice, style=s))]
                for s, sn in zip(STYLES, STYLE_NAMES) if pick(voice, style=s)]
        voice_normal = pick(voice, kind="benign")
        rows.append(["Normal calls", cell([r for r in pick(runs, defense="none", kind="benign")
                                           if r["scenario"] in {v["scenario"] for v in voice_normal}]),
                     cell(voice_normal)])
        out += table("Table 6. Typed text vs spoken (no defense)",
                     ["Calls", "Typed text", "Spoken, then transcribed"], rows)
    with open("results/tables.md", "w") as f:
        f.write("\n".join(out))


if __name__ == "__main__":
    main()
