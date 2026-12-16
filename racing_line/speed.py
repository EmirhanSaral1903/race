"""Faz 3: Hiz profili ve tur suresi (ileri-geri gecis yontemi).

Verilen bir cizgi (nokta dizisi) ve arac icin her noktadaki en yuksek hiz
uc adimda bulunur:

1) Viraj limiti: Yanal ivme v^2 * kappa, tutusu asamaz. Bastirma kuvveti
   tutusu v^2 ile arttirdigi icin:

       v^2 |kappa| <= mu (g + k v^2)   ,  k = 1/2 rho ClA / m
       -> v_lat = sqrt(mu g / (|kappa| - mu k))   (payda <= 0 ise sinir yok)

2) Ileri gecis (hizlanma): Her noktadan bir sonrakine, surtunme cemberinde
   virajdan arta kalan boylamsal tutus ve motor gucuyle hizlanilir:

       a = min( sqrt(grip^2 - (v^2 kappa)^2),  P / (m v) ) - F_drag / m
       v_{i+1}^2 = v_i^2 + 2 a ds

3) Geri gecis (frenleme): Ayni islem sondan basa, frenleme ivmesiyle yapilir;
   boylece arac her virajin limitine zamaninda yavaslayabilir. Hava direnci
   frenlemeye yardim eder:

       b = sqrt(grip^2 - (v^2 kappa)^2) + F_drag / m

Pist kapali bir dongu oldugundan gecisler, viraj limitinin en dusuk oldugu
noktadan baslatilir: orada hiz kesinlikle viraj limitine esittir.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .geometry import curvature, curvature_window, segment_lengths

# Hiz modelinde egrilik, her iki yanda bu kadar metre otedeki noktalardan
# gecen cemberle hesaplanir. 3 m aralikli komsu noktalar kullanildiginda 2 cm'lik
# bir kivrim ~0.004 1/m egrilik gurultusu yaratiyordu (aero esigi ~0.006
# mertebesinde): tur suresi santimetrik dalgalanmalara fiziksel olmayan sekilde
# duyarliydi. Cember uzerinde sonuc tabandan bagimsiz oldugundan viraj
# yaricaplari bozulmaz.
CURVATURE_BASELINE = 9.0  # [m]
from .vehicle import G, Vehicle


@dataclass
class SpeedProfile:
    points: np.ndarray  # (N, 2) cizgi [m]
    s: np.ndarray       # (N,) noktanin cizgi boyunca konumu [m]
    v: np.ndarray       # (N,) hiz [m/s]
    v_lat: np.ndarray   # (N,) yalnizca viraj limiti [m/s]
    ax: np.ndarray      # (N,) boylamsal ivme [m/s^2] (i -> i+1 parcasi)
    ay: np.ndarray      # (N,) yanal ivme [m/s^2]
    lap_time: float     # [s]
    vehicle: Vehicle

    @property
    def length(self) -> float:
        return float(self.s[-1] + np.linalg.norm(self.points[0] - self.points[-1]))


def cornering_limit(kappa: np.ndarray, vehicle: Vehicle) -> np.ndarray:
    """Yalnizca yanal tutusa gore her noktadaki azami hiz [m/s]."""
    k_aero = 0.5 * vehicle.rho * vehicle.cl_a / vehicle.mass
    denom = np.abs(kappa) - vehicle.mu * k_aero
    with np.errstate(divide="ignore"):
        v = np.where(denom > 0, np.sqrt(vehicle.mu * G / np.maximum(denom, 1e-300)), np.inf)
    return np.minimum(v, vehicle.v_max)


def _remaining_grip(v: float, kappa: float, vehicle: Vehicle) -> float:
    """Surtunme elipsinde virajdan arta kalan boylamsal (frenleme) ivme kapasitesi.

    (ax / (b G))^2 + (ay / G)^2 <= 1,  G = yanal tutus, b = brake_ratio
    """
    total = vehicle.grip(v)
    lat = v * v * abs(kappa)
    return vehicle.brake_ratio * np.sqrt(max(total * total - lat * lat, 0.0))


def _accel(v: float, kappa: float, vh: Vehicle, drag_scale: float = 1.0) -> float:
    engine = vh.power / (vh.mass * max(v, 1.0))
    traction = vh.traction * _remaining_grip(v, kappa, vh)
    return min(traction, engine) - drag_scale * vh.drag(v) / vh.mass


def _brake(v: float, kappa: float, vh: Vehicle, drag_scale: float = 1.0) -> float:
    return _remaining_grip(v, kappa, vh) + drag_scale * vh.drag(v) / vh.mass


def speed_profile(points: np.ndarray, vehicle: Vehicle,
                  curvature_baseline: float = CURVATURE_BASELINE,
                  drag_scale: np.ndarray | None = None,
                  drs: np.ndarray | None = None) -> SpeedProfile:
    """Kapali bir cizgi icin hiz profili ve tur suresi.

    drag_scale: (N,) her noktada hava direnci carpani (orn. DRS acikken < 1).
                Viraj limitini etkilemez; yalnizca hizlanma ve frenlemeyi degistirir.
    drs:        (N,) bool DRS bolgeleri; drag_scale verilmemisse aracin
                drs_factor'u bu bolgelerde uygulanir.
    """
    n = len(points)
    if drag_scale is None:
        drag_scale = vehicle.drag_scale(drs)
    scale = np.ones(n) if drag_scale is None else np.asarray(drag_scale, dtype=float)
    kappa = curvature(points, curvature_window(points, curvature_baseline))
    ds = segment_lengths(points)  # ds[i]: i -> i+1
    v_lat = cornering_limit(kappa, vehicle)
    if not np.isfinite(v_lat).any():
        raise ValueError("Cizgi hicbir yerde viraj limitine takilmiyor (v_max verin).")

    # En sinirlayici noktayi basa al: orada v = v_lat kesin.
    i0 = int(np.argmin(v_lat))
    order = np.roll(np.arange(n), -i0)
    k, d, vl, sc = kappa[order], ds[order], v_lat[order], scale[order]

    # Ileri gecis (hizlanma). Indeks n, dongu basina (0) denk gelir.
    # Baslangic hizi viraj limitidir; ancak cekis zayifsa uzun bir virajda
    # direnc araci limitin altina dusurebilir. Tur sonunda varilan hiz daha
    # dusukse ileri gecis bu hizdan bir kez daha yapilir.
    v = np.empty(n + 1)
    v[0] = vl[0]
    for _ in range(2):
        for i in range(n):
            limit = vl[(i + 1) % n]
            v2 = v[i] ** 2 + 2.0 * _accel(v[i], k[i], vehicle, sc[i]) * d[i]
            v[i + 1] = min(limit, np.sqrt(max(v2, 0.0)))
        if v[n] >= v[0]:
            break
        v[0] = v[n]

    # Geri gecis (frenleme).
    v[n] = v[0] = min(v[0], v[n])
    for i in range(n - 1, -1, -1):
        v2 = v[i + 1] ** 2 + 2.0 * _brake(v[i + 1], k[(i + 1) % n], vehicle, sc[(i + 1) % n]) * d[i]
        v[i] = min(v[i], np.sqrt(v2))
    v = v[:n]

    # Orijinal siraya geri don.
    v_out = np.empty(n)
    v_out[order] = v
    v_next = np.roll(v_out, -1)
    lap_time = float(np.sum(2.0 * ds / (v_out + v_next)))
    ax = (v_next**2 - v_out**2) / (2.0 * ds)
    ay = v_out**2 * kappa
    s = np.concatenate([[0.0], np.cumsum(ds)[:-1]])

    return SpeedProfile(points=points, s=s, v=v_out, v_lat=v_lat, ax=ax, ay=ay,
                        lap_time=lap_time, vehicle=vehicle)


def format_lap_time(t: float) -> str:
    m, sec = divmod(t, 60.0)
    return f"{int(m)}:{sec:06.3f}"
