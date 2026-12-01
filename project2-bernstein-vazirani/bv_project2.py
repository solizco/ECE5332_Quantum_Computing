"""Project 2: Bernstein-Vazirani algorithm in Qiskit.

Runs everything except the real-hardware job:
  1. Ideal simulation of the BV circuit for each secret string (AerSimulator, 1,024 shots).
  2. Exhaustive check: every secret string of length 1 to 8 is recovered with probability 1
     (exact statevector, 510 secrets in total).
  3. Classical comparison: the classical approach needs n oracle queries (one per bit);
     the same oracle circuit is queried with e_0, ..., e_{n-1}.
  4. Noisy simulation using the FakeMarrakesh noise model (calibration data from the
     ibm_marrakesh processor used in Project 1).
Results are written to results/sim_results.json.

Usage:  python bv_project2.py
"""

import json
import os
from itertools import product

from qiskit import transpile
from qiskit.quantum_info import Statevector
from qiskit_aer import AerSimulator
from qiskit_ibm_runtime.fake_provider import FakeMarrakesh

from bv_core import SECRETS, DEMO_SECRET, bv_circuit, classical_query_circuit, add_oracle

SHOTS = 1024
SEED = 2026
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")


def ideal_counts(qc):
    sim = AerSimulator(seed_simulator=SEED)
    return sim.run(transpile(qc, sim), shots=SHOTS).result().get_counts()


def exact_success_probability(s):
    """Probability that the BV circuit outputs s, from the exact statevector (no sampling)."""
    qc = bv_circuit(s).remove_final_measurements(inplace=False)
    probs = Statevector(qc).probabilities_dict(qargs=list(range(len(s))))
    return probs.get(s, 0.0)


def classical_solve(s):
    """Recover s the classical way: query f(e_i) = s_i once per bit."""
    sim = AerSimulator(seed_simulator=SEED)
    bits, queries = [], []
    for i in range(len(s)):
        qc = classical_query_circuit(s, i)
        counts = sim.run(transpile(qc, sim), shots=SHOTS).result().get_counts()
        out = max(counts, key=counts.get)
        queries.append({"query_bit": i, "input": format(1 << i, f"0{len(s)}b"),
                        "f": out, "counts": counts})
        bits.append(out)
    recovered = "".join(reversed(bits))   # bit i belongs at position i from the right
    return recovered, queries


def walkthrough_states(s):
    """Statevector of the query register at each stage, for the step-by-step explanation."""
    from qiskit import QuantumCircuit
    n = len(s)
    qc = QuantumCircuit(n + 1)
    qc.x(n)
    qc.h(range(n + 1))
    after_h = Statevector(qc)
    add_oracle(qc, s)
    after_oracle = Statevector(qc)
    qc.h(range(n))
    final = Statevector(qc)

    def query_signs(sv):
        # Ancilla is in |-> = (|0> - |1>)/sqrt2; read the query-register amplitudes off the
        # ancilla-0 half and multiply by sqrt2 to strip the ancilla factor.
        out = {}
        for x in range(2 ** n):
            amp = sv.data[x] * (2 ** 0.5)
            out[format(x, f"0{n}b")] = round(float(amp.real), 4)
        return out

    return {
        "after_hadamards": query_signs(after_h),
        "after_oracle": query_signs(after_oracle),
        "final_probabilities": {k: round(v, 6) for k, v in
                                final.probabilities_dict(qargs=list(range(n))).items() if v > 1e-9},
    }


def main():
    os.makedirs(OUT, exist_ok=True)
    res = {"shots": SHOTS, "seed": SEED, "secrets": SECRETS, "demo_secret": DEMO_SECRET}

    # 1. Ideal simulation
    res["ideal"] = {}
    for s in SECRETS:
        qc = bv_circuit(s)
        res["ideal"][s] = {
            "counts": ideal_counts(qc),
            "logical_cnots": s.count("1"),
            "logical_depth": qc.depth(),
        }
        print(f"ideal  {s:>10s}: {res['ideal'][s]['counts']}")

    # 2. Exhaustive check over every secret of length 1..8
    exhaustive = {}
    for n in range(1, 9):
        worst = min(exact_success_probability("".join(b)) for b in product("01", repeat=n))
        exhaustive[n] = {"secrets_tested": 2 ** n, "min_success_probability": round(worst, 12)}
    res["exhaustive"] = exhaustive
    print("exhaustive:", exhaustive)

    # 3. Classical comparison
    recovered, queries = classical_solve(DEMO_SECRET)
    res["classical"] = {"secret": DEMO_SECRET, "recovered": recovered,
                        "queries_used": len(queries), "queries": queries}
    print(f"classical: recovered {recovered} with {len(queries)} queries")
    res["walkthrough"] = walkthrough_states(DEMO_SECRET)

    # 4. Noisy simulation with the ibm_marrakesh noise model
    backend = FakeMarrakesh()
    noisy = AerSimulator.from_backend(backend, seed_simulator=SEED)
    res["noisy_backend"] = backend.name
    res["noisy"] = {}
    for s in SECRETS:
        tqc = transpile(bv_circuit(s), backend, optimization_level=1, seed_transpiler=SEED)
        counts = noisy.run(tqc, shots=SHOTS).result().get_counts()
        ops = tqc.count_ops()
        res["noisy"][s] = {
            "counts": counts,
            "success": counts.get(s, 0) / SHOTS,
            "transpiled_depth": tqc.depth(),
            "two_qubit_gates": int(ops.get("cz", 0) + ops.get("ecr", 0) + ops.get("cx", 0)),
        }
        print(f"noisy  {s:>10s}: success {res['noisy'][s]['success']:.3f}, "
              f"CZ {res['noisy'][s]['two_qubit_gates']}, depth {tqc.depth()}")

    with open(os.path.join(OUT, "sim_results.json"), "w") as f:
        json.dump(res, f, indent=2)
    print("saved results/sim_results.json")


if __name__ == "__main__":
    main()
