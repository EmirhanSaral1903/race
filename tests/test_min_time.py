import numpy as np
import pytest

from racing_line.geometry import cumulative_distance
from racing_line.min_time import _smooth_perturbation, minimum_time_line, periodic_spline_basis
from racing_line.optimize import RacingLine, minimum_curvature_line
from racing_line.speed import speed_profile
from racing_line.speed_jax import make_lap_time
from racing_line.vehicle import VEHICLES

from test_compare import asymmetric_track


def test_spline_basis_is_periodic_partition_of_unity():
    s = np.linspace(0, 1000.0, 400, endpoint=False)
    B = periodic_spline_basis(s, 1000.0, 20)
    np.testing.assert_allclose(B.sum(axis=1), 1.0, atol=1e-12)  # sabit sapma -> sabit kayma
    # Dugumlerde kardinal: k. sutun k. dugumde 1, digerlerinde 0.
    knots_idx = np.arange(0, 400, 20)
    np.testing.assert_allclose(B[knots_idx], np.eye(20), atol=1e-12)


@pytest.mark.parametrize("key", sorted(VEHICLES))
def test_jax_lap_time_matches_numpy(key):
    track = asymmetric_track()
    vh = VEHICLES[key]
    value, _ = make_lap_time(track.center, track.normals, vh)
    for alpha in (np.zeros(track.n_points), minimum_curvature_line(track).alpha):
        expected = speed_profile(track.center + alpha[:, None] * track.normals, vh).lap_time
        assert value(alpha) == pytest.approx(expected, abs=1e-5)


def test_jax_gradient_matches_finite_difference():
    track = asymmetric_track()
    vh = VEHICLES["gt3"]
    alpha = minimum_curvature_line(track).alpha
    _, value_and_grad = make_lap_time(track.center, track.normals, vh)
    _, g = value_and_grad(alpha)

    def t(a):
        return speed_profile(track.center + a[:, None] * track.normals, vh).lap_time

    s = cumulative_distance(track.center)
    rng = np.random.default_rng(3)
    for _ in range(3):  # puruzsuz rastgele yonlerde yon turevi
        d = _smooth_perturbation(s, s[-1], 1.0, rng)
        h = 1e-3
        fd = (t(alpha + h * d) - t(alpha - h * d)) / (2 * h)
        assert g @ d == pytest.approx(fd, rel=1e-3, abs=1e-6)


def test_min_time_improves_lap_and_respects_bounds():
    track = asymmetric_track()
    vh = VEHICLES["gt3"]
    start = minimum_curvature_line(track)
    res = minimum_time_line(track, vh, start=start, knot_spacing=30.0, max_iter=100)

    margin = 1.5
    assert np.all(res.line.alpha <= track.width_right - margin + 1e-9)
    assert np.all(res.line.alpha >= -(track.width_left - margin) - 1e-9)
    assert res.lap_time < res.start_lap_time
    # Bildirilen sure, NumPy hiz profiliyle bagimsiz olarak yeniden hesaplanan sureyle ayni olmali.
    assert speed_profile(res.line.points, vh).lap_time == pytest.approx(res.lap_time, abs=1e-5)
    assert res.history[0] == res.start_lap_time


def test_min_time_is_insensitive_to_start():
    # Saglamlik: puruzsuz bozulmus baslangiclar ayni sonuca yakinsamali. (Eski
    # surumde baslangici kirpmak cizgide kirik yaratiyor ve sonucu saniyelerce
    # kotulestiriyordu.)
    track = asymmetric_track()
    vh = VEHICLES["gt3"]
    mc = minimum_curvature_line(track)
    s = cumulative_distance(track.center)
    rng = np.random.default_rng(7)
    times = []
    for amp in (0.0, 1.0, 2.0):
        alpha = mc.alpha + _smooth_perturbation(s, s[-1], amp, rng)
        start = RacingLine(track, alpha, track.center + alpha[:, None] * track.normals)
        times.append(minimum_time_line(track, vh, start=start, knot_spacing=10.0).lap_time)
    assert (max(times) - min(times)) / min(times) < 0.005  # < %0.5


def test_min_time_multi_start_reports_each_start():
    track = asymmetric_track()
    seen = []
    res = minimum_time_line(track, VEHICLES["road"], knot_spacing=60.0, max_iter=20, n_starts=2,
                            callback=lambda i, t: seen.append((i, t)))
    assert len(res.start_times) == 2
    assert res.lap_time == pytest.approx(min(res.start_times), abs=1e-9) or res.lap_time < min(res.start_times)
    assert seen and seen[0][0] == 1


def test_jax_drs_matches_numpy_and_speeds_up():
    track = asymmetric_track()
    vh = VEHICLES["f1_2025"].with_(drs_factor=0.6)
    alpha = minimum_curvature_line(track).alpha
    pts = track.center + alpha[:, None] * track.normals
    v = speed_profile(pts, vh).v
    drs = v > np.quantile(v, 0.6)
    value, value_and_grad = make_lap_time(track.center, track.normals, vh, drs=drs)
    t_drs = speed_profile(pts, vh, drs=drs).lap_time
    assert value(alpha) == pytest.approx(t_drs, abs=1e-5)
    assert t_drs < speed_profile(pts, vh).lap_time  # DRS direnci azaltir -> daha hizli
    # Gradyan da DRS'li surumle tutarli olmali.
    s = cumulative_distance(track.center)
    d = _smooth_perturbation(s, s[-1], 1.0, np.random.default_rng(5))
    _, g = value_and_grad(alpha)
    h = 1e-3
    fd = (speed_profile(pts + h * d[:, None] * track.normals, vh, drs=drs).lap_time
          - speed_profile(pts - h * d[:, None] * track.normals, vh, drs=drs).lap_time) / (2 * h)
    assert g @ d == pytest.approx(fd, rel=1e-3, abs=1e-6)


def test_jax_matches_numpy_with_brake_ratio_and_traction():
    track = asymmetric_track()
    vh = VEHICLES["f1_2025"].with_(brake_ratio=1.3, traction=0.6)
    alpha = minimum_curvature_line(track).alpha
    value, _ = make_lap_time(track.center, track.normals, vh)
    pts = track.center + alpha[:, None] * track.normals
    assert value(alpha) == pytest.approx(speed_profile(pts, vh).lap_time, abs=1e-5)
