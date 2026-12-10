import numpy as np
import pytest

from racing_line.geometry import curvature
from racing_line.optimize import curvature_cost, minimum_curvature_line
from racing_line.track import Track


def make_track(center: np.ndarray, width: float = 6.0) -> Track:
    n = len(center)
    return Track("test", center, np.full(n, width), np.full(n, width))


def circle(radius: float, n: int = 400) -> np.ndarray:
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.column_stack([radius * np.cos(t), radius * np.sin(t)])  # saat yonu tersine


def wavy_track(n: int = 600) -> np.ndarray:
    """Yaricapi dalgalanan kapali pist: duz bir cizgi sigmaz, optimizasyon gerekir."""
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    r = 200 + 15 * np.sin(5 * t)
    return np.column_stack([r * np.cos(t), r * np.sin(t)])


def test_curvature_of_circle():
    k = curvature(circle(50.0))
    np.testing.assert_allclose(k, 1 / 50.0, rtol=1e-3)  # sola donus -> pozitif


def test_normals_point_right():
    # Saat yonu tersine donen cemberde sag taraf disaridir.
    track = make_track(circle(100.0))
    outward = track.center / np.linalg.norm(track.center, axis=1, keepdims=True)
    assert np.all(np.sum(track.normals * outward, axis=1) > 0.99)


def test_circle_line_moves_to_outside():
    # Sabit genislikte bir cemberde en az egrilik, en genis yaricaptir: dis kenar.
    track = make_track(circle(100.0), width=6.0)
    line = minimum_curvature_line(track, vehicle_width=2.0, safety_margin=0.0)
    np.testing.assert_allclose(line.alpha, 5.0, atol=1e-3)


def test_line_respects_bounds_and_reduces_curvature():
    track = make_track(wavy_track(), width=6.0)
    margin = 1.5
    line = minimum_curvature_line(track, vehicle_width=2.0, safety_margin=0.5)

    assert np.all(line.alpha <= track.width_right - margin + 1e-6)
    assert np.all(line.alpha >= -(track.width_left - margin) - 1e-6)
    assert curvature_cost(line.points) < 0.75 * curvature_cost(track.center)


def test_refinement_beats_convex_start():
    # Gauss-Newton iyilestirmesi, ikinci-fark QP baslangicindan daha iyi olmali.
    track = make_track(wavy_track(), width=6.0)
    qp_only = minimum_curvature_line(track, max_iterations=0)
    refined = minimum_curvature_line(track)
    assert curvature_cost(refined.points) < curvature_cost(qp_only.points)


def test_too_narrow_track_raises():
    track = make_track(circle(100.0), width=1.0)
    with pytest.raises(ValueError):
        minimum_curvature_line(track, vehicle_width=2.0, safety_margin=0.5)
