"""Independent energy, equilibrium, emulator, and orchestration regressions."""

import importlib.util
import itertools
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from qbasin.classical import metropolis_samples, parallel_tempering_samples
from qbasin.embedding import (
    SignedIsing,
    auxiliary_graph,
    minimum_negative_gauge,
    repulsive_gauge,
    verify_auxiliary_graph,
)
from qbasin.geometry import Geometry, build_geometry
from qbasin.io import write_json
from qbasin.landscape import IsingLandscape
from qbasin.metrics import bootstrap_metric_intervals, summarize_basin_distribution
from qbasin.pulse import PulseParameters
from qbasin.quantum import run_local_sequence, simulate_quantum_samples
from qbasin.sweep import expand_sweep, run_sweep


class AlgebraTests(unittest.TestCase):
    def test_signed_energy_and_all_flip_costs(self):
        m = SignedIsing.gaussian(6, seed=71)
        m = SignedIsing(m.J, np.arange(6) / 7)
        landscape, c = m.occupation_model()
        exact = []
        for bits in itertools.product([0, 1], repeat=6):
            x = np.array(bits)
            energy = m.energy(2 * x - 1)
            exact.append(energy - c)
            self.assertAlmostEqual(landscape.energy_of_occupations(x) + c, energy)
            for i, cost in enumerate(landscape.flip_costs(x)):
                flipped = x.copy()
                flipped[i] ^= 1
                self.assertAlmostEqual(cost, m.energy(2 * flipped - 1) - energy)
        np.testing.assert_allclose(landscape.all_energies(), exact, atol=1e-12)

    def test_every_descent_ends_at_a_local_minimum(self):
        l, _ = SignedIsing.gaussian(6, seed=10).occupation_model()
        for state in range(64):
            start = l.int_to_bitstring(state)
            result = l.descend(start)
            self.assertLessEqual(result.energy, l.energy(start) + 1e-10)
            self.assertTrue(
                np.all(l.flip_costs(l.occupations(result.minimum)) >= -1e-10)
            )

    def test_auxiliary_minimization_all_logical_states(self):
        for seed in range(5):
            m = SignedIsing.gaussian(4, seed=seed)
            m = SignedIsing(m.J, np.array([0.1, -0.2, 0.4, 0]))
            for g in [None, minimum_negative_gauge(m)]:
                e = auxiliary_graph(m, gauge=g)
                self.assertTrue(verify_auxiliary_graph(m, e)["passed"])
                self.assertFalse(e["hardware_ready"])

    def test_sign_obstruction_and_gauge_equivalence(self):
        m = SignedIsing(np.array([[0, 1, -1], [1, 0, 1], [-1, 1, 0]]), np.zeros(3))
        self.assertIsNone(repulsive_gauge(m))
        tree = SignedIsing(np.array([[0, -1, 0], [-1, 0, 2], [0, 2, 0]]), np.zeros(3))
        g = repulsive_gauge(tree)
        self.assertTrue(np.all(tree.gauge(g).J >= 0))
        for s in itertools.product([-1, 1], repeat=3):
            self.assertAlmostEqual(
                tree.energy(np.array(s) * g), tree.gauge(g).energy(s)
            )

    def test_invalid_inputs_fail(self):
        with self.assertRaises(ValueError):
            IsingLandscape(np.zeros((2, 2)), float("nan"), ("a", "b"))
        with self.assertRaises(ValueError):
            Geometry("bad", np.zeros((2, 2)), "bad")
        l = IsingLandscape(np.zeros((2, 2)), 0, ("a", "b"))
        with self.assertRaises(ValueError):
            l.bitstring([0.1, 1])
        with self.assertRaises(ValueError):
            l.descend("00", rule="typo")

    def test_shared_low_energy_threshold(self):
        l = IsingLandscape(np.zeros((2, 2)), 1, ("a", "b"))
        a = summarize_basin_distribution(
            {"00": 10},
            l,
            reference_energy_mhz=-2 / (2 * np.pi),
            low_energy_tolerance_mhz=0.01,
        )
        b = summarize_basin_distribution(
            {"11": 10},
            l,
            reference_energy_mhz=-2 / (2 * np.pi),
            low_energy_tolerance_mhz=0.01,
        )
        self.assertEqual(a["low_energy_threshold_mhz"], b["low_energy_threshold_mhz"])
        self.assertEqual(a["low_energy_mass"], 0)
        self.assertEqual(b["low_energy_mass"], 1)
        boot = bootstrap_metric_intervals({"00": 19, "11": 1}, l, resamples=20, seed=3)
        self.assertEqual(
            boot["intervals"]["low_energy_threshold_mhz"]["upper"],
            boot["intervals"]["low_energy_threshold_mhz"]["lower"],
        )


