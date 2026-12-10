"""Faz 5: Minimum-zaman yaris cizgisi.

Minimum egrilik cizgisi aracin ozelliklerini bilmez: virajlari olabildigince
acar ama bir virajdan erken ve hizli cikmak icin girisi biraz sikmanin, ya da
uzun bir duzlugun onundeki virajda cikis hizini korumanin daha degerli
oldugunu goremez. Burada cizgi dogrudan TUR SURESINE gore optimize edilir.

Yontem
------
Baslangic cizgisinin uzerine yumusak bir sapma eklenir:

    alpha = alpha_ref + B c

B, orta cizgi boyunca esit aralikli dugumleri olan periyodik kubik spline
tabanidir; spline sayesinde cizgi her zaman puruzsuz kalir. Amac:

    min_c   T(alpha_ref + B c)  +  w * sum( sinir_ihlali^2 )

T, Faz 3'teki hiz profilinin tur suresidir. Gradyani JAX ile kesin olarak ve
tek bir geri gecisle bulunur (speed_jax.py, ~1 ms); L-BFGS-B ile cozulur.

Saglamlik icin:
- Kabadan inceye: once seyrek dugumlerle (genel sekil), sonra sik dugumlerle
  (ayrinti). Seyrek asama kotu yerel optimumlara takilmayi azaltir.
- Ceza devamliligi: w kucuk baslar ve artar; sona dogru sinir ihlali
  sifirlanir, sondaki kirpma cizgiyi bozmaz.
- Cok baslangic: minimum egrilik cizgisi ve ondan belirli (tohumu sabit)
  puruzsuz sapmalarla uretilmis cizgilerden baslanir; en iyisi secilir.

Sinirlama: T(alpha) konveks degildir ve her yerde turevli degildir; sonuc,
denenen baslangiclar arasindaki en iyi yerel optimumdur.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import minimize

from .geometry import cumulative_distance
from .optimize import RacingLine, minimum_curvature_line
from .track import Track
from .vehicle import Vehicle


@dataclass
class MinTimeResult:
    line: RacingLine
    start_line: RacingLine
    start_lap_time: float
    lap_time: float
    history: list[float] = field(default_factory=list)  # gecerli cizgilerin tur sureleri
    start_times: list[float] = field(default_factory=list)  # her baslangicin sonucu
    seconds: float = 0.0


def periodic_spline_basis(s: np.ndarray, length: float, n_knots: int) -> np.ndarray:
    """(len(s), n_knots) matris: her sutun, bir dugumde 1, digerlerinde 0 olan periyodik kubik spline."""
    knots = np.linspace(0.0, length, n_knots, endpoint=False)
    x = np.append(knots, length)
    B = np.empty((len(s), n_knots))
    for k in range(n_knots):
        y = np.zeros(n_knots + 1)
        y[k] = 1.0
        if k == 0:
            y[-1] = 1.0  # periyodiklik: ilk ve son deger esit
        B[:, k] = CubicSpline(x, y, bc_type="periodic")(s)
    return B


def _smooth_perturbation(s: np.ndarray, length: float, amplitude: float, rng,
                         min_wavelength: float = 150.0) -> np.ndarray:
    """Pist boyunca puruzsuz rastgele sapma.

    En kisa dalga boyu pist uzunlugundan bagimsiz olarak `min_wavelength`
    metredir; boylece kisa pistlerde de bozulma zikzaga donusmez.
    """
    out = np.zeros_like(s)
    for k in range(1, max(int(length / min_wavelength), 1) + 1):
        out += rng.normal() / k * np.sin(2 * np.pi * k * s / length + rng.uniform(0, 2 * np.pi))
    return amplitude * out / np.abs(out).max()


def minimum_time_line(
    track: Track,
    vehicle: Vehicle,
    start: RacingLine | None = None,
    vehicle_width: float = 2.0,
    safety_margin: float = 0.5,
    knot_spacing: float = 10.0,
    n_starts: int = 1,
    max_iter: int = 300,
    penalties: tuple[float, ...] = (1.0, 100.0, 1e4),
    seed: int = 0,
    callback=None,
    drs: np.ndarray | None = None,
) -> MinTimeResult:
    """Pist sinirlari icinde tur suresini en aza indiren cizgiyi bulur.

    start:        ana baslangic cizgisi (verilmezse minimum egrilik cizgisi).
    knot_spacing: en ince asamadaki spline dugum araligi [m]; once 4x ve 2x
                  aralikla kaba asamalar cozulur.
    n_starts:     denenecek baslangic sayisi (1 = yalnizca ana baslangic).
    max_iter:     her (asama, ceza) icin L-BFGS-B iterasyon siniri.
    penalties:    sirayla kullanilan sinir ihlali cezalari [s / m^2].
    seed:         ek baslangiclar icin rastgele tohum (sonuc tekrarlanabilir).
    callback:     (adim, en_iyi_tur_suresi) ile cagrilir (orn. ilerleme cubugu).
    drs:          (N,) bool DRS bolgeleri; aracin drs_factor'u orada uygulanir.
    """
    from .speed_jax import make_lap_time  # JAX yalnizca burada gerekli

    t_start = time.perf_counter()
    margin = vehicle_width / 2.0 + safety_margin
    if start is None:
        start = minimum_curvature_line(track, vehicle_width, safety_margin)

    center, normals = track.center, track.normals
    lb = -(track.width_left - margin)
    ub = track.width_right - margin
    s = cumulative_distance(center)
    lap_time, lap_time_and_grad = make_lap_time(center, normals, vehicle, drs=drs)

    spacings = [knot_spacing * 4, knot_spacing * 2, knot_spacing]
    bases = [periodic_spline_basis(s, track.length, max(int(round(track.length / ks)), 8))
             for ks in spacings]

    start_time = lap_time(start.alpha)
    history = [start_time]
    best = {"alpha": start.alpha.copy(), "time": start_time}
    step = [0]

    def record(alpha_feasible: np.ndarray) -> None:
        t = lap_time(alpha_feasible)
        history.append(t)
        if t < best["time"]:
            best["alpha"], best["time"] = alpha_feasible.copy(), t
        step[0] += 1
        if callback is not None:
            callback(step[0], best["time"])

    def optimize_from(alpha0: np.ndarray) -> np.ndarray:
        # Cizgi = referans + puruzsuz spline duzeltmesi. Referans (minimum
        # egrilik cizgisi) 3 m cozunurlukteki ayrintiyi korur; onu spline'a
        # oturtmak bile santimetrelik dalgalanma ve belirgin sure kaybi yaratir.
        # Ara adimlarda ASLA kirpma (np.clip) yapilmaz: kirpma cizgide kirik
        # olusturur, puruzsuz duzeltme o kirigi silemez ve kirik sonraki
        # asamalara tasinarak optimizasyonu kotu yerel minimumlara kilitler.
        # Sinirlar yalnizca artan ceza ile saglanir.
        alpha_ref = alpha0.copy()
        for B in bases:
            c = np.zeros(B.shape[1])
            for w in penalties:
                def fun(c, B=B, w=w):
                    a = alpha_ref + B @ c
                    viol = np.maximum(a - ub, 0.0) - np.maximum(lb - a, 0.0)  # isaretli
                    t, g = lap_time_and_grad(a)
                    return t + w * float(viol @ viol), B.T @ (g + 2.0 * w * viol)

                c = minimize(fun, c, jac=True, method="L-BFGS-B",
                             callback=lambda ck, B=B: record(np.clip(alpha_ref + B @ ck, lb, ub)),
                             options={"maxiter": max_iter, "ftol": 1e-12, "gtol": 1e-8}).x
            alpha_ref = alpha_ref + B @ c  # kirpmadan bir sonraki asamaya
        final = np.clip(alpha_ref, lb, ub)  # son ceza buyuk: kirpma milimetrik
        record(final)
        return final

    rng = np.random.default_rng(seed)
    starts = [start.alpha]
    width = (ub - lb).min()
    for _ in range(max(n_starts, 1) - 1):
        starts.append(start.alpha + _smooth_perturbation(s, track.length, 0.15 * width, rng))

    start_times = []
    for a0 in starts:
        start_times.append(lap_time(optimize_from(a0)))

    alpha = best["alpha"]
    line = RacingLine(track=track, alpha=alpha, points=center + alpha[:, None] * normals,
                      iterations=step[0])
    return MinTimeResult(line=line, start_line=start, start_lap_time=start_time,
                         lap_time=best["time"], history=history, start_times=start_times,
                         seconds=time.perf_counter() - t_start)
