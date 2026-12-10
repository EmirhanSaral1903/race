"""Faz 4: Gercek tur ile model karsilastirmasi ve arac parametresi kalibrasyonu.

Karsilastirma, pist orta cizgisi boyunca mesafe (s) uzerinden yapilir:
gercek konumlar orta cizgiye izdusurulur, arac verisi (hiz) zamana gore bu
s'ye eslenir. Model hizlari da yaris cizgisi noktalari orta cizgiyle birebir
eslestigi icin ayni s ekseninde okunur.

Kalibrasyon
-----------
Hazir profillerdeki arac parametreleri tahmindir. Gercek hiz verisine en iyi
uyan parametreler en kucuk kareler ile bulunur:

    min_theta  sum_j ( v_model(s_j; theta) - v_gercek_j )^2
    theta = (mu, ClA, CdA, P)   (kutle sabit: yalnizca oranlar ayirt edilebilir)

Model hizlari BIZIM yaris cizgimiz uzerinde hesaplanir; dolayisiyla cizgi
farklari da parametrelere yansir. Asiri uyumu gormek icin bir pistte
kalibre edip baska pistlerde tahmin etmek (capraz dogrulama) gerekir.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import least_squares

from .geometry import cumulative_distance
from .speed import speed_profile
from .telemetry import Alignment, RealLap, align_to_track, project_to_track, unwrap_distance
from .track import Track
from .vehicle import Vehicle


@dataclass
class RealOnTrack:
    lap: RealLap
    alignment: Alignment
    xy: np.ndarray       # (M, 2) hizalanmis konumlar (tur penceresi) [m]
    s_pos: np.ndarray    # (M,) konumlarin orta cizgi s'si [m]
    alpha_pos: np.ndarray  # (M,) konumlarin orta cizgiden saga kaymasi [m]
    s_car: np.ndarray    # (K,) hiz orneklerinin s'si, [0, L) [m]
    v_car: np.ndarray    # (K,) [m/s]


def map_real_lap(lap: RealLap, track: Track) -> RealOnTrack:
    al = align_to_track(lap.xy_raw, track)
    in_pos = (lap.t_pos >= 0) & (lap.t_pos <= lap.lap_time)
    xy = al.apply(lap.xy_raw)
    s, alpha = project_to_track(xy, track)

    s_cont = unwrap_distance(s, track.length)  # tum pencere boyunca monoton
    in_car = (lap.t_car >= 0) & (lap.t_car <= lap.lap_time)
    s_car = np.interp(lap.t_car[in_car], lap.t_pos, s_cont) % track.length

    return RealOnTrack(lap=lap, alignment=al, xy=xy[in_pos], s_pos=s[in_pos],
                       alpha_pos=alpha[in_pos], s_car=s_car, v_car=lap.speed[in_car])


def speed_at(track: Track, v_on_center_index: np.ndarray, s: np.ndarray) -> np.ndarray:
    """Orta cizgi indeksine bagli bir hiz dizisini, verilen s'lerde (periyodik) okur."""
    s_c = cumulative_distance(track.center)
    L = track.length
    return np.interp(s % L, np.append(s_c, L), np.append(v_on_center_index, v_on_center_index[0]))


def speed_rmse(line_points: np.ndarray, track: Track, real: RealOnTrack, vehicle: Vehicle) -> float:
    v = speed_at(track, speed_profile(line_points, vehicle).v, real.s_car)
    return float(np.sqrt(np.mean((v - real.v_car) ** 2)))


@dataclass
class Calibration:
    vehicle: Vehicle
    rmse_before: float  # [m/s]
    rmse_after: float   # [m/s]


PARAMS = ("mu", "cl_a", "cd_a", "power")
BOUNDS = {"mu": (0.8, 2.5), "cl_a": (0.0, 8.0), "cd_a": (0.3, 2.5), "power": (300e3, 900e3)}


