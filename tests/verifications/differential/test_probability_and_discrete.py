"""Comparative (Differential) verification — Probability, Information Theory, Automata & Fractal Metrics.

Verifies information theory, discrete statistical moments, Bayesian conditioning, Markov chains,
DFA/NFA formal languages, and structural/fractal metrics against SciPy.stats, SciPy.special,
NumPy, and Python's regex engine.
"""

from __future__ import annotations

import math
import re

import pytest

from algebrax.automata import dfa_step, nfa_step, simulate_dfa, simulate_nfa
from algebrax.metrics import (
    box_counting_dimension,
    count_elements,
    deepness,
    density,
    is_sparse,
    sparsity,
    uniformness,
    wideness,
)
from algebrax.probability import (
    bayes_update,
    cross_entropy,
    entropy,
    expected_value,
    kl_divergence,
    kurtosis,
    marginalize,
    markov_steady_state,
    markov_step,
    mode,
    mutual_information,
    normalize,
    skewness,
    variance,
)

np = pytest.importorskip('numpy')
sla = pytest.importorskip('scipy.linalg')
sps = pytest.importorskip('scipy.special')
stats = pytest.importorskip('scipy.stats')
hypothesis = pytest.importorskip('hypothesis')
st = pytest.importorskip('hypothesis.strategies')
given = hypothesis.given
settings = hypothesis.settings

pytestmark = [pytest.mark.verification, pytest.mark.differential]


@settings(max_examples=40, deadline=None)
@given(
    raw_p=st.lists(
        st.floats(min_value=1e-4, max_value=10.0, allow_nan=False, allow_infinity=False), min_size=2, max_size=12
    ),
    raw_q=st.lists(
        st.floats(min_value=1e-4, max_value=10.0, allow_nan=False, allow_infinity=False), min_size=2, max_size=12
    ),
)
def test_information_theory_vs_scipy_stats(raw_p: list[float], raw_q: list[float]) -> None:
    """Verify entropy, cross_entropy, and kl_divergence against scipy.stats.entropy and scipy.special.rel_entr."""
    n = min(len(raw_p), len(raw_q))
    p_dict = normalize({i: raw_p[i] for i in range(n)})
    q_dict = normalize({i: raw_q[i] for i in range(n)})

    p_arr = np.array([p_dict[i] for i in range(n)], dtype=np.float64)
    q_arr = np.array([q_dict[i] for i in range(n)], dtype=np.float64)

    h_p_bits = entropy(p_dict, base=2.0)
    h_p_nats = entropy(p_dict, base=math.e)
    assert math.isclose(h_p_bits, float(stats.entropy(p_arr, base=2.0)), rel_tol=1e-11, abs_tol=1e-11)
    assert math.isclose(h_p_nats, float(stats.entropy(p_arr)), rel_tol=1e-11, abs_tol=1e-11)
    assert 0.0 <= h_p_bits <= math.log2(n) + 1e-12

    kl_bits = kl_divergence(p_dict, q_dict, base=2.0)
    kl_nats = kl_divergence(p_dict, q_dict, base=math.e)
    assert math.isclose(kl_bits, float(stats.entropy(p_arr, q_arr, base=2.0)), rel_tol=1e-11, abs_tol=1e-11)
    assert math.isclose(kl_nats, float(np.sum(sps.rel_entr(p_arr, q_arr))), rel_tol=1e-11, abs_tol=1e-11)
    assert kl_bits >= -1e-12
    assert abs(kl_divergence(p_dict, p_dict, base=2.0)) < 1e-12

    ce_bits = cross_entropy(p_dict, q_dict, base=2.0)
    assert math.isclose(ce_bits, h_p_bits + kl_bits, rel_tol=1e-11, abs_tol=1e-11)


def test_mutual_information_and_marginals_vs_scipy() -> None:
    """Verify mutual_information and marginalize against scipy.stats.entropy on joint distributions."""
    raw_joint = {
        0: {0: 0.25, 1: 0.05, 2: 0.10},
        1: {0: 0.05, 1: 0.30, 2: 0.05},
        2: {0: 0.02, 1: 0.03, 2: 0.15},
    }
    p_x = marginalize(raw_joint, axis=1)
    p_y = marginalize(raw_joint, axis=0)

    dense_joint = np.array([[raw_joint[i][j] for j in range(3)] for i in range(3)], dtype=np.float64)
    np.testing.assert_allclose([p_x[i] for i in range(3)], dense_joint.sum(axis=1), atol=1e-12)
    np.testing.assert_allclose([p_y[j] for j in range(3)], dense_joint.sum(axis=0), atol=1e-12)

    mi_bits = mutual_information(raw_joint, base=2.0)
    h_x = float(stats.entropy(dense_joint.sum(axis=1), base=2.0))
    h_y = float(stats.entropy(dense_joint.sum(axis=0), base=2.0))
    h_xy = float(stats.entropy(dense_joint.ravel(), base=2.0))
    assert math.isclose(mi_bits, h_x + h_y - h_xy, rel_tol=1e-11, abs_tol=1e-11)
    assert mi_bits >= 0.0


