"""DRS etkisi: gercek siralama turlarindan DRS'in direnc azaltmasini ve tur suresine katkisini olcer.

    python scripts/drs.py   # internet gerekir, ~2 dk; sonuc docs/drs.md

Her pist icin `f1_2025` ile minimum-zaman cizgisi bulunur. Bu cizgi uzerinde
CdA (DRS kapali) ve DRS direnc carpani, gercek hiz verisine birlikte uydurulur
(mu, ClA, P sabit). DRS'in tur suresi etkisi = ayni arac, DRS bolgelerinde
direnc azaltilmis vs azaltilmamis.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from racing_line import load_track  # noqa: E402
from racing_line.compare import drs_zones, fit_drs, map_real_lap, speed_at  # noqa: E402
from racing_line.geometry import cumulative_distance  # noqa: E402
from racing_line.min_time import minimum_time_line  # noqa: E402
from racing_line.speed import speed_profile  # noqa: E402
from racing_line.telemetry import fetch_fastest_lap  # noqa: E402
from racing_line.vehicle import VEHICLES  # noqa: E402

TRACKS = ["Monza", "Spa", "Suzuka", "Silverstone", "Budapest", "Austin"]


def zone_rmse(points, track, real, vh, scale, zones) -> float:
    """Yalnizca DRS acik orneklerde hiz hatasi [km/h]."""
    v = speed_at(track, speed_profile(points, vh, drag_scale=scale).v, real.s_car)
    m = real.drs_car
    return float(np.sqrt(np.mean((v[m] - real.v_car[m]) ** 2)) * 3.6)


def main() -> None:
    base = VEHICLES["f1_2025"]
    out = ["# DRS etkisi (2025 siralama, pole turlari)", "",
           "`python scripts/drs.py` ciktisi. Her pistte ayri uydurma; cizgi: `f1_2025` minimum-zaman.", "",
           "| Pist | DRS acik mesafe | CdA kapali | DRS carpani | Hiz RMSE (tur) | Hiz RMSE (DRS bolgesi) | DRS tur kazanci |",
           "|------|------|------|------|------|------|------|"]
    factors = []
    for name in TRACKS:
        track = load_track(name)
        real = map_real_lap(fetch_fastest_lap(name, 2025), track)
        line = minimum_time_line(track, base).line
        zones = drs_zones(track, real)
        fit = fit_drs(base, [(line.points, track, real)])
        vh = fit.vehicle
        scale = np.where(zones, fit.factor, 1.0)
        t_on = speed_profile(line.points, vh, drag_scale=scale).lap_time
        t_off = speed_profile(line.points, vh).lap_time
        ds = np.diff(np.append(cumulative_distance(track.center), track.length))
        share = float(ds[zones].sum() / track.length)
        z_before = zone_rmse(line.points, track, real, base.with_(v_max=np.inf), None, zones)
        z_after = zone_rmse(line.points, track, real, vh, scale, zones)
        factors.append(fit.factor)
        row = (f"| {name} | {share * 100:.0f}% | {vh.cd_a:.2f} | {fit.factor:.2f} | "
               f"{fit.rmse_before * 3.6:.1f} -> {fit.rmse_after * 3.6:.1f} km/h | "
               f"{z_before:.1f} -> {z_after:.1f} km/h | {t_off - t_on:.2f} s |")
        print(row, flush=True)
        out.append(row)
    out += ["", f"Ortalama DRS carpani: {np.mean(factors):.2f} (direnc azalmasi ~%{(1 - np.mean(factors)) * 100:.0f})"]
    print(out[-1])
    (ROOT / "docs" / "drs.md").write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
