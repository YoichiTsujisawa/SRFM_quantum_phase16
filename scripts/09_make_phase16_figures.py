from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

ROOT = Path(r"E:\SRFM_QUANTUM_PHASE16")
RESULTS = ROOT / "results"
FIG_DIR = ROOT / "paper" / "figures"

FIG_DIR.mkdir(parents=True, exist_ok=True)

# Existing Phase16 files
drift_path = RESULTS / "phase16_step07_hardware_diagnostic_drift.csv"
corr_path = RESULTS / "phase16_step07_correlation_preservation.csv"
repeat_detail_path = RESULTS / "phase16_step07b_repeatability_detail.csv"
basis_detail_path = RESULTS / "phase16_step08_basis_sensitivity_detail.csv"
basis_role_path = RESULTS / "phase16_step08_basis_sensitivity_by_role.csv"

for path in [
    drift_path,
    corr_path,
    repeat_detail_path,
    basis_detail_path,
    basis_role_path,
]:
    if not path.exists():
        raise FileNotFoundError(f"Missing required file: {path}")

drift = pd.read_csv(drift_path)
corr = pd.read_csv(corr_path)
repeat_detail = pd.read_csv(repeat_detail_path)
basis_detail = pd.read_csv(basis_detail_path)
basis_role = pd.read_csv(basis_role_path)

manifest_rows = []

def short_case_id(x):
    return str(x).replace("phase16_case_", "c")

def save_fig(fig, filename, title, purpose):
    out = FIG_DIR / filename
    fig.tight_layout()
    fig.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)
    manifest_rows.append({
        "figure_file": filename,
        "title": title,
        "purpose": purpose,
        "path": str(out),
    })
    print(f"Saved: {out}")

def add_regression_line(ax, x, y):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    mask = np.isfinite(x) & np.isfinite(y)

    if mask.sum() < 2:
        return np.nan

    coef = np.polyfit(x[mask], y[mask], 1)
    xs = np.linspace(x[mask].min(), x[mask].max(), 100)
    ys = coef[0] * xs + coef[1]
    ax.plot(xs, ys, linestyle="--", linewidth=1.5)

    return np.corrcoef(x[mask], y[mask])[0, 1]

# ============================================================
# Figure 1: validation pipeline
# ============================================================

fig, ax = plt.subplots(figsize=(12, 4))

steps = [
    "Phase15\nlandscape",
    "Selected\ncases",
    "4-qubit\nproxy",
    "Ideal / noisy\nbaseline",
    "IBM\nhardware",
    "Drift\nrepeatability\nbasis",
]

x = np.arange(len(steps))
y = np.zeros(len(steps))

ax.scatter(x, y, s=1100)

for i, label in enumerate(steps):
    ax.text(x[i], y[i], label, ha="center", va="center", fontsize=9)

for i in range(len(steps) - 1):
    ax.annotate(
        "",
        xy=(x[i + 1] - 0.35, y[i + 1]),
        xytext=(x[i] + 0.35, y[i]),
        arrowprops=dict(arrowstyle="->", lw=1.8),
    )

ax.set_title("Phase16 Hardware-Constrained Diagnostic Validation Pipeline")
ax.set_xlim(-0.8, len(steps) - 0.2)
ax.set_ylim(-1, 1)
ax.axis("off")

save_fig(
    fig,
    "figure1_phase16_validation_pipeline.png",
    "Phase16 validation pipeline",
    "Conceptual pipeline from Phase15 diagnostics to IBM hardware validation.",
)

# ============================================================
# Figure 2A: correlation preservation bar
# ============================================================

fig, ax = plt.subplots(figsize=(8, 5))

systems = corr["system"].tolist()
idx = np.arange(len(systems))
width = 0.35

ax.bar(idx - width / 2, corr["corr_sss_entropy"], width, label="corr(SSS, entropy)")
ax.bar(idx + width / 2, corr["corr_eri_entropy"], width, label="corr(ERI, entropy)")

ax.axhline(0, linewidth=1)
ax.set_xticks(idx)
ax.set_xticklabels(systems)
ax.set_ylabel("Correlation")
ax.set_title("Diagnostic Correlation Preservation Across Execution Layers")
ax.legend()

save_fig(
    fig,
    "figure2a_correlation_preservation_bar.png",
    "Correlation preservation bar plot",
    "Directional preservation of SSS/ERI-to-entropy relations across execution layers.",
)