def test_statistical_moments_vs_scipy_rv_discrete() -> None:
    """Verify expected_value, variance, skewness, kurtosis, and mode against scipy.stats.rv_discrete."""
    dist = {-2: 0.10, 0: 0.25, 1: 0.35, 3: 0.20, 7: 0.10}
    xk = np.array(sorted(dist.keys()), dtype=np.float64)
    pk = np.array([dist[k] for k in sorted(dist.keys())], dtype=np.float64)

    rv = stats.rv_discrete(name='custom', values=(xk, pk))
    mean_sp, var_sp, skew_sp, kurt_excess_sp = rv.stats(moments='mvsk')

    mu_ax = expected_value(dist)
    var_ax = variance(dist)
    skew_ax = skewness(dist)
    kurt_ax = kurtosis(dist)

    assert math.isclose(mu_ax, float(mean_sp), rel_tol=1e-12, abs_tol=1e-12)
    assert math.isclose(var_ax, float(var_sp), rel_tol=1e-12, abs_tol=1e-12)
    assert math.isclose(skew_ax, float(skew_sp), rel_tol=1e-11, abs_tol=1e-11)
    assert math.isclose(kurt_ax, float(kurt_excess_sp) + 3.0, rel_tol=1e-11, abs_tol=1e-11)
    assert mode(dist) == 1


def test_bayes_update_commutativity_and_markov_steady_state() -> None:
    """Verify sequential Bayes updates commute and markov_steady_state matches left Perron-Frobenius eigenvector."""
    prior = {'H0': 0.5, 'H1': 0.3, 'H2': 0.2}
    likelihood_e1 = {'H0': 0.8, 'H1': 0.4, 'H2': 0.1}
    likelihood_e2 = {'H0': 0.2, 'H1': 0.7, 'H2': 0.9}

    post_12 = bayes_update(bayes_update(prior, likelihood_e1), likelihood_e2)
    post_21 = bayes_update(bayes_update(prior, likelihood_e2), likelihood_e1)
    joint_likelihood = {k: likelihood_e1[k] * likelihood_e2[k] for k in prior}
    post_joint = bayes_update(prior, joint_likelihood)

    for h in prior:
        assert math.isclose(post_12[h], post_21[h], rel_tol=1e-12, abs_tol=1e-12)
        assert math.isclose(post_12[h], post_joint[h], rel_tol=1e-12, abs_tol=1e-12)

    trans = {
        0: {0: 0.7, 1: 0.2, 2: 0.1},
        1: {0: 0.1, 1: 0.6, 2: 0.3},
        2: {0: 0.2, 1: 0.3, 2: 0.5},
    }
    p_mat = np.array([[trans[i][j] for j in range(3)] for i in range(3)], dtype=np.float64)
    init_state = {0: 0.6, 1: 0.3, 2: 0.1}
    init_vec = np.array([0.6, 0.3, 0.1], dtype=np.float64)

    state_5 = markov_step(init_state, trans, steps=5)
    expected_5 = init_vec @ np.linalg.matrix_power(p_mat, 5)
    np.testing.assert_allclose([state_5[i] for i in range(3)], expected_5, atol=1e-12)

    steady = markov_steady_state(trans, iterations=500, tolerance=1e-12)
    eigvals, left_eigvecs = sla.eig(p_mat, left=True, right=False)
    idx_unit = int(np.argmin(np.abs(eigvals - 1.0)))
    pi_scipy = np.real(left_eigvecs[:, idx_unit])
    pi_scipy = pi_scipy / np.sum(pi_scipy)

    np.testing.assert_allclose([steady[i] for i in range(3)], pi_scipy, atol=1e-10)


