"""Figures for the Project 2 report and slides (TTU red / black palette)."""

import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from bv_core import DEMO_SECRET, bv_circuit, classical_query_circuit

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)

RED, BLACK, GRAY, LIGHT = "#CC0000", "#000000", "#7F7F7F", "#D9D9D9"
plt.rcParams.update({
    "font.family": "Liberation Sans", "font.size": 11,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#404040", "axes.labelcolor": "#262626",
    "xtick.color": "#404040", "ytick.color": "#404040",
    "mathtext.fontset": "stix",
})

sim = json.load(open(os.path.join(RES, "sim_results.json")))
hw_path = os.path.join(RES, "hw_results.json")
hw = json.load(open(hw_path)) if os.path.exists(hw_path) else None


def save(fig, name):
    fig.savefig(os.path.join(FIG, name), dpi=250, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------- circuit diagrams ----------
CIRC_STYLE = {
    "displaycolor": {
        "h": [RED, "#FFFFFF"], "x": ["#404040", "#FFFFFF"],
        "cx": [BLACK, "#FFFFFF"], "measure": ["#7F7F7F", "#FFFFFF"],
    },
    "fontsize": 13, "subfontsize": 10, "barrierfacecolor": "#E6E6E6",
    "linecolor": BLACK, "creglinecolor": "#7F7F7F", "textcolor": BLACK,
    "gatetextcolor": "#FFFFFF", "backgroundcolor": "#FFFFFF",
}

fig = bv_circuit(DEMO_SECRET).draw("mpl", style=CIRC_STYLE, plot_barriers=True,
                                   cregbundle=True, initial_state=True)
save(fig, "circuit_bv_1011.png")

fig = classical_query_circuit(DEMO_SECRET, 1).draw("mpl", style=CIRC_STYLE, cregbundle=True,
                                                   initial_state=True)
save(fig, "circuit_classical_1011_bit1.png")

# ---------- phase pattern after the oracle ----------
amps = sim["walkthrough"]["after_oracle"]
keys = list(amps.keys())
vals = [amps[k] for k in keys]
fig, ax = plt.subplots(figsize=(8.0, 3.0))
ax.bar(range(len(keys)), vals, color=[RED if v < 0 else BLACK for v in vals], width=0.7)
ax.axhline(0, color="#404040", lw=0.8)
ax.set_xticks(range(len(keys)))
ax.set_xticklabels(keys, rotation=60, fontsize=9, family="Liberation Mono")
ax.set_ylim(-0.33, 0.33)
ax.set_yticks([-0.25, 0, 0.25])
ax.set_ylabel(r"Amplitude of $|x\rangle$")
ax.set_xlabel("Query register state x")
ax.text(len(keys) - 0.5, 0.29, "black: s·x = 0 (+)   red: s·x = 1 (−)",
        ha="right", fontsize=9, color="#404040")
save(fig, "phase_pattern_1011.png")


# ---------- histograms ----------
def top_counts(counts, keep=5):
    items = sorted(counts.items(), key=lambda kv: -kv[1])
    top = items[:keep]
    rest = sum(v for _, v in items[keep:])
    if rest:
        top.append(("other", rest))
    return top


def histogram_grid(source, title_tag, name):
    secrets = sim["secrets"]
    fig, axes = plt.subplots(2, 2, figsize=(9.0, 6.0))
    for ax, s in zip(axes.flat, secrets):
        counts = source[s]["counts"] if "counts" in source[s] else source[s]
        total = sum(counts.values())
        top = top_counts(counts)
        labels = [k for k, _ in top]
        probs = [v / total for _, v in top]
        colors = [RED if k == s else (LIGHT if k == "other" else GRAY) for k in labels]
        ax.bar(range(len(labels)), probs, color=colors, width=0.65)
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=30 if len(s) > 4 else 0, fontsize=9,
                           family="Liberation Mono")
        ax.set_ylim(0, 1.12)
        ax.set_xlim(-0.6, 5.6)
        ax.set_title(f"s = {s}  (n = {len(s)})", fontsize=11)
        ax.set_ylabel("Probability")
        p = counts.get(s, 0) / total
        ax.text(0, min(p, 1.0) + 0.03, f"{p:.3f}", ha="center", fontsize=9, color=RED)
    fig.suptitle(title_tag, fontsize=12)
    fig.tight_layout()
    save(fig, name)


histogram_grid(sim["ideal"], "Ideal simulation (AerSimulator, 1,024 shots)", "hist_ideal.png")
histogram_grid(sim["noisy"], "Noisy simulation (ibm_marrakesh noise model, 1,024 shots)",
               "hist_noisy.png")
if hw:
    histogram_grid(hw["bv"], f"{hw['backend']} hardware (1,024 shots)", "hist_hardware.png")

# ---------- success probability vs n ----------
ns = [len(s) for s in sim["secrets"]]
fig, ax = plt.subplots(figsize=(6.0, 3.6))
ax.plot(ns, [1.0] * len(ns), "o-", color=GRAY, label="Ideal simulation")
ax.plot(ns, [sim["noisy"][s]["success"] for s in sim["secrets"]], "s-", color=BLACK,
        label="Noisy simulation")
if hw:
    ax.plot(ns, [hw["bv"][s]["success"] for s in sim["secrets"]], "D-", color=RED,
            label=f"{hw['backend']} hardware")
ax.set_xticks(ns)
ax.set_xlabel("Secret length n (bits)")
ax.set_ylabel("P(measure s)")
ax.set_ylim(0.80, 1.02)
ax.grid(axis="y", color="#E6E6E6")
ax.legend(frameon=False, fontsize=9, loc="lower left")
save(fig, "success_vs_n.png")

# ---------- query count ----------
n_axis = list(range(1, 17))
fig, ax = plt.subplots(figsize=(6.0, 3.4))
ax.plot(n_axis, n_axis, "o-", color=BLACK, ms=4, label="Classical: n queries")
ax.plot(n_axis, [1] * len(n_axis), "o-", color=RED, ms=4, label="Bernstein-Vazirani: 1 query")
ax.set_xlabel("Secret length n (bits)")
ax.set_ylabel("Oracle queries needed")
ax.set_yticks([1, 4, 8, 12, 16])
ax.set_xticks([1, 4, 8, 12, 16])
ax.grid(axis="y", color="#E6E6E6")
ax.legend(frameon=False, fontsize=9, loc="upper left")
save(fig, "queries_vs_n.png")
print("figures written to", FIG)