# Also save compatibility name
fig, ax = plt.subplots(figsize=(8, 5))
ax.bar(idx - width / 2, corr["corr_sss_entropy"], width, label="corr(SSS, entropy)")
ax.bar(idx + width / 2, corr["corr_eri_entropy"], width, label="corr(ERI, entropy)")
ax.axhline(0, linewidth=1)
ax.set_xticks(idx)
ax.set_xticklabels(systems)
ax.set_ylabel("Correlation")
ax.set_title("Diagnostic Correlation Preservation Across Execution Layers")
ax.legend()

save_fig(
    fig,
    "figure2_correlation_preservation.png",
    "Correlation preservation",
    "Compatibility copy of Figure2A.",
)

# ============================================================
# Figure 2B: SSS vs entropy scatter
# ============================================================

fig, axes = plt.subplots(1, 3, figsize=(14, 4), sharey=True)

systems_cols = [
    ("ideal", "distribution_entropy_ideal"),
    ("noisy", "distribution_entropy_noisy"),
    ("hardware", "distribution_entropy_hardware"),
]

for ax, (name, entropy_col) in zip(axes, systems_cols):
    ax.scatter(drift["structural_survival_score"], drift[entropy_col], s=45)

    r = add_regression_line(
        ax,
        drift["structural_survival_score"],
        drift[entropy_col],
    )

    ax.set_title(f"{name}\nr={r:.3f}")
    ax.set_xlabel("Phase15 SSS")
    ax.axhline(drift[entropy_col].mean(), linewidth=0.8, linestyle=":")

axes[0].set_ylabel("Distribution entropy")
fig.suptitle("SSS vs Entropy Across Execution Layers")

save_fig(
    fig,
    "figure2b_sss_vs_entropy_scatter.png",
    "SSS vs entropy scatter",
    "Scatter/regression view of SSS relation across ideal, noisy, and hardware execution.",
)

# ============================================================
# Figure 2C: ERI vs entropy scatter
# ============================================================

fig, axes = plt.subplots(1, 3, figsize=(14, 4), sharey=True)

for ax, (name, entropy_col) in zip(axes, systems_cols):
    ax.scatter(drift["erosion_risk_index"], drift[entropy_col], s=45)

    r = add_regression_line(
        ax,
        drift["erosion_risk_index"],
        drift[entropy_col],
    )

    ax.set_title(f"{name}\nr={r:.3f}")
    ax.set_xlabel("Phase15 ERI")
    ax.axhline(drift[entropy_col].mean(), linewidth=0.8, linestyle=":")

axes[0].set_ylabel("Distribution entropy")
fig.suptitle("ERI vs Entropy Across Execution Layers")

save_fig(
    fig,
    "figure2c_eri_vs_entropy_scatter.png",
    "ERI vs entropy scatter",
    "Scatter/regression view of ERI relation across ideal, noisy, and hardware execution.",
)

# ============================================================
# Figure 3: hardware drift with basis colors
# ============================================================

fig, ax = plt.subplots(figsize=(11, 5))

plot_df = drift.copy()
plot_df["short_label"] = (
    plot_df["phase16_case_id"].apply(short_case_id)
    + "_"
    + plot_df["basis"].astype(str).str.upper()
)

plot_df = plot_df.sort_values(["phase16_case_id", "basis"])

basis_colors = {
    "z": "tab:blue",
    "x": "tab:orange",
}

colors = [basis_colors.get(str(b).lower(), "gray") for b in plot_df["basis"]]

ax.bar(
    plot_df["short_label"],
    plot_df["hardware_diagnostic_drift_norm_vs_noisy"],
    color=colors,
)

ax.set_ylabel("Hardware drift norm vs noisy Aer")
ax.set_title("Hardware Diagnostic Drift Relative to Noisy Aer Baseline")
ax.tick_params(axis="x", rotation=45)

legend_handles = [
    Patch(color="tab:blue", label="Z basis"),
    Patch(color="tab:orange", label="X basis"),
]

ax.legend(handles=legend_handles, loc="upper right")

save_fig(
    fig,
    "figure3_hardware_drift_vs_noisy.png",
    "Hardware drift vs noisy Aer",
    "Case-level hardware drift with short labels and basis coloring.",
)

# ============================================================
# Figure 4: repeatability entropy with R + MAE
# ============================================================

fig, ax = plt.subplots(figsize=(6.5, 6.5))

x = repeat_detail["distribution_entropy_run1"]
y = repeat_detail["distribution_entropy_run2"]

r = np.corrcoef(x, y)[0, 1]
mae = np.mean(np.abs(x - y))

ax.scatter(x, y, s=55)

min_v = min(x.min(), y.min())
max_v = max(x.max(), y.max())

