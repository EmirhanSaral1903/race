from dataclasses import replace

import numpy as np
import pytest

from racing_line.compare import RealOnTrack
from racing_line.delta import _model_time, time_delta
from racing_line.optimize import minimum_curvature_line
from racing_line.speed import speed_profile
from racing_line.vehicle import VEHICLES

from test_compare import asymmetric_track, synthetic_real_lap


def with_window(real: RealOnTrack, track, profile, start_index: int, speedup: float = 1.0) -> RealOnTrack:
    """Sentetik tura zaman-konum penceresi ekler: tur start_index'te baslar.

    speedup > 1: gercek tur her yerde o oranda hizli.
    """
    from racing_line.geometry import cumulative_distance
    real.v_car = real.v_car * speedup
    real.lap = replace(real.lap, lap_time=profile.lap_time / speedup)
    T = _model_time(track, profile) / speedup
    s = np.append(cumulative_distance(track.center), track.length)
    s_win = np.concatenate([s[start_index:-1], track.length + s[:start_index + 1]])
    t_abs = np.concatenate([T[start_index:-1], T[-1] + T[:start_index + 1]])
    real.t_win, real.s_win = t_abs - t_abs[0], s_win
    return real


def test_delta_is_zero_for_identical_lap():
    track = asymmetric_track()
    vh = VEHICLES["gt3"]
    line = minimum_curvature_line(track)
    prof = speed_profile(line.points, vh)
    real = with_window(synthetic_real_lap(line.points, track, vh), track, prof, start_index=57)
    d = time_delta(track, prof, real)
    # Hiz 4 noktada bir (~12 m) orneklendigi icin integral kucuk bir enterpolasyon
    # hatasi tasir: turun %0.3'unden az. Tur sonunda fark tam sifir (olcekleme).
    assert np.abs(d.delta).max() < 0.003 * prof.lap_time
    assert abs(d.delta[-1]) < 1e-9
    assert d.corners and all(abs(c.gain) < 0.003 * prof.lap_time for c in d.corners)


def test_delta_accumulates_lap_time_difference_over_corners():
    track = asymmetric_track()
    vh = VEHICLES["gt3"]
    line = minimum_curvature_line(track)
    prof = speed_profile(line.points, vh)
    real = with_window(synthetic_real_lap(line.points, track, vh), track, prof, 0, speedup=1.05)
    d = time_delta(track, prof, real)
    lap_diff = prof.lap_time - prof.lap_time / 1.05
    assert d.delta[-1] == pytest.approx(lap_diff, rel=1e-6)  # tur sonunda tam tur farki
    # Bolumler turu kapsar: kazanclarin toplami tur farkinin eksi isaretlisi.
    assert sum(c.gain for c in d.corners) == pytest.approx(-d.delta[-1], abs=1e-9)
