import numpy as np
import pytest

from racing_line.geometry import cumulative_distance
from racing_line.optimize import minimum_curvature_line
from racing_line.speed import speed_profile
from racing_line.speed_jax import _params, make_speed_fn
from racing_line.teams import TeamCase, fit_team
from racing_line.vehicle import VEHICLES

from test_compare import asymmetric_track


def test_jax_speed_profile_matches_numpy():
    track = asymmetric_track()
    pts = minimum_curvature_line(track).points
    vh = VEHICLES["f1_2025"]
    v = speed_profile(pts, vh).v
    drs = v > np.quantile(v, 0.6)
    f = make_speed_fn(pts, drs)
    vj = np.asarray(f(_params(vh), vh.drs_factor))
    np.testing.assert_allclose(vj, speed_profile(pts, vh, drs=drs).v, atol=1e-6)


def test_fit_team_recovers_lap_times_of_known_car():
    # Bilinen bir "takim araci"nin iki pistte urettigi tura uydurma: hiz ve
    # tur suresi neredeyse birebir geri gelmeli.
    true = VEHICLES["f1_2025"].with_(power=700e3, cd_a=1.3, traction=0.45, drs_factor=0.7)
    cases = []
    for scale in (1.0, 1.4):
        track = asymmetric_track()
        track = type(track)(name=f"T{scale}", center=track.center * scale,
                            width_right=track.width_right, width_left=track.width_left)
        pts = minimum_curvature_line(track).points
        v = speed_profile(pts, true).v
        drs = v > np.quantile(v, 0.7)
        prof = speed_profile(pts, true, drs=drs)
        s = cumulative_distance(track.center)
        idx = np.arange(0, len(s), 3)
        cases.append(TeamCase(track=track.name, points=pts, drs=drs, s_center=s, length=track.length,
                              s_car=s[idx], v_car=prof.v[idx], lap_time=prof.lap_time, driver="Test"))
    fit = fit_team(cases, prior=0.1)
    assert fit.rmse * 3.6 < 1.0  # km/h
    for err in fit.lap_errors.values():
        assert abs(err) < 0.05
    assert fit.vehicle.power == pytest.approx(true.power, rel=0.15)
