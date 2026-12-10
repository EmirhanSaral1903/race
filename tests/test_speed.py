import numpy as np
import pytest

from racing_line.geometry import curvature, curvature_window
from racing_line.optimize import minimum_curvature_line
from racing_line.speed import CURVATURE_BASELINE, cornering_limit, format_lap_time, speed_profile
from racing_line.vehicle import VEHICLES, G

from test_racing_line import circle, make_track, wavy_track


def stadium(straight: float = 800.0, radius: float = 60.0, step: float = 2.0) -> np.ndarray:
    """Iki duzluk + iki yarim cember: hizlanma, frenleme ve viraj iceren pist."""
    n_s = int(straight / step)
    n_c = int(np.pi * radius / step)
    x1 = np.linspace(0, straight, n_s, endpoint=False)
    th = np.linspace(-np.pi / 2, np.pi / 2, n_c, endpoint=False)
    parts = [
        np.column_stack([x1, np.zeros(n_s)]),
        np.column_stack([straight + radius * np.cos(th), radius + radius * np.sin(th)]),
        np.column_stack([straight - x1, np.full(n_s, 2 * radius)]),
        np.column_stack([-radius * np.cos(th), radius - radius * np.sin(th)]),
    ]
    return np.vstack(parts)


def test_circle_constant_speed():
    # Aerosuz arac, sabit yaricapli cember: v = sqrt(mu g R) her yerde.
    road = VEHICLES["road"]
    R = 80.0
    prof = speed_profile(circle(R, n=600), road)
    v_expected = np.sqrt(road.mu * G * R)
    np.testing.assert_allclose(prof.v, v_expected, rtol=1e-3)
    assert prof.lap_time == pytest.approx(2 * np.pi * R / v_expected, rel=1e-3)


def test_downforce_removes_limit_in_fast_corners():
    f1 = VEHICLES["f1"]
    k_aero = 0.5 * 1.225 * f1.cl_a / f1.mass
    gentle = 0.5 * f1.mu * k_aero  # bastirma kuvveti bu egriligi tek basina tasir
    v = cornering_limit(np.array([gentle, 0.05]), f1)
    assert v[0] == f1.v_max
    assert v[1] < f1.v_max


@pytest.mark.parametrize("key", sorted(VEHICLES))
def test_friction_circle_respected(key):
    vh = VEHICLES[key]
    pts = stadium()
    prof = speed_profile(pts, vh)
    # Lastigin boylamsal ivmesi = toplam ivme + hava direnci payi (hizlanmada da
    # frenlemede de). ax bir parcanin ortalamasi oldugundan kucuk bir tolerans var.
    # Surtunme elipsi: hizlanmada boylamsal eksen cekis x frenleme orani kadar.
    tire_long = prof.ax + vh.drag(prof.v) / vh.mass
    long_axis = vh.brake_ratio * np.where(tire_long > 0, vh.traction, 1.0)
    v_hi = np.maximum(prof.v, np.roll(prof.v, -1))
    g = vh.grip(v_hi)
    usage = np.hypot(tire_long / (long_axis * g), prof.ay / g)
    assert np.all(usage <= 1.02 + 0.05 / g)
    kappa = curvature(pts, curvature_window(pts, CURVATURE_BASELINE))  # modelle ayni taban
    assert np.all(prof.v <= cornering_limit(kappa, vh) + 1e-6)
    assert np.all(prof.v > 0)


def test_stadium_accelerates_and_brakes():
    prof = speed_profile(stadium(), VEHICLES["gt3"])
    assert prof.ax.max() > 2.0     # duzlukta hizlaniyor
    assert prof.ax.min() < -10.0   # virajdan once sert frenliyor
    corner_v = np.sqrt(VEHICLES["gt3"].mu * G * 60.0)
    assert prof.v.min() >= corner_v * 0.99  # aero sayesinde en az aerosuz viraj hizi kadar


def test_racing_line_is_faster_than_centerline():
    track = make_track(wavy_track(), width=6.0)
    line = minimum_curvature_line(track)
    vh = VEHICLES["gt3"]
    assert speed_profile(line.points, vh).lap_time < speed_profile(track.center, vh).lap_time


def test_more_grip_is_faster():
    pts = stadium()
    gt3 = VEHICLES["gt3"]
    wet = gt3.with_(mu=gt3.mu * 0.6)
    assert speed_profile(pts, gt3).lap_time < speed_profile(pts, wet).lap_time


def test_format_lap_time():
    assert format_lap_time(80.463) == "1:20.463"
    assert format_lap_time(59.0) == "0:59.000"


def test_curvature_window_suppresses_point_noise():
    # 2 cm'lik nokta gurultusu, genis tabanli egrilikte cok daha az etki yapar;
    # cember uzerinde ise taban sonucu degistirmez.
    R = 100.0
    pts = circle(R, n=210)  # ~3 m aralik
    for k in (1, 3):
        np.testing.assert_allclose(curvature(pts, k), 1 / R, rtol=1e-9)
    noisy = pts + np.random.default_rng(0).normal(0, 0.02, pts.shape)
    err1 = np.abs(curvature(noisy, 1) - 1 / R).max()
    err3 = np.abs(curvature(noisy, 3) - 1 / R).max()
    assert err3 < err1 / 4


def test_traction_limit_slows_acceleration_but_not_braking():
    from racing_line.speed import _accel, _brake
    vh = VEHICLES["f1_2025"].with_(power=5e6, traction=1.0, brake_ratio=1.0)  # motor sinirsiz
    low = vh.with_(traction=0.5)
    assert _accel(30.0, 0.0, low) < _accel(30.0, 0.0, vh)
    assert _brake(30.0, 0.0, low) == _brake(30.0, 0.0, vh)
    strong = vh.with_(brake_ratio=1.4)
    assert _brake(30.0, 0.0, strong) > _brake(30.0, 0.0, vh)
    # Daha kotu cekis tur suresini uzatir, daha guclu fren kisaltir.
    pts = stadium()
    t = speed_profile(pts, vh).lap_time
    assert speed_profile(pts, low).lap_time > t > speed_profile(pts, strong).lap_time