ax.plot([min_v, max_v], [min_v, max_v], linestyle="--", label="y = x")

ax.text(
    0.05,
    0.95,
    f"R = {r:.4f}\nMAE = {mae:.4f}",
    transform=ax.transAxes,
    ha="left",
    va="top",
    fontsize=11,
)

ax.set_xlabel("Run1 entropy")
ax.set_ylabel("Run2 entropy")
ax.set_title("IBM Hardware Repeatability: Entropy")
ax.legend()

save_fig(
    fig,
    "figure4_hardware_repeatability_entropy.png",
    "Hardware repeatability entropy",
    "Run1 vs Run2 entropy comparison with identity line, R, and MAE.",
)

# ============================================================
# Figure 5: basis sensitivity by case
# ============================================================

fig, ax = plt.subplots(figsize=(9, 5))

basis_plot = basis_detail.copy()
basis_plot["short_label"] = basis_plot["phase16_case_id"].apply(short_case_id)
basis_plot = basis_plot.sort_values("basis_sensitivity_norm")

ax.bar(
    basis_plot["short_label"],
    basis_plot["basis_sensitivity_norm"],
)

ax.set_ylabel("Basis sensitivity norm")
ax.set_xlabel("Case ID")
ax.set_title("Hardware Measurement-Basis Sensitivity by Case")

save_fig(
    fig,
    "figure5_basis_sensitivity_by_case.png",
    "Basis sensitivity by case",
    "Basis sensitivity magnitude using compact case labels.",
)

# Case label legend
case_legend = basis_detail[
    ["phase16_case_id", "phase16_case_role"]
].drop_duplicates().copy()

case_legend["short_case_id"] = case_legend["phase16_case_id"].apply(short_case_id)

case_legend = case_legend[
    ["short_case_id", "phase16_case_id", "phase16_case_role"]
].sort_values("short_case_id")

case_legend_path = RESULTS / "phase16_step09_case_label_legend.csv"
case_legend.to_csv(case_legend_path, index=False)

# ============================================================
# Figure 6: ERI vs entropy basis gap
# ============================================================

fig, ax = plt.subplots(figsize=(8, 5))

x = basis_detail["erosion_risk_index"]
y = basis_detail["distribution_entropy_basis_gap"]

ax.scatter(x, y, s=85)

for _, row in basis_detail.iterrows():
    ax.annotate(
        short_case_id(row["phase16_case_id"]),
        (row["erosion_risk_index"], row["distribution_entropy_basis_gap"]),
        fontsize=9,
        xytext=(5, 5),
        textcoords="offset points",
    )

r = add_regression_line(ax, x, y)

ax.axhline(0, linewidth=1)

ax.text(
    0.05,
    0.95,
    f"R = {r:.3f}",
    transform=ax.transAxes,
    ha="left",
    va="top",
    fontsize=11,
)

ax.set_xlabel("Phase15 Erosion Risk Index")
ax.set_ylabel("Entropy basis gap: X - Z")
ax.set_title("Erosion Risk vs Hardware Entropy Basis Gap")

save_fig(
    fig,
    "figure6_eri_vs_entropy_basis_gap.png",
    "ERI vs entropy basis gap",
    "Regression view of ERI relation to Z/X entropy deformation.",
)

# ============================================================
# Figure 7: role-level basis sensitivity
# ============================================================

fig, ax = plt.subplots(figsize=(10, 5))

role_plot = basis_role.sort_values("mean_basis_sensitivity_norm")

role_short = [
    r.replace("metastable_", "meta_")
     .replace("redistribution", "redist")
     .replace("erosion", "eros.")
     .replace("survival", "surv.")
     .replace("anchor", "anch.")
     .replace("competition", "comp.")
    for r in role_plot["phase16_case_role"]
]

ax.bar(
    role_short,
    role_plot["mean_basis_sensitivity_norm"],
)

ax.set_ylabel("Mean basis sensitivity norm")
ax.set_title("Role-Level Basis Sensitivity")
ax.tick_params(axis="x", rotation=45)

save_fig(
    fig,
    "figure7_role_level_basis_sensitivity.png",
    "Role-level basis sensitivity",
    "Supplemental role-level comparison of basis sensitivity.",
)

# ============================================================
# Figure manifest
# ============================================================

manifest = pd.DataFrame(manifest_rows)
manifest_path = RESULTS / "phase16_step09_figure_manifest.csv"
manifest.to_csv(manifest_path, index=False)

print("Phase16 Step09 improved figure generation complete.")
print(f"Figure manifest: {manifest_path}")
print(f"Case label legend: {case_legend_path}")