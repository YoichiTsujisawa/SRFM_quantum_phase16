from pathlib import Path
from datetime import datetime, timezone
import json
import time
import pandas as pd
import numpy as np

from qiskit import QuantumCircuit
from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2 as Sampler

ROOT = Path(r"E:\SRFM_QUANTUM_PHASE16")
RESULTS = ROOT / "results"
JOBS_DIR = ROOT / "hardware" / "jobs"
COUNTS_DIR = ROOT / "hardware" / "counts"

JOBS_DIR.mkdir(parents=True, exist_ok=True)
COUNTS_DIR.mkdir(parents=True, exist_ok=True)

SHOTS = 4096

job_plan_path = JOBS_DIR / "phase16_step05_ibm_job_plan.csv"
transpile_path = RESULTS / "phase16_step05_transpile_summary.csv"

if not job_plan_path.exists():
    raise FileNotFoundError("Run 05_prepare_ibm_runtime_jobs.py first.")

if not transpile_path.exists():
    raise FileNotFoundError("Missing phase16_step05_transpile_summary.csv")

job_plan = pd.read_csv(job_plan_path)
transpile_df = pd.read_csv(transpile_path)

if len(job_plan) == 0:
    raise RuntimeError("Job plan is empty.")

backend_name = job_plan["backend_name"].iloc[0]

print("Connecting to IBM Quantum Runtime...")
service = QiskitRuntimeService()
backend = service.backend(backend_name)

print(f"Backend: {backend_name}")
print(f"Circuits to submit: {len(job_plan)}")
print(f"Shots: {SHOTS}")

def extract_counts_from_sampler_result(result):
    """
    Robust extraction for SamplerV2 result formats.
    Returns a list of count dictionaries, one per circuit/pub.
    """

    all_counts = []

    # Most common SamplerV2 pattern:
    # result[i].data.meas.get_counts()
    try:
        for i in range(len(result)):
            pub_result = result[i]
            data = pub_result.data

            # Usually classical register is named "meas" or "c"
            for attr_name in ["meas", "c"]:
                if hasattr(data, attr_name):
                    bitarray = getattr(data, attr_name)
                    if hasattr(bitarray, "get_counts"):
                        all_counts.append(bitarray.get_counts())
                        break
            else:
                # Fallback: inspect data fields
                for name in dir(data):
                    if name.startswith("_"):
                        continue
                    obj = getattr(data, name)
                    if hasattr(obj, "get_counts"):
                        all_counts.append(obj.get_counts())
                        break

        if len(all_counts) > 0:
            return all_counts

    except Exception as e:
        print(f"[WARN] SamplerV2 standard extraction failed: {repr(e)}")

    # Fallback for older quasi distributions
    try:
        if hasattr(result, "quasi_dists"):
            for quasi in result.quasi_dists:
                counts = {
                    format(k, "04b") if isinstance(k, int) else str(k): int(round(v * SHOTS))
                    for k, v in quasi.items()
                }
                all_counts.append(counts)
            return all_counts
    except Exception as e:
        print(f"[WARN] quasi_dist extraction failed: {repr(e)}")

    raise RuntimeError("Could not extract counts from IBM Sampler result.")

def normalize_counts(counts, shots):
    all_states = [format(i, "04b") for i in range(16)]
    return {state: counts.get(state, 0) / shots for state in all_states}

def compute_proxy_features(prob):
    p0000 = prob.get("0000", 0.0)
    p1111 = prob.get("1111", 0.0)

    parity_even = 0.0
    parity_odd = 0.0
    mean_weight = 0.0

    for bit, p in prob.items():
        w = bit.count("1")
        mean_weight += w * p
        if w % 2 == 0:
            parity_even += p
        else:
            parity_odd += p

    parity_balance = parity_even - parity_odd

    probs = np.array(list(prob.values()), dtype=float)
    entropy = -np.sum([p * np.log2(p) for p in probs if p > 0])
    max_probability = max(prob.values())

    return {
        "p0000": p0000,
        "p1111": p1111,
        "parity_even": parity_even,
        "parity_odd": parity_odd,
        "parity_balance": parity_balance,
        "mean_hamming_weight": mean_weight,
        "distribution_entropy": entropy,
        "max_probability": max_probability,
    }

# Load circuits
circuits = []
circuit_rows = []

for _, row in job_plan.iterrows():
    qasm_path = Path(row["transpiled_qasm_path"])

    if not qasm_path.exists():
        raise FileNotFoundError(f"Missing transpiled QASM: {qasm_path}")

    qc = QuantumCircuit.from_qasm_file(str(qasm_path))
    circuits.append(qc)
    circuit_rows.append(row.to_dict())

print("Submitting IBM Runtime Sampler job...")

sampler = Sampler(mode=backend)
job = sampler.run(circuits, shots=SHOTS)

job_id = job.job_id()
submitted_utc = datetime.now(timezone.utc).isoformat()

print(f"Submitted job_id: {job_id}")

