"""Bernstein-Vazirani circuits shared by the simulation and hardware scripts.

Qubit convention (same as Qiskit): qubit i holds bit i of the input x,
counted from the right of the bit string. The ancilla is qubit n.
Qiskit prints results as c[n-1] ... c[0], so wiring the oracle with
reversed(s) makes the measured string read exactly as s.
"""

from qiskit import QuantumCircuit

# Secret strings used in the project (n = 3, 4, 6, 8 query bits)
SECRETS = ["101", "1011", "110101", "10110101"]
# Secret used for the walkthrough and the classical comparison
DEMO_SECRET = "1011"


def add_oracle(qc: QuantumCircuit, s: str) -> None:
    """U_f |x>|y> = |x>|y XOR s.x>: one CNOT per 1 in s."""
    n = len(s)
    for i, bit in enumerate(reversed(s)):
        if bit == "1":
            qc.cx(i, n)


def bv_circuit(s: str) -> QuantumCircuit:
    """One oracle query, then measure the n query qubits."""
    n = len(s)
    qc = QuantumCircuit(n + 1, n, name=f"BV_{s}")
    qc.x(n)               # ancilla to |1>
    qc.h(range(n + 1))    # superposition; ancilla to |->
    qc.barrier()
    add_oracle(qc, s)     # the single oracle query
    qc.barrier()
    qc.h(range(n))        # interference
    qc.measure(range(n), range(n))
    return qc


def classical_query_circuit(s: str, i: int) -> QuantumCircuit:
    """Classical query f(e_i) = s_i: a single 1 in bit i, the
    same oracle, then read the ancilla. Needs n of these."""
    n = len(s)
    qc = QuantumCircuit(n + 1, 1, name=f"classical_{s}_bit{i}")
    qc.x(i)
    qc.barrier()
    add_oracle(qc, s)
    qc.barrier()
    qc.measure(n, 0)
    return qc


def all_circuits():
    """BV circuits, then the classical queries for DEMO_SECRET."""
    circs = [bv_circuit(s) for s in SECRETS]
    circs += [classical_query_circuit(DEMO_SECRET, i)
              for i in range(len(DEMO_SECRET))]
    return circs
