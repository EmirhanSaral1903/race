import numpy as np
import pytest

from racing_line.f1_tracks import (DATA_DIR, F1_CIRCUITS_2025, F1_TRACKS, _offset_track, _offsets_on,
                                   inverse_center, is_f1_track)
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


@pytest.mark.parametrize("key", sorted(F1_CIRCUITS_2025))
def test_generated_tracks(key):
    if not (DATA_DIR / f"{key}.csv").exists():
        pytest.skip("pist uretilmemis")
    track = load_track(key + " 2025")
    assert 3000 < track.length < 7500
    assert np.all(track.width_left + track.width_right >= 8.0)
    seg = np.linalg.norm(np.diff(track.center, axis=0), axis=1)
    assert seg.max() < 4.0  # kopukluk yok
    mask = drs_mask(track)
    if key == "LasVegas":  # 2025 seanslarinin hepsi islak: DRS hic acilmadi
        return
    assert mask is not None and 0.03 < mask.mean() < 0.5
