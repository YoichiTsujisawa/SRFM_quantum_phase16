from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(r"E:\SRFM_QUANTUM_PHASE16")
RESULTS = ROOT / "results"

input_path = RESULTS / "phase16_step01_diagnostic_landscape_import.csv"
if not input_path.exists():
    raise FileNotFoundError("Run 01_import_phase15_diagnostic_landscape.py first.")

df = pd.read_csv(input_path)

# Flexible column detection
sss_col = "structural_survival_score"
eri_col = "erosion_risk_index"
bci_col = "basin_competition_index"

if "diagnostic_regime" in df.columns:
    regime_col = "diagnostic_regime"
elif "phase15_diagnostic_regime" in df.columns:
    regime_col = "phase15_diagnostic_regime"
else:
    raise ValueError("No diagnostic regime column found.")

for col in [sss_col, eri_col, regime_col]:
    if col not in df.columns:
        raise ValueError(f"Required column missing: {col}")

if bci_col not in df.columns:
    df[bci_col] = np.nan

selected = []

def add_case(row, case_role, rationale):
    d = row.to_dict()
    d["phase16_case_role"] = case_role
    d["selection_rationale"] = rationale
    selected.append(d)

# A. Deep survival anchor
deep = df[df[regime_col] == "deep_survival_structure"]
if len(deep) > 0:
    row = deep.sort_values([sss_col, eri_col], ascending=[False, True]).iloc[0]
else:
    row = df.sort_values([sss_col, eri_col], ascending=[False, True]).iloc[0]

add_case(row, "deep_survival_anchor", "Highest survival / lowest erosion reference point.")

# B. Stable partial retention
partial = df[df[regime_col] == "stable_partial_retention"]
if len(partial) > 0:
    target_sss = partial[sss_col].median()
    row = partial.iloc[(partial[sss_col] - target_sss).abs().argsort().iloc[0]]
    add_case(row, "stable_partial_retention", "Representative partial-retention diagnostic state.")

# C. Metastable redistribution typical
meta = df[df[regime_col] == "metastable_redistribution_zone"].copy()
if len(meta) > 0:
    mean_sss = meta[sss_col].mean()
    mean_eri = meta[eri_col].mean()
    meta["_dist"] = ((meta[sss_col] - mean_sss) ** 2 + (meta[eri_col] - mean_eri) ** 2) ** 0.5
    row = meta.sort_values("_dist").iloc[0].drop(labels=["_dist"])
    add_case(row, "metastable_redistribution_typical", "Closest point to mean metastable redistribution behavior.")

# D. Max ERI point
row = df.sort_values(eri_col, ascending=False).iloc[0]
add_case(row, "max_erosion_risk_point", "Maximum Phase15 erosion-risk condition.")

# E. Min ERI / survival anchor
row = df.sort_values([eri_col, sss_col], ascending=[True, False]).iloc[0]
add_case(row, "min_erosion_survival_anchor", "Lowest erosion-risk survival reference point.")

# F. High BCI point
if df[bci_col].notna().any():
    row = df.sort_values(bci_col, ascending=False).iloc[0]
    add_case(row, "high_basin_competition_point", "Highest basin-competition condition.")
else:
    row = df.sort_values(eri_col, ascending=False).iloc[1]
    add_case(row, "high_competition_proxy_point", "BCI unavailable; high-ERI proxy selected.")

# G/H optional metastable spread points
if len(meta) > 0:
    for role, q in [
        ("metastable_low_erosion_edge", 0.25),
        ("metastable_high_erosion_edge", 0.75),
    ]:
        target = meta[eri_col].quantile(q)
        row = meta.iloc[(meta[eri_col] - target).abs().argsort().iloc[0]]
        if "_dist" in row.index:
            row = row.drop(labels=["_dist"])
        add_case(row, role, f"Metastable redistribution point near ERI quantile {q}.")

selected_df = pd.DataFrame(selected)

# Deduplicate by noise coordinates
selected_df = selected_df.drop_duplicates(
    subset=["state_noise", "coupling_noise"],
    keep="first"
).reset_index(drop=True)

selected_df.insert(0, "phase16_case_id", [
    f"phase16_case_{i+1:02d}" for i in range(len(selected_df))
])

out_cases = RESULTS / "phase16_step02_selected_hardware_cases.csv"
selected_df.to_csv(out_cases, index=False)

summary = selected_df.groupby("phase16_case_role").size().reset_index(name="count")
summary.loc[len(summary)] = ["TOTAL_SELECTED_CASES", len(selected_df)]

out_summary = RESULTS / "phase16_step02_case_selection_summary.csv"
summary.to_csv(out_summary, index=False)

print("Phase16 Step02 complete.")
print(f"Regime column used: {regime_col}")
print(f"Selected cases: {len(selected_df)}")
print(f"Saved: {out_cases}")
print(f"Saved: {out_summary}")