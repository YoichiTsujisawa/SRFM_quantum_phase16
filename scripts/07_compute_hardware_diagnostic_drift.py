from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(r"E:\SRFM_QUANTUM_PHASE16")
RESULTS = ROOT / "results"

sim_path = RESULTS / "phase16_step04_simulation_proxy_features.csv"
hw_path = RESULTS / "phase16_step06_hardware_proxy_features.csv"
meta_path = RESULTS / "phase16_step03_validation_circuit_metadata.csv"

if not sim_path.exists():
    raise FileNotFoundError("Missing phase16_step04_simulation_proxy_features.csv")

if not hw_path.exists():
    raise FileNotFoundError("Missing phase16_step06_hardware_proxy_features.csv")

if not meta_path.exists():
    raise FileNotFoundError("Missing phase16_step03_validation_circuit_metadata.csv")

sim_df = pd.read_csv(sim_path)
hw_df = pd.read_csv(hw_path)
meta_df = pd.read_csv(meta_path)

# ============================================================
# Merge metadata back into hardware table
# ============================================================

meta_cols = [
    "circuit_id",
    "state_noise",
    "coupling_noise",
    "structural_survival_score",
    "erosion_risk_index",
    "basin_competition_index",
    "phase16_case_role",
]

meta_merge = meta_df[meta_cols].drop_duplicates()

hw_df = hw_df.merge(
    meta_merge,
    on="circuit_id",
    how="left"
)

# ============================================================
# Build comparison tables
# ============================================================

feature_cols = [
    "p0000",
    "p1111",
    "parity_even",
    "parity_odd",
    "parity_balance",
    "mean_hamming_weight",
    "distribution_entropy",
    "max_probability",
]

ideal_df = sim_df[
    sim_df["simulation_type"] == "ideal"
].copy()

noisy_df = sim_df[
    sim_df["simulation_type"] == "noisy_aer"
].copy()

ideal_df = ideal_df.rename(columns={
    c: f"{c}_ideal" for c in feature_cols
})

noisy_df = noisy_df.rename(columns={
    c: f"{c}_noisy" for c in feature_cols
})

hw_df = hw_df.rename(columns={
    c: f"{c}_hardware" for c in feature_cols
})

merge_keys = ["circuit_id", "phase16_case_id", "basis"]

merged = ideal_df.merge(
    noisy_df,
    on=merge_keys,
    how="inner"
)

merged = merged.merge(
    hw_df,
    on=merge_keys,
    how="inner"
)

# ============================================================
# Drift calculations
# ============================================================

for feature in feature_cols:
    merged[f"{feature}_drift_hw_vs_ideal"] = (
        merged[f"{feature}_hardware"] -
        merged[f"{feature}_ideal"]
    )

    merged[f"{feature}_drift_hw_vs_noisy"] = (
        merged[f"{feature}_hardware"] -
        merged[f"{feature}_noisy"]
    )

# Composite drift norm
drift_components = [
    "parity_balance",
    "distribution_entropy",
    "max_probability",
    "mean_hamming_weight",
]

merged["hardware_diagnostic_drift_norm_vs_ideal"] = np.sqrt(
    sum(
        merged[f"{f}_drift_hw_vs_ideal"] ** 2
        for f in drift_components
    )
)

merged["hardware_diagnostic_drift_norm_vs_noisy"] = np.sqrt(
    sum(
        merged[f"{f}_drift_hw_vs_noisy"] ** 2
        for f in drift_components
    )
)

# ============================================================
# Correlation preservation
# ============================================================

corr_rows = []

for label, prefix in [
    ("ideal", "_ideal"),
    ("noisy", "_noisy"),
    ("hardware", "_hardware"),
]:

    entropy_col = f"distribution_entropy{prefix}"
    maxprob_col = f"max_probability{prefix}"

    try:
        corr_sss_entropy = merged[
            "structural_survival_score"
        ].corr(merged[entropy_col])

        corr_eri_entropy = merged[
            "erosion_risk_index"
        ].corr(merged[entropy_col])

        corr_sss_maxprob = merged[
            "structural_survival_score"
        ].corr(merged[maxprob_col])

        corr_eri_maxprob = merged[
            "erosion_risk_index"
        ].corr(merged[maxprob_col])

    except Exception:
        corr_sss_entropy = np.nan
        corr_eri_entropy = np.nan
        corr_sss_maxprob = np.nan
        corr_eri_maxprob = np.nan

    corr_rows.append({
        "system": label,
        "corr_sss_entropy": corr_sss_entropy,
        "corr_eri_entropy": corr_eri_entropy,
        "corr_sss_max_probability": corr_sss_maxprob,
        "corr_eri_max_probability": corr_eri_maxprob,
    })

corr_df = pd.DataFrame(corr_rows)

# ============================================================
# Basis sensitivity
# ============================================================

basis_rows = []

for case_id in merged["phase16_case_id"].unique():
    sub = merged[merged["phase16_case_id"] == case_id]

    if len(sub) < 2:
        continue

    zb = sub[sub["basis"] == "z"]
    xb = sub[sub["basis"] == "x"]

    if len(zb) == 0 or len(xb) == 0:
        continue

    zb = zb.iloc[0]
    xb = xb.iloc[0]

    basis_rows.append({
        "phase16_case_id": case_id,
        "entropy_basis_gap_hw": (
            xb["distribution_entropy_hardware"] -
            zb["distribution_entropy_hardware"]
        ),
        "parity_basis_gap_hw": (
            xb["parity_balance_hardware"] -
            zb["parity_balance_hardware"]
        ),
        "maxprob_basis_gap_hw": (
            xb["max_probability_hardware"] -
            zb["max_probability_hardware"]
        ),
    })

basis_df = pd.DataFrame(basis_rows)

# ============================================================
# Save outputs
# ============================================================

out_drift = RESULTS / "phase16_step07_hardware_diagnostic_drift.csv"
merged.to_csv(out_drift, index=False)

out_corr = RESULTS / "phase16_step07_correlation_preservation.csv"
corr_df.to_csv(out_corr, index=False)

out_basis = RESULTS / "phase16_step07_basis_sensitivity.csv"
basis_df.to_csv(out_basis, index=False)

summary = pd.DataFrame([{
    "mean_hw_drift_vs_ideal":
        merged["hardware_diagnostic_drift_norm_vs_ideal"].mean(),

    "max_hw_drift_vs_ideal":
        merged["hardware_diagnostic_drift_norm_vs_ideal"].max(),

    "mean_hw_drift_vs_noisy":
        merged["hardware_diagnostic_drift_norm_vs_noisy"].mean(),

    "max_hw_drift_vs_noisy":
        merged["hardware_diagnostic_drift_norm_vs_noisy"].max(),

    "hardware_corr_sss_entropy":
        corr_df[corr_df["system"] == "hardware"][
            "corr_sss_entropy"
        ].iloc[0],

    "hardware_corr_eri_entropy":
        corr_df[corr_df["system"] == "hardware"][
            "corr_eri_entropy"
        ].iloc[0],
}])

out_summary = RESULTS / "phase16_step07_drift_summary.csv"
summary.to_csv(out_summary, index=False)

print("Phase16 Step07 complete.")
print(f"Saved: {out_drift}")
print(f"Saved: {out_corr}")
print(f"Saved: {out_basis}")
print(f"Saved: {out_summary}")