# Save submitted metadata immediately
submitted_plan = job_plan.copy()
submitted_plan["job_status"] = "submitted"
submitted_plan["job_id"] = job_id
submitted_plan["submitted_utc"] = submitted_utc

submitted_plan_path = JOBS_DIR / "phase16_step06_submitted_job_plan.csv"
submitted_plan.to_csv(submitted_plan_path, index=False)

manifest = {
    "phase": "SRFM Quantum Phase16",
    "step": "06_collect_ibm_hardware_results",
    "backend_name": backend_name,
    "job_id": job_id,
    "shots": SHOTS,
    "submitted_utc": submitted_utc,
    "circuits_submitted": len(circuits),
}

manifest_path = JOBS_DIR / "phase16_step06_submission_manifest.json"
manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

print("Waiting for job result...")
result = job.result()

completed_utc = datetime.now(timezone.utc).isoformat()
print("Job completed.")

counts_list = extract_counts_from_sampler_result(result)

if len(counts_list) != len(circuit_rows):
    raise RuntimeError(
        f"Result count mismatch: got {len(counts_list)}, expected {len(circuit_rows)}"
    )

count_rows = []
prob_rows = []
feature_rows = []
job_meta_rows = []

for row, counts in zip(circuit_rows, counts_list):
    circuit_id = row["circuit_id"]
    phase16_case_id = row["phase16_case_id"]
    basis = row["basis"]

    prob = normalize_counts(counts, SHOTS)
    features = compute_proxy_features(prob)

    counts_json_path = COUNTS_DIR / f"{circuit_id}_{backend_name}_{job_id}_counts.json"
    counts_json_path.write_text(json.dumps(counts, indent=2), encoding="utf-8")

    for bitstring, count in counts.items():
        count_rows.append({
            "job_id": job_id,
            "backend_name": backend_name,
            "circuit_id": circuit_id,
            "phase16_case_id": phase16_case_id,
            "basis": basis,
            "bitstring": bitstring,
            "count": count,
            "shots": SHOTS,
        })

    for bitstring, p in prob.items():
        prob_rows.append({
            "job_id": job_id,
            "backend_name": backend_name,
            "circuit_id": circuit_id,
            "phase16_case_id": phase16_case_id,
            "basis": basis,
            "bitstring": bitstring,
            "probability": p,
        })

    trans_match = transpile_df[transpile_df["circuit_id"] == circuit_id]
    if len(trans_match) > 0:
        trow = trans_match.iloc[0].to_dict()
    else:
        trow = {}

    feature_row = {
        "job_id": job_id,
        "backend_name": backend_name,
        "circuit_id": circuit_id,
        "phase16_case_id": phase16_case_id,
        "basis": basis,
        "shots": SHOTS,
        "completed_utc": completed_utc,
        "state_noise": row.get("state_noise", ""),
        "coupling_noise": row.get("coupling_noise", ""),
        "transpiled_depth": trow.get("transpiled_depth", ""),
        "transpiled_num_2q_gates": trow.get("transpiled_num_2q_gates", ""),
        "transpiled_2q_gate_types": trow.get("transpiled_2q_gate_types", ""),
    }
    feature_row.update(features)
    feature_rows.append(feature_row)

    job_meta_rows.append({
        "job_id": job_id,
        "backend_name": backend_name,
        "circuit_id": circuit_id,
        "phase16_case_id": phase16_case_id,
        "basis": basis,
        "shots": SHOTS,
        "submitted_utc": submitted_utc,
        "completed_utc": completed_utc,
        "counts_json_path": str(counts_json_path),
    })

counts_df = pd.DataFrame(count_rows)
probs_df = pd.DataFrame(prob_rows)
features_df = pd.DataFrame(feature_rows)
job_meta_df = pd.DataFrame(job_meta_rows)

out_meta = RESULTS / "phase16_step06_ibm_job_metadata.csv"
out_counts = RESULTS / "phase16_step06_hardware_counts.csv"
out_probs = RESULTS / "phase16_step06_hardware_probabilities.csv"
out_features = RESULTS / "phase16_step06_hardware_proxy_features.csv"

job_meta_df.to_csv(out_meta, index=False)
counts_df.to_csv(out_counts, index=False)
probs_df.to_csv(out_probs, index=False)
features_df.to_csv(out_features, index=False)

summary = pd.DataFrame([{
    "backend_name": backend_name,
    "job_id": job_id,
    "circuits_completed": len(features_df),
    "shots": SHOTS,
    "mean_entropy": features_df["distribution_entropy"].mean(),
    "mean_parity_balance": features_df["parity_balance"].mean(),
    "mean_max_probability": features_df["max_probability"].mean(),
    "submitted_utc": submitted_utc,
    "completed_utc": completed_utc,
}])

out_summary = RESULTS / "phase16_step06_hardware_summary.csv"
summary.to_csv(out_summary, index=False)

print("Phase16 Step06 complete.")
print(f"Saved: {out_meta}")
print(f"Saved: {out_counts}")
print(f"Saved: {out_probs}")
print(f"Saved: {out_features}")
print(f"Saved: {out_summary}")