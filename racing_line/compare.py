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
    drs_car: np.ndarray  # (K,) bool, DRS acik
    # Tum pencere (turun iki yanindaki paylar dahil): zaman ve SUREKLI s.
    # Zaman farki analizi (delta.py) icin; sentetik turlarda bos olabilir.
    t_win: np.ndarray | None = None   # (W,) [s], tur basindan
    s_win: np.ndarray | None = None   # (W,) monoton artan orta cizgi s'si [m]


def map_real_lap(lap: RealLap, track: Track) -> RealOnTrack:
    al = align_to_track(lap.xy_raw, track)
    in_pos = (lap.t_pos >= 0) & (lap.t_pos <= lap.lap_time)
    xy = al.apply(lap.xy_raw)
    s, alpha = project_to_track(xy, track)

    s_cont = unwrap_distance(s, track.length)  # tum pencere boyunca monoton
    in_car = (lap.t_car >= 0) & (lap.t_car <= lap.lap_time)
    s_car = np.interp(lap.t_car[in_car], lap.t_pos, s_cont) % track.length

    return RealOnTrack(lap=lap, alignment=al, xy=xy[in_pos], s_pos=s[in_pos],
                       alpha_pos=alpha[in_pos], s_car=s_car, v_car=lap.speed[in_car],
                       drs_car=lap.drs[in_car], t_win=lap.t_pos, s_win=s_cont)


def speed_at(track: Track, v_on_center_index: np.ndarray, s: np.ndarray) -> np.ndarray:
    """Orta cizgi indeksine bagli bir hiz dizisini, verilen s'lerde (periyodik) okur."""
    s_c = cumulative_distance(track.center)
    L = track.length
    return np.interp(s % L, np.append(s_c, L), np.append(v_on_center_index, v_on_center_index[0]))


def speed_rmse(line_points: np.ndarray, track: Track, real: RealOnTrack, vehicle: Vehicle,
               drs: np.ndarray | None = None) -> float:
    v = speed_at(track, speed_profile(line_points, vehicle, drs=drs).v, real.s_car)
    return float(np.sqrt(np.mean((v - real.v_car) ** 2)))


@dataclass
class Calibration:
    vehicle: Vehicle
    rmse_before: float  # [m/s]
    rmse_after: float   # [m/s]


PARAMS = ("mu", "cl_a", "cd_a", "power")
BOUNDS = {"mu": (0.8, 3.2), "cl_a": (0.0, 8.0), "cd_a": (0.3, 2.5), "power": (300e3, 900e3),
          "drs_factor": (0.3, 1.0), "brake_ratio": (0.6, 1.8), "traction": (0.3, 1.0)}
PARAMS_DRS = PARAMS + ("drs_factor",)
PARAMS_GRIP = PARAMS_DRS + ("brake_ratio", "traction")  # surtunme elipsi + cekis


def calibrate(base: Vehicle, cases: list[tuple[np.ndarray, Track, RealOnTrack]],
              params: tuple[str, ...] = PARAMS) -> Calibration:
    """Bir veya birden cok pistin gercek hiz verisine arac parametrelerini uydurur.

    cases:  (yaris cizgisi noktalari, pist, gercek tur) uclulerinin listesi.
    params: uydurulacak parametreler. "drs_factor" dahilse DRS bolgeleri
            gercek turun DRS verisinden alinir.
    """
    zones = [drs_zones(t, r) if "drs_factor" in params else None for _, t, r in cases]
    original = base
    base = base.with_(v_max=np.inf)  # gercek araclarda son hizi direnc + guc belirler
    x0 = np.array([getattr(base, p) for p in params], dtype=float)
    lo = np.array([BOUNDS[p][0] for p in params])
    hi = np.array([BOUNDS[p][1] for p in params])
    scale = hi - lo  # parametreleri ~[0, 1] araligina olcekle

    def vehicle_from(z: np.ndarray) -> Vehicle:
        return base.with_(**dict(zip(params, lo + z * scale)))

    def residuals(z: np.ndarray) -> np.ndarray:
        vh = vehicle_from(z)
        res = []
        for (pts, track, real), mask in zip(cases, zones):
            v = speed_at(track, speed_profile(pts, vh, drs=mask).v, real.s_car)
            res.append((v - real.v_car) / np.sqrt(len(real.v_car)))  # pist basina esit agirlik
        return np.concatenate(res)

    def rmse(vh: Vehicle) -> float:
        return float(np.sqrt(np.mean([speed_rmse(p, t, r, vh, z) ** 2
                                      for (p, t, r), z in zip(cases, zones)])))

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
                            log=print, drs: bool = False, relax: float = 0.5,
                            extra: tuple[str, ...] = ()) -> JointCalibration:
    """Araci ve minimum-zaman cizgisini birlikte kalibre eder.

    Tek basina calibrate(), araci SABIT bir cizgiye (orn. minimum egrilik)
    uydurur. O cizgi gercekte surulenden farkliysa (orn. daha dar), parametreler
    bunu telafi eder: tutus fazla tahmin edilir ve ayni arac minimum-zaman
    cizgisinde gercekten saniyelerce hizli cikar. Burada iki adim yakinsayana
    kadar sirayla yapilir:

        1) mevcut aracla her pist icin minimum-zaman cizgisini bul
        2) araci bu cizgiler uzerinde gercek hiz verisine uydur

    tol: pist basina tur suresi degisimi bu kadar saniyenin altina inince dur.
    drs: DRS'i modele kat: cizgiler gercek turun DRS bolgeleriyle optimize edilir
         ve drs_factor da uydurulur.
    extra: ek uydurulacak parametreler (orn. ("brake_ratio", "traction")).
    relax: yeni parametrelerin agirligi (1 = sondumsuz). mu ve ClA birbirinin
           yerine gecebildigi icin sondumsuz yineleme iki cozum arasinda gidip
           gelebiliyor; eski ve yeni degerlerin ortalamasi bunu bastirir.
    """
    from .min_time import minimum_time_line
    from .optimize import minimum_curvature_line

    vehicle = base
    params = (PARAMS_DRS if drs else PARAMS) + tuple(extra)
    zones = [drs_zones(t, r) if drs else None for t, r in zip(tracks, reals)]
    if drs and vehicle.drs_factor == 1.0:
        vehicle = vehicle.with_(drs_factor=0.7)
    starts = [minimum_curvature_line(t) for t in tracks]
    prev = None
    history = []
    lines = starts
    for it in range(1, iterations + 1):
        lines = [minimum_time_line(t, vehicle, start=s, knot_spacing=knot_spacing, drs=z).line
                 for t, s, z in zip(tracks, starts, zones)]
        cal = calibrate(vehicle, [(ln.points, t, r) for ln, t, r in zip(lines, tracks, reals)], params)
        if it == 1:
            vehicle = cal.vehicle
        else:
            vehicle = cal.vehicle.with_(**{p: (1 - relax) * getattr(vehicle, p) + relax * getattr(cal.vehicle, p)
                                           for p in params})
        times = [speed_profile(ln.points, vehicle, drs=z).lap_time for ln, z in zip(lines, zones)]
        history.append({**{p: getattr(vehicle, p) for p in params}, "iteration": it,
                        "lap_times": times, "rmse": cal.rmse_after})
        log(f"  tur {it}: mu={vehicle.mu:.3f} ClA={vehicle.cl_a:.2f} CdA={vehicle.cd_a:.2f} "
            f"P={vehicle.power / 1e3:.0f} kW DRS={vehicle.drs_factor:.2f} "
            f"fren={vehicle.brake_ratio:.2f} cekis={vehicle.traction:.2f} | " + ", ".join(f"{t:.2f}" for t in times)
            + f" | RMSE {cal.rmse_after * 3.6:.1f} km/h")
        if prev is not None and max(abs(a - b) for a, b in zip(times, prev)) < tol:
            break
        prev = times
    else:
        # Yakinsamadi: mu/ClA iki cozum arasinda gidip geliyorsa son iki turun
        # ortalamasi ikisinin ortasidir.
        if len(history) >= 2:
            last = history[-2:]
            vehicle = vehicle.with_(**{p: float(np.mean([h[p] for h in last])) for p in params})
            log("  yakinsamadi: son iki turun ortalamasi alindi")
    # Son arac icin cizgileri bir kez daha optimize et (cizgi ve arac tutarli olsun).
    lines = [minimum_time_line(t, vehicle, start=s, knot_spacing=knot_spacing, drs=z).line
             for t, s, z in zip(tracks, starts, zones)]
    return JointCalibration(vehicle=vehicle, lines=lines, history=history)