def test_automata_dfa_nfa_vs_rabin_scott_and_regex_oracle() -> None:
    """Verify simulate_dfa and simulate_nfa against Rabin-Scott powerset construction and Python's re engine."""
    nfa_transitions = {
        'q0': {'a': {'q0': 1.0, 'q1': 1.0}, 'b': {'q0': 1.0}},
        'q1': {'b': {'q2': 1.0}},
        'q2': {},
    }
    dfa_transitions = {
        'S0': {'a': 'S1', 'b': 'S0'},
        'S1': {'a': 'S1', 'b': 'S2'},
        'S2': {'a': 'S1', 'b': 'S0'},
    }
    regex = re.compile(r'^[ab]*ab$')

    test_words = ['', 'a', 'b', 'ab', 'aba', 'abb', 'aab', 'bab', 'abab', 'bbaab', 'ababa', 'bbbab']
    for word in test_words:
        symbols = list(word)
        dfa_final = simulate_dfa('S0', symbols, dfa_transitions)
        nfa_final = simulate_nfa({'q0': 1.0}, symbols, nfa_transitions)

        dfa_accepts = dfa_final == 'S2'
        nfa_accepts = nfa_final.get('q2', 0.0) > 0.0
        regex_accepts = bool(regex.match(word))

        assert dfa_accepts == regex_accepts
        assert nfa_accepts == regex_accepts

        sparse_seq = dict(enumerate(symbols))
        assert simulate_dfa('S0', sparse_seq, dfa_transitions) == dfa_final
        assert simulate_nfa({'q0': 1.0}, sparse_seq, nfa_transitions) == nfa_final

    assert dfa_step('S0', 'a', dfa_transitions) == 'S1'
    assert dfa_step('S0', 'c', dfa_transitions) is None
    assert nfa_step({'q0': 1.0}, 'a', nfa_transitions) == {'q0': 1.0, 'q1': 1.0}

    prob_transitions = {
        0: {'x': {0: 0.6, 1: 0.4}, 'y': {0: 0.2, 1: 0.8}},
        1: {'x': {0: 0.3, 1: 0.7}, 'y': {0: 0.9, 1: 0.1}},
    }
    tx = np.array([[0.6, 0.4], [0.3, 0.7]], dtype=np.float64)
    ty = np.array([[0.2, 0.8], [0.9, 0.1]], dtype=np.float64)
    p0 = {0: 0.5, 1: 0.5}
    p_final = simulate_nfa(p0, ['x', 'y', 'x'], prob_transitions)
    expected_p = np.array([0.5, 0.5]) @ tx @ ty @ tx
    np.testing.assert_allclose([p_final[0], p_final[1]], expected_p, atol=1e-12)


def test_metrics_density_sparsity_and_fractal_box_counting() -> None:
    """Verify density, sparsity, structural metrics, and box_counting_dimension on self-similar fractals."""
    sparse_mat = {
        0: {0: 1.0, 3: 2.0},
        1: {1: -1.0},
        2: {0: 4.0, 2: 5.0, 3: 6.0},
    }
    dense_mat = np.zeros((4, 4), dtype=np.float64)
    for r, row in sparse_mat.items():
        for c, val in row.items():
            dense_mat[r, c] = val

    cap = dense_mat.size
    dens_ax = density(sparse_mat, capacity=cap)
    spar_ax = sparsity(sparse_mat, capacity=cap)
    expected_dens = float(np.count_nonzero(dense_mat)) / cap

    assert math.isclose(dens_ax, expected_dens, rel_tol=1e-12, abs_tol=1e-12)
    assert math.isclose(dens_ax + spar_ax, 1.0, rel_tol=1e-12, abs_tol=1e-12)
    assert is_sparse(sparse_mat, capacity=cap, threshold=0.5) is True
    assert count_elements(sparse_mat) == 6
    assert deepness(sparse_mat) == 2
    assert wideness(sparse_mat) == 3
    assert math.isclose(uniformness(sparse_mat), 1.0, rel_tol=1e-12)

    sierpinski_points = {(x, y): 1 for x in range(64) for y in range(64) if (x & y) == 0}
    dim_sierpinski = box_counting_dimension(sierpinski_points, min_box_size=1, max_box_size=32)
    expected_sierpinski = math.log(3.0) / math.log(2.0)
    assert math.isclose(dim_sierpinski, expected_sierpinski, rel_tol=1e-12, abs_tol=1e-12)

    line_points = {(x, 0): 1 for x in range(64)}
    dim_line = box_counting_dimension(line_points, min_box_size=1, max_box_size=32)
    assert math.isclose(dim_line, 1.0, rel_tol=1e-12, abs_tol=1e-12)

    square_points = {(x, y): 1 for x in range(64) for y in range(64)}
    dim_square = box_counting_dimension(square_points, min_box_size=1, max_box_size=32)
    assert math.isclose(dim_square, 2.0, rel_tol=1e-12, abs_tol=1e-12)