def calibrate(base: Vehicle, cases: list[tuple[np.ndarray, Track, RealOnTrack]]) -> Calibration:
    """Bir veya birden cok pistin gercek hiz verisine arac parametrelerini uydurur.

    cases: (yaris cizgisi noktalari, pist, gercek tur) uclulerinin listesi.
    """
    original = base
    base = base.with_(v_max=np.inf)  # gercek araclarda son hizi direnc + guc belirler
    x0 = np.array([getattr(base, p) for p in PARAMS], dtype=float)
    lo = np.array([BOUNDS[p][0] for p in PARAMS])
    hi = np.array([BOUNDS[p][1] for p in PARAMS])
    scale = hi - lo  # parametreleri ~[0, 1] araligina olcekle

    def vehicle_from(z: np.ndarray) -> Vehicle:
        return base.with_(**dict(zip(PARAMS, lo + z * scale)))

    def residuals(z: np.ndarray) -> np.ndarray:
        vh = vehicle_from(z)
        res = []
        for pts, track, real in cases:
            v = speed_at(track, speed_profile(pts, vh).v, real.s_car)
            res.append((v - real.v_car) / np.sqrt(len(real.v_car)))  # pist basina esit agirlik
        return np.concatenate(res)

    def rmse(vh: Vehicle) -> float:
        return float(np.sqrt(np.mean([speed_rmse(p, t, r, vh) ** 2 for p, t, r in cases])))

    z0 = np.clip((x0 - lo) / scale, 0, 1)
    sol = least_squares(residuals, z0, bounds=(0, 1), diff_step=1e-3, x_scale=1.0)
    fitted = vehicle_from(sol.x).with_(name=f"{base.name} (kalibre)")
    return Calibration(vehicle=fitted, rmse_before=rmse(original), rmse_after=rmse(fitted))


@dataclass
class JointCalibration:
    vehicle: Vehicle
    lines: list           # her pist icin son minimum-zaman cizgisi (RacingLine)
    history: list[dict]   # her turda parametreler ve pist basina tur sureleri


def calibrate_with_min_time(base: Vehicle, tracks: list[Track], reals: list[RealOnTrack],
                            iterations: int = 4, tol: float = 0.05, knot_spacing: float = 10.0,
                            log=print) -> JointCalibration:
    """Araci ve minimum-zaman cizgisini birlikte kalibre eder.

    Tek basina calibrate(), araci SABIT bir cizgiye (orn. minimum egrilik)
    uydurur. O cizgi gercekte surulenden farkliysa (orn. daha dar), parametreler
    bunu telafi eder: tutus fazla tahmin edilir ve ayni arac minimum-zaman
    cizgisinde gercekten saniyelerce hizli cikar. Burada iki adim yakinsayana
    kadar sirayla yapilir:

        1) mevcut aracla her pist icin minimum-zaman cizgisini bul
        2) araci bu cizgiler uzerinde gercek hiz verisine uydur

    tol: pist basina tur suresi degisimi bu kadar saniyenin altina inince dur.
    """
    from .min_time import minimum_time_line
    from .optimize import minimum_curvature_line

    vehicle = base
    starts = [minimum_curvature_line(t) for t in tracks]
    prev = None
    history = []
    lines = starts
    for it in range(1, iterations + 1):
        lines = [minimum_time_line(t, vehicle, start=s, knot_spacing=knot_spacing).line
                 for t, s in zip(tracks, starts)]
        cal = calibrate(vehicle, [(ln.points, t, r) for ln, t, r in zip(lines, tracks, reals)])
        vehicle = cal.vehicle
        times = [speed_profile(ln.points, vehicle).lap_time for ln in lines]
        history.append({"iteration": it, "mu": vehicle.mu, "cl_a": vehicle.cl_a,
                        "cd_a": vehicle.cd_a, "power": vehicle.power, "lap_times": times,
                        "rmse": cal.rmse_after})
        log(f"  tur {it}: mu={vehicle.mu:.3f} ClA={vehicle.cl_a:.2f} CdA={vehicle.cd_a:.2f} "
            f"P={vehicle.power / 1e3:.0f} kW | " + ", ".join(f"{t:.2f}" for t in times)
            + f" | RMSE {cal.rmse_after * 3.6:.1f} km/h")
        if prev is not None and max(abs(a - b) for a, b in zip(times, prev)) < tol:
            break
        prev = times
    # Son arac icin cizgileri bir kez daha optimize et (cizgi ve arac tutarli olsun).
    lines = [minimum_time_line(t, vehicle, start=s, knot_spacing=knot_spacing).line
             for t, s in zip(tracks, starts)]
    return JointCalibration(vehicle=vehicle, lines=lines, history=history)