# --------------------------------------------------------------------------- #
# DRS
# --------------------------------------------------------------------------- #
# Siralamada DRS bolgelerinde arka kanat acilir ve hava direnci belirgin
# bicimde azalir. Temel model bunu bilmez; tek bir CdA tum tur icin ortalama
# bir deger olur (duzluklerde fazla, viraj cikislarinda az direnc).

def drs_zones(track: Track, real: RealOnTrack) -> np.ndarray:
    """(N,) bool: gercek turda DRS'in acik oldugu orta cizgi noktalari."""
    s_c = cumulative_distance(track.center)
    order = np.argsort(real.s_car)
    s, d = real.s_car[order], real.drs_car[order].astype(float)
    L = track.length
    # Periyodik enterpolasyon: uclara bir tur onceki/sonraki ornekleri ekle.
    s = np.concatenate([s[-1:] - L, s, s[:1] + L])
    d = np.concatenate([d[-1:], d, d[:1]])
    return np.interp(s_c, s, d) > 0.5


@dataclass
class DrsFit:
    vehicle: Vehicle    # CdA'si DRS KAPALI degeri olan arac
    factor: float       # DRS acikken direnc carpani (CdA_acik = factor * CdA)
    rmse_before: float  # [m/s] DRS'siz, verilen aracla
    rmse_after: float   # [m/s]


def fit_drs(base: Vehicle, cases: list[tuple[np.ndarray, Track, RealOnTrack]]) -> DrsFit:
    """CdA (DRS kapali) ve DRS direnc carpanini gercek hiz verisine uydurur.

    Diger parametreler (mu, ClA, P) sabit tutulur: DRS yalnizca direnci
    degistirir, bu yuzden ikisi ayri ayri ayirt edilebilir.
    """
    base = base.with_(v_max=np.inf)
    zones = [drs_zones(track, real) for _, track, real in cases]

    def residuals(x, drs_on=True):
        cd_a, factor = x
        vh = base.with_(cd_a=cd_a)
        res = []
        for (pts, track, real), z in zip(cases, zones):
            scale = np.where(z, factor, 1.0) if drs_on else None
            v = speed_at(track, speed_profile(pts, vh, drag_scale=scale).v, real.s_car)
            res.append((v - real.v_car) / np.sqrt(len(real.v_car)))
        return np.concatenate(res)

    def rmse(r: np.ndarray) -> float:
        return float(np.sqrt(np.sum(r**2) / len(cases)))

    sol = least_squares(residuals, [base.cd_a, 0.8], bounds=([0.3, 0.2], [2.5, 1.0]), diff_step=1e-3)
    cd_a, factor = sol.x
    return DrsFit(vehicle=base.with_(cd_a=float(cd_a)), factor=float(factor),
                  rmse_before=rmse(residuals([base.cd_a, 1.0], drs_on=False)),
                  rmse_after=rmse(sol.fun))
