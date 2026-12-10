"""Faz 1: Pist verisini indirme, yukleme ve yeniden ornekleme.

Veri kaynagi: TUMFTM racetrack-database (LGPL-3.0)
https://github.com/TUMFTM/racetrack-database

CSV formati (her satir pist orta cizgisi uzerinde bir nokta):
    x_m, y_m, w_tr_right_m, w_tr_left_m
Genislikler, surus yonune gore orta cizgiden saga ve sola olan mesafedir.
"""

from __future__ import annotations

import urllib.request
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.interpolate import splev, splprep

from .geometry import curvature, segment_lengths

TRACK_URL = "https://raw.githubusercontent.com/TUMFTM/racetrack-database/master/tracks/{name}.csv"
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "tracks"

AVAILABLE_TRACKS = [
    "Austin", "BrandsHatch", "Budapest", "Catalunya", "Hockenheim", "IMS",
    "Melbourne", "MexicoCity", "Montreal", "Monza", "MoscowRaceway", "Norisring",
    "Nuerburgring", "Oschersleben", "Sakhir", "SaoPaulo", "Sepang", "Shanghai",
    "Silverstone", "Sochi", "Spa", "Spielberg", "Suzuka", "YasMarina", "Zandvoort",
]


@dataclass
class Track:
    """Kapali bir pist. Tum diziler ayni uzunlukta; son nokta ilk noktaya baglanir."""

    name: str
    center: np.ndarray       # (N, 2) orta cizgi [m]
    width_right: np.ndarray  # (N,) orta cizgiden saga genislik [m]
    width_left: np.ndarray   # (N,) orta cizgiden sola genislik [m]

    @property
    def n_points(self) -> int:
        return len(self.center)

    @property
    def tangents(self) -> np.ndarray:
        """Birim teget vektorleri (merkezi fark, kapali dongu)."""
        d = np.roll(self.center, -1, axis=0) - np.roll(self.center, 1, axis=0)
        return d / np.linalg.norm(d, axis=1, keepdims=True)

    @property
    def normals(self) -> np.ndarray:
        """Surus yonune gore SAGA bakan birim normal vektorleri."""
        t = self.tangents
        return np.column_stack([t[:, 1], -t[:, 0]])

    @property
    def right_boundary(self) -> np.ndarray:
        return self.center + self.normals * self.width_right[:, None]

    @property
    def left_boundary(self) -> np.ndarray:
        return self.center - self.normals * self.width_left[:, None]

    @property
    def length(self) -> float:
        return float(segment_lengths(self.center).sum())

    @property
    def curvature(self) -> np.ndarray:
        return curvature(self.center)


def download_track(name: str, data_dir: Path = DATA_DIR, force: bool = False) -> Path:
    """Pist CSV'sini indirir (zaten varsa onbellekten kullanir)."""
    if name not in AVAILABLE_TRACKS:
        raise ValueError(f"Bilinmeyen pist '{name}'. Secenekler: {', '.join(AVAILABLE_TRACKS)}")
    data_dir.mkdir(parents=True, exist_ok=True)
    path = data_dir / f"{name}.csv"
    if force or not path.exists():
        url = TRACK_URL.format(name=name)
        print(f"Indiriliyor: {url}")
        urllib.request.urlretrieve(url, path)
    return path


def load_track_csv(path: str | Path, name: str | None = None) -> Track:
    data = np.loadtxt(path, delimiter=",", comments="#")
    center = data[:, 0:2]
    # Bazi dosyalarda son nokta ilk noktanin tekrari olabilir; kapali dongude cift sayilmasin.
    if np.linalg.norm(center[-1] - center[0]) < 1e-6:
        data = data[:-1]
    return Track(
        name=name or Path(path).stem,
        center=data[:, 0:2].copy(),
        width_right=data[:, 2].copy(),
        width_left=data[:, 3].copy(),
    )


def all_tracks() -> list[str]:
    """Once 2025 F1 takvimi (OpenF1'den uretilmis), sonra TUMFTM klasikleri."""
    from .f1_tracks import F1_TRACKS
    return F1_TRACKS + AVAILABLE_TRACKS


def load_track(name: str, step: float | None = 3.0, smoothing: float = 1.0) -> Track:
    """Pisti indirir, yukler ve (istenirse) esit aralikla yeniden ornekler.

    "<Pist> 2025" adlari 2025 takviminden uretilmis pistlerdir (f1_tracks.py).
    """
    from .f1_tracks import is_f1_track, load_f1_track
    if is_f1_track(name):
        return load_f1_track(name, step=step, smoothing=smoothing)
    track = load_track_csv(download_track(name), name=name)
    if step is not None:
        track = resample(track, step=step, smoothing=smoothing)
    return track


def resample(track: Track, step: float = 3.0, smoothing: float = 1.0) -> Track:
    """Orta cizgiyi periyodik kubik spline ile duzeltip ~`step` metre aralikla orneklendirir.

    `smoothing`: nokta basina izin verilen ortalama kare sapma [m^2]. Ham olcum
    verisindeki gurultu egriligi cok bozdugu icin hafif yumusatma gerekir.
    """
    pts = track.center
    closed = np.vstack([pts, pts[:1]])
    wr = np.append(track.width_right, track.width_right[0])
    wl = np.append(track.width_left, track.width_left[0])

    # Parametre olarak birikimli yay uzunlugunu kullan.
    u = np.concatenate([[0.0], np.cumsum(segment_lengths(pts))])
    tck, _ = splprep([closed[:, 0], closed[:, 1]], u=u, s=smoothing * len(pts), per=1)

    n_new = max(int(round(u[-1] / step)), 10)
    u_new = np.linspace(0.0, u[-1], n_new, endpoint=False)
    x, y = splev(u_new, tck)

    return Track(
        name=track.name,
        center=np.column_stack([x, y]),
        width_right=np.interp(u_new, u, wr),
        width_left=np.interp(u_new, u, wl),
    )


def drs_mask(track: Track) -> np.ndarray | None:
    """(N,) bool: 2025 DRS bolgeleri (racing_line/drs_data.py); veri yoksa None."""
    from .drs_data import DRS_ZONES
    from .f1_tracks import f1_drs_mask, is_f1_track
    from .geometry import cumulative_distance

    if is_f1_track(track.name):
        return f1_drs_mask(track)

    zones = DRS_ZONES.get(track.name)
    if not zones:
        return None
    f = cumulative_distance(track.center) / track.length
    mask = np.zeros(track.n_points, dtype=bool)
    for a, b in zones:
        mask |= (f >= a) & (f <= b) if a <= b else (f >= a) | (f <= b)
    return mask
