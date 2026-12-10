"""Faz 4 testleri: ag baglantisi gerektirmez, sentetik "gercek tur" kullanir."""

import numpy as np
import pytest

from racing_line.compare import RealOnTrack, calibrate, drs_zones, fit_drs, speed_rmse
from racing_line.geometry import cumulative_distance
from racing_line.optimize import minimum_curvature_line
from racing_line.speed import speed_profile
from racing_line.telemetry import (OPENF1_UNIT, Alignment, RealLap, align_to_track,
                                   project_to_track, unwrap_distance)
from racing_line.vehicle import VEHICLES

from test_racing_line import make_track, wavy_track
from test_speed import stadium


def asymmetric_track():
    """Donme ve yansima simetrisi olmayan kapali pist (gercek pistler gibi).

    wavy_track() 5 katli simetrik oldugu icin hizalama testinde birden cok
    "dogru" cevap verir; burada farkli fazli harmonikler simetriyi bozar.
    """
    t = np.linspace(0, 2 * np.pi, 600, endpoint=False)
    r = 250 + 30 * np.cos(2 * t + 0.3) + 15 * np.sin(3 * t + 1.0) + 8 * np.sin(5 * t)
    return make_track(np.column_stack([r * np.cos(t), r * np.sin(t)]), width=6.0)


def to_openf1_frame(xy: np.ndarray, angle_deg: float, offset) -> np.ndarray:
    """Metre cinsinden noktalari donmus, otelenmis desimetre koordinatlarina cevirir."""
    a = np.deg2rad(angle_deg)
    R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    return (xy @ R.T + np.asarray(offset)) / OPENF1_UNIT


@pytest.mark.parametrize("angle", [0.0, 73.0, 200.0])
def test_alignment_recovers_rigid_transform(angle):
    track = asymmetric_track()
    rng = np.random.default_rng(0)
    sample = track.center[::7] + rng.normal(0, 0.5, size=(len(track.center[::7]), 2))
    raw = to_openf1_frame(sample, angle, [1234.0, -987.0])

    al = align_to_track(raw, track)
    assert al.ok
    assert al.rms < 1.0
    # Yumusak pistlerde ICP noktalari pist boyunca ~1-2 m kaydirabilir (noktadan
    # egriye uzaklik bu yonde neredeyse degismez); yon ve konum yine dogru olmali.
    err = np.linalg.norm(al.apply(raw) - sample, axis=1)
    assert err.mean() < 2.0
    assert err.max() < 3.0


def test_alignment_handles_mirrored_frame():
    track = asymmetric_track()
    mirrored = track.center[::5] * np.array([1.0, -1.0])
    al = align_to_track(mirrored / OPENF1_UNIT, track)
    assert np.linalg.det(al.rotation) < 0
    assert al.rms < 0.5


def test_alignment_flags_wrong_layout():
    # Farkli bir pistin turu: hizalama "ok" dememeli.
    track = asymmetric_track()
    other = stadium(straight=600.0, radius=80.0)[::5]
    assert not align_to_track(other / OPENF1_UNIT, track).ok


def test_projection_gives_distance_and_side():
    track = make_track(wavy_track(), width=6.0)
    s_c = cumulative_distance(track.center)
    i = 100
    p = track.center[i] + 2.5 * track.normals[i]  # 2.5 m saga
    s, alpha = project_to_track(p[None], track)
    assert s[0] == pytest.approx(s_c[i], abs=0.5)
    assert alpha[0] == pytest.approx(2.5, abs=0.05)


def test_unwrap_distance_is_monotonic_across_start_line():
    L = 1000.0
    s = np.array([980.0, 995.0, 5.0, 20.0])
    np.testing.assert_allclose(unwrap_distance(s, L), [980.0, 995.0, 1005.0, 1020.0])


DRS_TEST_FACTOR = 0.7


def synthetic_real_lap(points: np.ndarray, track, vehicle, drs=None) -> RealOnTrack:
    """Bilinen bir aracin hiz profilinden uretilmis 'gercek' tur.

    drs: (N,) bool, DRS'in acik oldugu orta cizgi noktalari (verilirse
    o noktalarda direnc DRS_TEST_FACTOR ile carpilir).
    """
    drs = np.zeros(len(points), bool) if drs is None else drs
    prof = speed_profile(points, vehicle, drag_scale=np.where(drs, DRS_TEST_FACTOR, 1.0))
    s_c = cumulative_distance(track.center)
    idx = np.arange(0, len(s_c), 4)
    lap = RealLap(track=track.name, year=0, driver="Test Surucu", team="", lap_time=prof.lap_time,
                  t_pos=np.zeros(0), xy_raw=np.zeros((0, 2)), t_car=np.zeros(0),
                  speed=prof.v[idx], throttle=np.zeros(0), brake=np.zeros(0), gear=np.zeros(0),
                  drs=drs[idx])
    al = Alignment(1.0, np.eye(2), np.zeros(2), 0.0, 1.0)
    return RealOnTrack(lap=lap, alignment=al, xy=points[idx], s_pos=s_c[idx],
                       alpha_pos=np.zeros(len(idx)), s_car=s_c[idx], v_car=prof.v[idx],
                       drs_car=drs[idx])


def test_calibration_recovers_known_vehicle():
    track = make_track(stadium(), width=6.0)
    pts = track.center
    truth = VEHICLES["f1"].with_(mu=2.0, cl_a=4.0, cd_a=0.9, power=550e3, v_max=np.inf)
    real = synthetic_real_lap(pts, track, truth)

    cal = calibrate(VEHICLES["f1"], [(pts, track, real)])
    assert cal.rmse_after < 0.1 * cal.rmse_before
    assert cal.rmse_after < 0.5  # m/s
    assert speed_profile(pts, cal.vehicle).lap_time == pytest.approx(real.lap.lap_time, abs=0.1)
    assert speed_rmse(pts, track, real, cal.vehicle) == pytest.approx(cal.rmse_after, rel=1e-6)


def test_drs_fit_recovers_drag_reduction():
    track = asymmetric_track()
    vh = VEHICLES["f1_2025"].with_(v_max=float("inf"))
    line = minimum_curvature_line(track)
    v = speed_profile(line.points, vh).v
    drs = v > np.quantile(v, 0.6)  # en hizli %40: "duzlukler"
    real = synthetic_real_lap(line.points, track, vh, drs=drs)

    zones = drs_zones(track, real)
    assert np.mean(zones == drs) > 0.95
    fit = fit_drs(vh, [(line.points, track, real)])
    assert fit.factor == pytest.approx(DRS_TEST_FACTOR, abs=0.03)
    assert fit.rmse_after < fit.rmse_before
