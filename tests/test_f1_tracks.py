import numpy as np
import pytest

from racing_line.f1_tracks import (DATA_DIR, F1_CIRCUITS_2025, F1_TRACKS, MAX_REF_GAP, _adaptive_smooth,
                                   _max_gap, _offset_track, _offsets_on, _smooth_keep_shape, inverse_center,
                                   is_f1_track)
from racing_line.optimize import minimum_curvature_line
from racing_line.track import all_tracks, drs_mask, load_track

from test_racing_line import make_track, wavy_track


def test_names():
    assert len(F1_TRACKS) == 24 and is_f1_track("Monaco 2025") and not is_f1_track("Monza")
    assert all_tracks()[:24] == F1_TRACKS and "Monza" in all_tracks()


def test_inverse_center_recovers_track_from_its_racing_line():
    # Bilinen bir pistin minimum-egrilik cizgisi "gozlem" olsun: ters cozum, ayni
    # cizgiyi ureten bir orta cizgi bulmali.
    W = 8.0
    track = make_track(wavy_track(), width=W / 2)
    observed = minimum_curvature_line(track).points
    center, rms = inverse_center(observed, W, iterations=20, step=float(np.median(
        np.linalg.norm(np.diff(observed, axis=0), axis=1))))
    assert rms < 0.3
    line = minimum_curvature_line(_offset_track(center, W / 2)).points
    tr = _offset_track(center, W / 2)
    assert np.sqrt(np.mean((_offsets_on(tr, observed) - _offsets_on(tr, line)) ** 2)) < 0.3


def test_smoothing_does_not_cut_corners():
    # R = 20 m'lik cember, sigma = 10 m: tek gauss gecisi ~2.4 m icine ceker.
    R, n = 20.0, 126
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    sig = np.full(n, 10.0 / (2 * np.pi * R / n))
    x, y = R * np.cos(a), R * np.sin(a)
    once = np.hypot(_adaptive_smooth(x, sig), _adaptive_smooth(y, sig)).mean()
    kept = np.hypot(_smooth_keep_shape(x, sig), _smooth_keep_shape(y, sig)).mean()
    assert R - once > 2.0
    assert R - kept < 0.35


def test_max_gap_includes_lap_closure():
    # Sonu eksik tur (Monaco'da Rascasse'i yok eden hata): ic araliklar kucuk, kapanis buyuk.
    a = np.linspace(0, 2 * np.pi, 200, endpoint=False)
    lap = np.column_stack([500 * np.cos(a), 500 * np.sin(a), np.full(200, 50.0)])
    assert _max_gap(lap) < MAX_REF_GAP
    assert _max_gap(lap[:180]) > MAX_REF_GAP


@pytest.mark.parametrize("key", sorted(F1_CIRCUITS_2025))
def test_generated_tracks(key):
    if not (DATA_DIR / f"{key}.csv").exists():
        pytest.skip("pist uretilmemis")
    track = load_track(key + " 2025")
    assert 3000 < track.length < 7500
    assert np.all(track.width_left + track.width_right >= 8.0)
    seg = np.linalg.norm(np.diff(track.center, axis=0), axis=1)
    assert seg.max() < 4.0  # kopukluk yok
    # Farkli bolumlerin orta cizgileri birbirine degmemeli (Suzuka'nin kopru gecisi haric).
    # Esik kucuk: Baku'de gidis ve donus yollari gercekten yan yana (~14 m).
    if key != "Suzuka":
        c, n = track.center[::3], len(track.center[::3])
        d = np.linalg.norm(c[:, None] - c[None], axis=2)
        lag = np.abs(np.arange(n)[:, None] - np.arange(n)[None])
        far = np.minimum(lag, n - lag) * 9.0 > 150.0
        assert d[far].min() > 5.0
    mask = drs_mask(track)
    if key == "LasVegas":  # 2025 seanslarinin hepsi islak: DRS hic acilmadi
        return
    assert mask is not None and 0.03 < mask.mean() < 0.5
