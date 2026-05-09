from pathlib import Path
import json
import pandas as pd
import numpy as np

from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, depolarizing_error, ReadoutError

ROOT = Path(r"E:\SRFM_QUANTUM_PHASE16")
RESULTS = ROOT / "results"

SHOTS = 4096
SEED = 42

P1Q = 0.0015
P2Q = 0.015
READOUT_CONFUSION = [[0.985, 0.015], [0.020, 0.980]]

metadata_path = RESULTS / "phase16_step03_validation_circuit_metadata.csv"
if not metadata_path.exists():
    raise FileNotFoundError("Run 03_build_phase16_validation_circuits.py first.")

metadata = pd.read_csv(metadata_path)

def build_noise_model():
    noise_model = NoiseModel()

    one_q_error = depolarizing_error(P1Q, 1)
    two_q_error = depolarizing_error(P2Q, 2)
    readout_error = ReadoutError(READOUT_CONFUSION)

    noise_model.add_all_qubit_quantum_error(
        one_q_error,
        ["rx", "ry", "rz", "h", "sx", "x"]
    )

    noise_model.add_all_qubit_quantum_error(
        two_q_error,
        ["cx"]
    )

    noise_model.add_all_qubit_readout_error(readout_error)

    return noise_model

def normalize_counts(counts, shots):
    all_states = [format(i, "04b") for i in range(16)]
    return {state: counts.get(state, 0) / shots for state in all_states}

def bitstring_hamming_weight(bitstring):
    return bitstring.count("1")

def compute_proxy_features(prob):
    """
    Hardware/simulation comparable proxy diagnostics.

    These are not Phase15 original metrics.
    They are output-distribution diagnostics used for drift comparison.
    """

    p0000 = prob.get("0000", 0.0)
    p1111 = prob.get("1111", 0.0)

    parity_even = 0.0
    parity_odd = 0.0
    mean_weight = 0.0

    for bit, p in prob.items():
        w = bitstring_hamming_weight(bit)
        mean_weight += w * p
        if w % 2 == 0:
            parity_even += p
        else:
            parity_odd += p

    parity_balance = parity_even - parity_odd

    probs = np.array(list(prob.values()), dtype=float)
    entropy = -np.sum([p * np.log2(p) for p in probs if p > 0])

    concentration = max(prob.values())

    return {
        "p0000": p0000,
        "p1111": p1111,
        "parity_even": parity_even,
        "parity_odd": parity_odd,
        "parity_balance": parity_balance,
        "mean_hamming_weight": mean_weight,
        "distribution_entropy": entropy,
        "max_probability": concentration,
    }

noise_model = build_noise_model()

ideal_sim = AerSimulator(seed_simulator=SEED)
noisy_sim = AerSimulator(
    noise_model=noise_model,
    seed_simulator=SEED
)

count_rows = []
prob_rows = []
feature_rows = []

for _, row in metadata.iterrows():
    circuit_id = row["circuit_id"]
    qasm2_path = Path(row["qasm2_path"])

    if not qasm2_path.exists():
        raise FileNotFoundError(f"Missing QASM2 file: {qasm2_path}")

    qc = QuantumCircuit.from_qasm_file(str(qasm2_path))

    for sim_type, simulator in [
        ("ideal", ideal_sim),
        ("noisy_aer", noisy_sim),
    ]:
        tqc = transpile(qc, simulator, seed_transpiler=SEED, optimization_level=1)

        result = simulator.run(tqc, shots=SHOTS).result()
        counts = result.get_counts()

        prob = normalize_counts(counts, SHOTS)
        features = compute_proxy_features(prob)

        for bitstring, count in counts.items():
            count_rows.append({
                "circuit_id": circuit_id,
                "phase16_case_id": row["phase16_case_id"],
                "basis": row["basis"],
                "simulation_type": sim_type,
                "bitstring": bitstring,
                "count": count,
                "shots": SHOTS,
            })

        for bitstring, p in prob.items():
            prob_rows.append({
                "circuit_id": circuit_id,
                "phase16_case_id": row["phase16_case_id"],
                "basis": row["basis"],
                "simulation_type": sim_type,
                "bitstring": bitstring,
                "probability": p,
            })

        feature_row = {
            "circuit_id": circuit_id,
            "phase16_case_id": row["phase16_case_id"],
            "basis": row["basis"],
            "simulation_type": sim_type,
            "shots": SHOTS,
            "seed": SEED,
            "state_noise": row.get("state_noise"),
            "coupling_noise": row.get("coupling_noise"),
            "phase15_structural_survival_score": row.get("structural_survival_score"),
            "phase15_erosion_risk_index": row.get("erosion_risk_index"),
            "phase15_basin_competition_index": row.get("basin_competition_index"),
            "phase16_case_role": row.get("phase16_case_role"),
            "transpiled_depth_sim": tqc.depth(),
            "transpiled_num_2q_gates_sim": tqc.count_ops().get("cx", 0),
        }
        feature_row.update(features)
        feature_rows.append(feature_row)

counts_df = pd.DataFrame(count_rows)
probs_df = pd.DataFrame(prob_rows)
features_df = pd.DataFrame(feature_rows)

out_counts = RESULTS / "phase16_step04_simulation_counts.csv"
out_probs = RESULTS / "phase16_step04_simulation_probabilities.csv"
out_features = RESULTS / "phase16_step04_simulation_proxy_features.csv"

counts_df.to_csv(out_counts, index=False)
probs_df.to_csv(out_probs, index=False)
features_df.to_csv(out_features, index=False)

summary = features_df.groupby("simulation_type").agg(
    circuits=("circuit_id", "nunique"),
    mean_entropy=("distribution_entropy", "mean"),
    mean_parity_balance=("parity_balance", "mean"),
    mean_max_probability=("max_probability", "mean"),
    mean_depth=("transpiled_depth_sim", "mean"),
    mean_2q_gates=("transpiled_num_2q_gates_sim", "mean"),
).reset_index()

out_summary = RESULTS / "phase16_step04_simulation_summary.csv"
summary.to_csv(out_summary, index=False)

print("Phase16 Step04 complete.")
print(f"Saved: {out_counts}")
print(f"Saved: {out_probs}")
print(f"Saved: {out_features}")
print(f"Saved: {out_summary}")