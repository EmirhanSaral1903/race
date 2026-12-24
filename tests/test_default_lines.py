import numpy as np
import pytest

from racing_line import default_lines
from racing_line.default_lines import racing_line, stored_line
from racing_line.f1_tracks import F1_TRACKS
from racing_line.optimize import minimum_curvature_line
from racing_line.track import load_track


@pytest.mark.parametrize("name", F1_TRACKS)
def test_every_track_has_a_current_line_within_bounds(name):
    track = load_track(name)
    line = stored_line(track)
    assert line is not None, "scripts/make_f1_tracks.py yeniden calistirilmali"
    assert np.all(line.alpha <= track.width_right - 1.5 + 1e-3)
    assert np.all(line.alpha >= -(track.width_left - 1.5) - 1e-3)


def test_stored_line_matches_fresh_solution():
    track = load_track("Monaco 2025")
    fresh = minimum_curvature_line(track)
    assert np.abs(stored_line(track).alpha - fresh.alpha).max() < 0.05


def test_stale_or_nondefault_settings_are_recomputed(monkeypatch):
    track = load_track("Monaco 2025")
    assert stored_line(load_track("Monaco 2025", step=5.0)) is None
    calls = []
    monkeypatch.setattr(default_lines, "minimum_curvature_line", lambda *a: calls.append(a))
    racing_line(track, 2.0, 1.0)
    monkeypatch.setattr(default_lines, "_checksum", lambda key: -1)
    racing_line(track)
    assert len(calls) == 2
