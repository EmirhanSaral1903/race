"""README'deki tum sonuc tablolarini yeniden hesaplar ve docs/results.md'ye yazar.

    python scripts/reproduce.py            # her sey (internet gerekir, ~5 dk)
    python scripts/reproduce.py --offline  # yalnizca Faz 2-3 (OpenF1 gerektirmez)
    python scripts/reproduce.py --joint    # + ortak kalibrasyonu bastan calistirir (~10 dk)

Tum sayilar deterministiktir (sabit tohum); kod degistiginde README ile
karsilastirmak icin kullanilir.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from racing_line import load_track  # noqa: E402
from racing_line.geometry import cumulative_distance, curvature  # noqa: E402
from racing_line.optimize import curvature_cost, minimum_curvature_line  # noqa: E402
from racing_line.speed import format_lap_time, speed_profile  # noqa: E402
from racing_line.vehicle import VEHICLES  # noqa: E402

CALIB_TRACKS = ["Monza", "Spa", "Suzuka"]
HELD_OUT = ["Silverstone", "Budapest", "Austin"]
ALIGN_TRACKS = ["Suzuka", "Monza", "Budapest", "Spa", "Austin", "Silverstone",
                "Melbourne", "Catalunya", "YasMarina"]
MIN_TIME_TRACKS = ["Monza", "Suzuka", "Spa", "Silverstone"]

out: list[str] = []


def emit(line: str = "") -> None:
    print(line, flush=True)
    out.append(line)


def table(header: list[str], rows: list[list[str]]) -> None:
    emit("| " + " | ".join(header) + " |")
    emit("|" + "|".join("------" for _ in header) + "|")
    for r in rows:
        emit("| " + " | ".join(r) + " |")
    emit()


def signed(x: float) -> str:
    return f"{x:+.2f} s"


def mean_deviation(line, real) -> float:
    """Gercek konumlarin yaris cizgisine ortalama yanal uzakligi [m]."""
    s = np.append(cumulative_distance(line.track.center), line.track.length)
    a = np.append(line.alpha, line.alpha[0])
    return float(np.mean(np.abs(np.interp(real.s_pos % line.track.length, s, a) - real.alpha_pos)))


def phase2_3(lines: dict) -> None:
    emit("## Faz 2: Minimum egrilik")
    rows = []
    for name, (tr, ln) in lines.items():
        c0, c1 = curvature_cost(tr.center), curvature_cost(ln.points)
        r0 = 1 / np.abs(curvature(tr.center)).max()
        r1 = 1 / np.abs(ln.curvature).max()
        rows.append([name, f"{c0:.3f}", f"{c1:.3f} ({(c1 / c0 - 1) * 100:+.0f}%)", f"{r0:.1f} m -> {r1:.1f} m"])
    table(["Pist", "kappa^2 orta", "kappa^2 yaris", "En dar yaricap"], rows)

    emit("## Faz 3: Tur suresi (minimum egrilik cizgisi)")
    rows = []
    for name, (tr, ln) in lines.items():
        for key in ("f1", "gt3", "road"):
            if key == "road" and name != "Monza":
                continue
            vh = VEHICLES[key]
            t0, t1 = speed_profile(tr.center, vh).lap_time, speed_profile(ln.points, vh).lap_time
            rows.append([name, vh.name, format_lap_time(t0), f"**{format_lap_time(t1)}**", f"{t0 - t1:.1f} s"])
    table(["Pist", "Arac", "Orta cizgi", "Yaris cizgisi", "Kazanc"], rows)

    tr = load_track("Monza", step=1.5)
    t15 = speed_profile(minimum_curvature_line(tr).points, VEHICLES["f1"]).lap_time
    t3 = speed_profile(lines["Monza"][1].points, VEHICLES["f1"]).lap_time
    emit(f"Adim yakinsamasi (Monza, F1): 3 m {t3:.3f} s, 1.5 m {t15:.3f} s, fark {abs(t3 - t15):.3f} s")
    emit()


def phase4_5(lines: dict, joint: bool) -> None:
    from racing_line.compare import calibrate_with_min_time, map_real_lap, speed_rmse
    from racing_line.delta import time_delta
    from racing_line.min_time import minimum_time_line
    from racing_line.track import drs_mask
    from racing_line.telemetry import align_to_track, fetch_fastest_lap

    def get(name):
        if name not in lines:
            tr = load_track(name)
            lines[name] = (tr, minimum_curvature_line(tr))
        return lines[name]

    emit("## Faz 4: Hizalama")
    rows = []
    reals = {}
    for name in ALIGN_TRACKS:
        tr = load_track(name)
        lap = fetch_fastest_lap(name, 2025)
        al = align_to_track(lap.xy_raw, tr)
        rows.append([name, f"{al.rms:.1f} m", f"{al.coverage * 100:.0f}%", "ok" if al.ok else "UYARI"])
        if name in CALIB_TRACKS + HELD_OUT:
            reals[name] = map_real_lap(lap, get(name)[0])
    table(["Pist", "RMS", "Kapsama", "Durum"], rows)

    vh = VEHICLES["f1_2025"]
    if joint:
        emit("## Ortak kalibrasyon (minimum zaman cizgisi + parametreler)")
        jc = calibrate_with_min_time(VEHICLES["f1_2025"], [get(n)[0] for n in CALIB_TRACKS],
                                     [reals[n] for n in CALIB_TRACKS], log=emit, drs=True,
                                     iterations=8, tol=0.03, extra=("brake_ratio", "traction"))
        v = jc.vehicle
        emit(f"Sonuc: mu={v.mu:.4f} cl_a={v.cl_a:.4f} cd_a={v.cd_a:.4f} power={v.power:.0f} W "
             f"drs_factor={v.drs_factor:.4f} brake_ratio={v.brake_ratio:.4f} traction={v.traction:.4f}")
        emit()
        vh = v

    emit(f"## Faz 4-5: `{vh.name}` ile tur sureleri (mu={vh.mu:.3f}, ClA={vh.cl_a:.2f}, "
         f"CdA={vh.cd_a:.2f}, P={vh.power / 1e3:.0f} kW, DRS x{vh.drs_factor:.2f}, fren x{vh.brake_ratio:.2f}, cekis x{vh.traction:.2f})")
    rows, mt_rows, delta_rows = [], [], []
    for name in CALIB_TRACKS + HELD_OUT + [n for n in MIN_TIME_TRACKS if n not in CALIB_TRACKS + HELD_OUT]:
        tr, mc = get(name)
        drs = drs_mask(tr)
        n_starts = 3 if name in MIN_TIME_TRACKS else 1
        t0 = time.perf_counter()
        res = minimum_time_line(tr, vh, start=mc, n_starts=n_starts, drs=drs)
        sec = time.perf_counter() - t0
        real = reals[name]
        tr_real = real.lap.lap_time
        kind = "kalibrasyon" if name in CALIB_TRACKS else "test"
        rows.append([name, kind, format_lap_time(tr_real),
                     f"{format_lap_time(res.start_lap_time)} ({signed(res.start_lap_time - tr_real)})",
                     f"{format_lap_time(res.lap_time)} ({signed(res.lap_time - tr_real)})",
                     f"{speed_rmse(mc.points, tr, real, vh, drs) * 3.6:.1f} / "
                     f"{speed_rmse(res.line.points, tr, real, vh, drs) * 3.6:.1f}"])
        d = time_delta(tr, speed_profile(res.line.points, vh, drs=drs), real)
        best = max(d.corners, key=lambda c: c.gain)
        worst = min(d.corners, key=lambda c: c.gain)
        delta_rows.append([name, str(len(d.corners)),
                           f"V{best.number} @ {best.apex:.0f} m: {best.gain:+.2f} s "
                           f"({best.v_min_model * 3.6:.0f} / {best.v_min_real * 3.6:.0f} km/h)",
                           f"V{worst.number} @ {worst.apex:.0f} m: {worst.gain:+.2f} s "
                           f"({worst.v_min_model * 3.6:.0f} / {worst.v_min_real * 3.6:.0f} km/h)"])
        if name in MIN_TIME_TRACKS:
            spread = max(res.start_times) - min(res.start_times)
            mt_rows.append([name, format_lap_time(res.start_lap_time), format_lap_time(res.lap_time),
                            f"{res.start_lap_time - res.lap_time:.2f} s", f"{spread:.2f} s",
                            f"{mean_deviation(mc, real):.2f} -> {mean_deviation(res.line, real):.2f} m",
                            f"~{sec:.0f} s"])
    table(["Pist", "Rol", "Gercek pole", "Min egrilik", "Min zaman", "Hiz RMSE km/h (egrilik / zaman)"], rows)

    emit("## Faz 5: Minimum zaman (10 m dugum, 3 baslangic)")
    table(["Pist", "Min egrilik", "Min zaman", "Kazanc", "Yayilim", "Gercek cizgiye sapma", "Sure"], mt_rows)

    emit("## Zaman farki: modelin en cok kazandigi / kaybettigi viraj bolumu (min-zaman cizgisi)")
    emit("Parantez icinde viraj minimum hizi: model / gercek.")
    emit()
    table(["Pist", "Viraj bolumu", "En cok kazandigi", "En cok kaybettigi"], delta_rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--joint", action="store_true")
    ap.add_argument("--out", default=str(ROOT / "docs" / "results.md"))
    args = ap.parse_args()

    t0 = time.perf_counter()
    emit("# Yeniden uretilen sonuclar")
    emit()
    emit("`python scripts/reproduce.py` ciktisi. README'deki tablolar buradan alinir.")
    emit()
    lines = {}
    for name in CALIB_TRACKS:
        tr = load_track(name)
        lines[name] = (tr, minimum_curvature_line(tr))
    phase2_3(lines)
    if not args.offline:
        phase4_5(lines, args.joint)
    emit(f"_Toplam sure: {time.perf_counter() - t0:.0f} s_")
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
