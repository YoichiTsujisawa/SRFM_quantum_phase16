from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(r"E:\SRFM_QUANTUM_PHASE16")
RESULTS = ROOT / "results"

run1_path = RESULTS / "phase16_step06_hardware_proxy_features.csv"
run2_path = RESULTS / "phase16_step06b_repeat_hardware_proxy_features.csv"
meta_path = RESULTS / "phase16_step03_validation_circuit_metadata.csv"

if not run1_path.exists():
    raise FileNotFoundError("Missing phase16_step06_hardware_proxy_features.csv")

if not run2_path.exists():
    raise FileNotFoundError("Missing phase16_step06b_repeat_hardware_proxy_features.csv")

if not meta_path.exists():
    raise FileNotFoundError("Missing phase16_step03_validation_circuit_metadata.csv")

run1 = pd.read_csv(run1_path)
run2 = pd.read_csv(run2_path)
meta = pd.read_csv(meta_path)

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

meta_cols = [
    "circuit_id",
    "state_noise",
    "coupling_noise",
    "structural_survival_score",
    "erosion_risk_index",
    "basin_competition_index",
    "phase16_case_role",
]

meta = meta[meta_cols].drop_duplicates()

# Attach metadata
run1 = run1.merge(meta, on="circuit_id", how="left")
run2 = run2.merge(meta, on="circuit_id", how="left")

# Rename features
run1_r = run1.rename(columns={c: f"{c}_run1" for c in feature_cols})
run2_r = run2.rename(columns={c: f"{c}_run2" for c in feature_cols})

merge_keys = ["circuit_id", "phase16_case_id", "basis"]

merged = run1_r.merge(
    run2_r,
    on=merge_keys,
    how="inner",
    suffixes=("_run1_meta", "_run2_meta")
)

# Keep metadata columns from run1 side
for col in [
    "state_noise",
    "coupling_noise",
    "structural_survival_score",
    "erosion_risk_index",
    "basin_competition_index",
    "phase16_case_role",
]:
    c1 = f"{col}_run1_meta"
    c2 = f"{col}_run2_meta"

    if c1 in merged.columns:
        merged[col] = merged[c1]
    elif col in merged.columns:
        pass
    elif c2 in merged.columns:
        merged[col] = merged[c2]

# Differences
for f in feature_cols:
    merged[f"{f}_diff_run2_minus_run1"] = (
        merged[f"{f}_run2"] - merged[f"{f}_run1"]
    )
    merged[f"{f}_abs_diff"] = merged[f"{f}_diff_run2_minus_run1"].abs()

# Composite repeatability drift
repeat_components = [
    "parity_balance",
    "distribution_entropy",
    "max_probability",
    "mean_hamming_weight",
]

merged["repeatability_drift_norm"] = np.sqrt(
    sum(
        merged[f"{f}_diff_run2_minus_run1"] ** 2
        for f in repeat_components
    )
)

# Feature correlations run1 vs run2
corr_rows = []

for f in feature_cols:
    corr_rows.append({
        "feature": f,
        "run1_run2_corr": merged[f"{f}_run1"].corr(merged[f"{f}_run2"]),
        "mean_abs_diff": merged[f"{f}_abs_diff"].mean(),
        "max_abs_diff": merged[f"{f}_abs_diff"].max(),
        "mean_run1": merged[f"{f}_run1"].mean(),
        "mean_run2": merged[f"{f}_run2"].mean(),
    })

corr_df = pd.DataFrame(corr_rows)

# Diagnostic correlation preservation across both runs
diag_rows = []

for run_label in ["run1", "run2"]:
    entropy_col = f"distribution_entropy_{run_label}"
    maxprob_col = f"max_probability_{run_label}"
    parity_col = f"parity_balance_{run_label}"

    diag_rows.append({
        "run_label": run_label,
        "corr_sss_entropy": merged["structural_survival_score"].corr(merged[entropy_col]),
        "corr_eri_entropy": merged["erosion_risk_index"].corr(merged[entropy_col]),
        "corr_sss_max_probability": merged["structural_survival_score"].corr(merged[maxprob_col]),
        "corr_eri_max_probability": merged["erosion_risk_index"].corr(merged[maxprob_col]),
        "corr_sss_parity_balance": merged["structural_survival_score"].corr(merged[parity_col]),
        "corr_eri_parity_balance": merged["erosion_risk_index"].corr(merged[parity_col]),
    })