class EquilibriumTests(unittest.TestCase):
    def test_metropolis_and_tempering_match_boltzmann(self):
        l = IsingLandscape(np.array([[0, 1.7], [1.7, 0]]), 0.8, ("a", "b"))
        T = 0.7
        energies = l.all_energies()
        p = np.exp(-(energies - energies.min()) / T)
        p /= p.sum()
        for result in [
            metropolis_samples(
                l,
                n_samples=16000,
                temperature_mhz=T / (2 * np.pi),
                burn_in_sweeps=100,
                sweeps_between_samples=2,
                seed=4,
            ),
            parallel_tempering_samples(
                l,
                n_samples=16000,
                temperature_min_mhz=T / (2 * np.pi),
                temperature_max_mhz=2,
                replicas=4,
                burn_in_cycles=100,
                cycles_between_samples=2,
                seed=5,
            ),
        ]:
            empirical = np.array(
                [result.counts.get(format(k, "02b"), 0) / 16000 for k in range(4)]
            )
            self.assertLess(0.5 * abs(empirical - p).sum(), 0.025)
        self.assertEqual(
            result.energy_difference_evaluations, (100 + 16000 * 2) * 4 * 2
        )


class QuantumTests(unittest.TestCase):
    backends = ["qutip"] + [
        x for x in ["emu_sv", "emu_mps"] if importlib.util.find_spec(x)
    ]

    @unittest.skipUnless(importlib.util.find_spec("pulser"), "requires .[ruby]")
    def test_analytic_single_atom_rabi(self):
        from pulser import Pulse, Register, Sequence
        from pulser.devices import MockDevice

        seq = Sequence(Register({"q0": (0, 0)}), MockDevice)
        seq.declare_channel("r", "rydberg_global")
        seq.add(Pulse.ConstantPulse(1000, np.pi / 2, 0, 0), "r")
        seq.measure("ground-rydberg")
        for backend in [b for b in self.backends if b != "emu_mps"]:
            result, _, _ = run_local_sequence(
                seq, shots=12000, backend=backend, seed=21
            )
            self.assertAlmostEqual(
                result.final_bitstrings.get("1", 0) / 12000, 0.5, delta=0.025
            )

    @unittest.skipUnless(importlib.util.find_spec("pulser"), "requires .[ruby]")
    def test_seed_reproduction_and_numpy_restoration(self):
        g = build_geometry({"kind": "triangular", "n_atoms": 3, "spacing": 5})
        pulse = PulseParameters(rise_ns=100, sweep_ns=100, fall_ns=100)
        for backend in self.backends:
            np.random.seed(90)
            expected = np.random.random(4)
            np.random.seed(90)
            a = simulate_quantum_samples(g, pulse, shots=300, backend=backend, seed=12)
            np.testing.assert_array_equal(np.random.random(4), expected)
            b = simulate_quantum_samples(g, pulse, shots=300, backend=backend, seed=12)
            self.assertEqual(a.counts, b.counts)
            self.assertEqual(a.atom_order, g.qubit_ids)

    @unittest.skipUnless(importlib.util.find_spec("pulser"), "requires .[ruby]")
    def test_backend_distribution_agreement(self):
        g = Geometry("asymmetric", np.array([[-6.0, 0], [0, 0], [6, 4]]), "custom")
        pulse = PulseParameters(rise_ns=100, sweep_ns=100, fall_ns=100)
        distributions = []
        for backend in self.backends:
            result = simulate_quantum_samples(
                g,
                pulse,
                shots=20000,
                backend=backend,
                seed=31,
                backend_options={} if backend == "qutip" else {"dt": 2},
            )
            distributions.append(
                np.array(
                    [result.counts.get(format(i, "03b"), 0) / 20000 for i in range(8)]
                )
            )
        for p in distributions[1:]:
            self.assertLess(0.5 * abs(p - distributions[0]).sum(), 0.035)

    @unittest.skipUnless(importlib.util.find_spec("pulser"), "requires .[ruby]")
    def test_atom_order_normalization(self):
        from types import SimpleNamespace

        g = build_geometry({"kind": "triangular", "n_atoms": 3})
        fake = SimpleNamespace(
            atom_order=("q2", "q0", "q1"), final_bitstrings={"100": 10}
        )
        with patch("qbasin.quantum.run_local_sequence", return_value=(fake, 0.0, {})):
            result = simulate_quantum_samples(g, PulseParameters(), shots=10)
        self.assertEqual(result.counts, {"001": 10})

    @unittest.skipUnless(importlib.util.find_spec("pulser"), "requires .[ruby]")
    def test_two_independent_atoms(self):
        from pulser import Pulse, Register, Sequence
        from pulser.devices import MockDevice

        seq = Sequence(Register({"q0": (0, 0), "q1": (1000, 0)}), MockDevice)
        seq.declare_channel("r", "rydberg_global")
        seq.add(Pulse.ConstantPulse(1000, np.pi / 2, 0, 0), "r")
        seq.measure("ground-rydberg")
        for backend in self.backends:
            result, _, _ = run_local_sequence(
                seq, shots=12000, backend=backend, seed=21
            )
            for state in ["00", "01", "10", "11"]:
                self.assertAlmostEqual(
                    result.final_bitstrings.get(state, 0) / 12000, 0.25, delta=0.025
                )

    def test_guards(self):
        g = build_geometry({"kind": "square", "n_atoms": 28})
        with self.assertRaises(ValueError):
            simulate_quantum_samples(g, PulseParameters(), shots=10, backend="emu_sv")
        with self.assertRaises(ValueError):
            run_local_sequence(None, shots=10, backend="cloud")
        with self.assertRaises(ValueError):
            run_local_sequence(
                None, shots=10, backend="emu_mps", backend_options={"pretend_option": 1}
            )


