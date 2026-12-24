"""2025 pistleri icin onceden hesaplanmis minimum-egrilik cizgileri.

Cizgi arac profilinden bagimsizdir, bu yuzden varsayilan genislik ve payla bir kez
hesaplanip saklanir: uygulama ilk acilista saniyelerce beklemez. Kayit, pist CSV'sinin
ozetiyle birlikte tutulur; pist yeniden uretilir ama cizgi uretilmezse eski cizgi
sessizce kullanilmaz, yeniden hesaplanir. Uretim: scripts/make_f1_tracks.py
"""

from __future__ import annotations

import zlib
from functools import lru_cache
from pathlib import Path

import numpy as np

from .f1_tracks import DATA_DIR, SUFFIX, is_f1_track
from .optimize import RacingLine, minimum_curvature_line
from .track import Track, load_track

PATH = DATA_DIR / "lines.npz"
VEHICLE_WIDTH, SAFETY_MARGIN = 2.0, 0.5


def _checksum(key: str) -> int:
    data = np.loadtxt(DATA_DIR / f"{key}.csv", delimiter=",", skiprows=1)
    return zlib.crc32(np.round(data * 100).astype("<i8").tobytes())


@lru_cache(maxsize=1)
def _stored() -> dict[str, np.ndarray]:
    if not PATH.exists():
        return {}
    with np.load(PATH) as f:
        return {k: f[k] for k in f.files}


def stored_line(track: Track) -> RacingLine | None:
    """Kayitli cizgi; yoksa ya da pist verisi/ornekleme degismisse None."""
    if not is_f1_track(track.name):
        return None
    key = track.name.removesuffix(SUFFIX)
    d = _stored()
    if key not in d or int(d[f"{key}_crc"]) != _checksum(key) or len(d[key]) != track.n_points:
        return None
    alpha = d[key].astype(float)
    return RacingLine(track=track, alpha=alpha, points=track.center + alpha[:, None] * track.normals)


def racing_line(track: Track, vehicle_width: float = VEHICLE_WIDTH,
                safety_margin: float = SAFETY_MARGIN) -> RacingLine:
    """Minimum-egrilik cizgisi: varsayilan ayarlarda kayittan, degilse hesaplanarak."""
    if vehicle_width == VEHICLE_WIDTH and safety_margin == SAFETY_MARGIN:
        line = stored_line(track)
        if line is not None:
            return line
    return minimum_curvature_line(track, vehicle_width, safety_margin)


def save_lines(keys: list[str], path: Path = PATH) -> None:
    """Verilen pistlerin cizgilerini hesaplar ve kayda ekler."""
    d = dict(_stored())
    for key in keys:
        line = minimum_curvature_line(load_track(key + SUFFIX), VEHICLE_WIDTH, SAFETY_MARGIN)
        d[key] = line.alpha.astype(np.float32)
        d[f"{key}_crc"] = np.array(_checksum(key), dtype=np.int64)
    np.savez_compressed(path, **d)
    _stored.cache_clear()