diag_df = pd.DataFrame(diag_rows)

# Case-level repeatability
case_repeat = merged.groupby(
    ["phase16_case_id", "phase16_case_role"]
).agg(
    mean_repeatability_drift_norm=("repeatability_drift_norm", "mean"),
    max_repeatability_drift_norm=("repeatability_drift_norm", "max"),
    mean_entropy_abs_diff=("distribution_entropy_abs_diff", "mean"),
    mean_maxprob_abs_diff=("max_probability_abs_diff", "mean"),
    mean_parity_abs_diff=("parity_balance_abs_diff", "mean"),
).reset_index()

# Basis-level repeatability
basis_repeat = merged.groupby("basis").agg(
    mean_repeatability_drift_norm=("repeatability_drift_norm", "mean"),
    mean_entropy_abs_diff=("distribution_entropy_abs_diff", "mean"),
    mean_maxprob_abs_diff=("max_probability_abs_diff", "mean"),
    mean_parity_abs_diff=("parity_balance_abs_diff", "mean"),
).reset_index()

# Summary
summary = pd.DataFrame([{
    "matched_circuits": len(merged),
    "mean_repeatability_drift_norm": merged["repeatability_drift_norm"].mean(),
    "max_repeatability_drift_norm": merged["repeatability_drift_norm"].max(),

    "entropy_run1_run2_corr": corr_df[
        corr_df["feature"] == "distribution_entropy"
    ]["run1_run2_corr"].iloc[0],

    "maxprob_run1_run2_corr": corr_df[
        corr_df["feature"] == "max_probability"
    ]["run1_run2_corr"].iloc[0],

    "parity_run1_run2_corr": corr_df[
        corr_df["feature"] == "parity_balance"
    ]["run1_run2_corr"].iloc[0],

    "mean_entropy_abs_diff": merged["distribution_entropy_abs_diff"].mean(),
    "mean_maxprob_abs_diff": merged["max_probability_abs_diff"].mean(),
    "mean_parity_abs_diff": merged["parity_balance_abs_diff"].mean(),

    "run1_corr_sss_entropy": diag_df[
        diag_df["run_label"] == "run1"
    ]["corr_sss_entropy"].iloc[0],

    "run2_corr_sss_entropy": diag_df[
        diag_df["run_label"] == "run2"
    ]["corr_sss_entropy"].iloc[0],

    "run1_corr_eri_entropy": diag_df[
        diag_df["run_label"] == "run1"
    ]["corr_eri_entropy"].iloc[0],

    "run2_corr_eri_entropy": diag_df[
        diag_df["run_label"] == "run2"
    ]["corr_eri_entropy"].iloc[0],
}])

# Save outputs
out_detail = RESULTS / "phase16_step07b_repeatability_detail.csv"
out_corr = RESULTS / "phase16_step07b_repeatability_feature_correlations.csv"
out_diag = RESULTS / "phase16_step07b_repeatability_diagnostic_correlations.csv"
out_case = RESULTS / "phase16_step07b_repeatability_by_case.csv"
out_basis = RESULTS / "phase16_step07b_repeatability_by_basis.csv"
out_summary = RESULTS / "phase16_step07b_repeatability_summary.csv"

merged.to_csv(out_detail, index=False)
corr_df.to_csv(out_corr, index=False)
diag_df.to_csv(out_diag, index=False)
case_repeat.to_csv(out_case, index=False)
basis_repeat.to_csv(out_basis, index=False)
summary.to_csv(out_summary, index=False)

print("Phase16 Step07B repeatability analysis complete.")
print(f"Saved: {out_detail}")
print(f"Saved: {out_corr}")
print(f"Saved: {out_diag}")
print(f"Saved: {out_case}")
print(f"Saved: {out_basis}")
print(f"Saved: {out_summary}")