class SweepTests(unittest.TestCase):
    def spec(self):
        return {
            "sizes": [3, 4],
            "geometry_templates": [{"kind": "triangular", "spacing": 5}],
            "backends": [{"name": "emu_sv", "options": {"dt": 10}}],
            "seeds": [1, 2],
            "experiment": {"pulse_grid": {"hold_ns": [0, 100]}},
        }

    def test_matrix_and_provenance_guard(self):
        spec = self.spec()
        jobs = expand_sweep(spec)
        self.assertEqual(len(jobs), 8)
        self.assertEqual(jobs, expand_sweep(spec))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "config.json"
            output = root / "out"
            write_json(config, spec)
            with patch("qbasin.sweep.subprocess.run") as run:
                run_sweep(config, output, dry_run=True)
                run.assert_not_called()
            spec["seeds"] = [3]
            write_json(config, spec)
            with self.assertRaises(ValueError):
                run_sweep(config, output, dry_run=True)

    def test_timeout_and_resume(self):
        import subprocess

        spec = self.spec()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "config.json"
            output = root / "out"
            write_json(config, spec)
            with patch(
                "qbasin.sweep.subprocess.run",
                side_effect=subprocess.TimeoutExpired("test", 1),
            ):
                result = run_sweep(config, output, limit=1)
            self.assertEqual(result["timeout"], 1)
            with patch("qbasin.sweep.subprocess.run") as run:
                run.return_value.returncode = 0
                self.assertEqual(run_sweep(config, output, limit=1)["completed"], 1)
                run_sweep(config, output, limit=1)
                self.assertEqual(run.call_count, 1)


if __name__ == "__main__":
    unittest.main()
