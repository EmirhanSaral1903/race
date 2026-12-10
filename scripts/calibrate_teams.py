"""Her takimin her sezondaki aracini kalibre eder ve racing_line/team_data.py'ye yazar.

    python scripts/calibrate_teams.py   # internet gerekir; ilk calistirma ~20-30 dk

Yalnizca kuru siralama seanslari kullanilir (OpenF1 weather: rainfall). Pist
cizgileri (f1_2025 minimum-zaman, DRS dahil) data/lines altinda onbellege alinir.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from racing_line import load_track  # noqa: E402
from racing_line.compare import drs_zones, map_real_lap  # noqa: E402
from racing_line.geometry import cumulative_distance  # noqa: E402
from racing_line.min_time import minimum_time_line  # noqa: E402
from racing_line.teams import FIT_PARAMS, TEAM_LINEAGE, TeamCase, fit_team  # noqa: E402
from racing_line.telemetry import (fetch_fastest_lap, session_drivers, session_key,  # noqa: E402
                                   session_was_wet)
from racing_line.track import drs_mask  # noqa: E402
from racing_line.vehicle import VEHICLES  # noqa: E402

YEARS = [2023, 2024, 2025]
TRACKS = ["Monza", "Spa", "Suzuka", "Silverstone", "Budapest", "Austin",
          "Zandvoort", "Montreal", "Sakhir", "SaoPaulo"]
LINE_DIR = ROOT / "data" / "lines"


def race_line(name: str):
    """f1_2025 minimum-zaman cizgisi (onbellekli)."""
    track = load_track(name)
    path = LINE_DIR / f"{name}_f1_2025.npy"
    if path.exists():
        return track, np.load(path)
    t0 = time.perf_counter()
    pts = minimum_time_line(track, VEHICLES["f1_2025"], drs=drs_mask(track)).line.points
    LINE_DIR.mkdir(parents=True, exist_ok=True)
    np.save(path, pts)
    print(f"  cizgi {name}: {time.perf_counter() - t0:.0f} s", flush=True)
    return track, pts


def main() -> None:
    records = []
    lines = {}
    for year in YEARS:
        dry = []
        for name in TRACKS:
            sk = session_key(name, year)
            if session_was_wet(sk):
                print(f"{year} {name}: islak seans, atlandi", flush=True)
                continue
            dry.append((name, sk))
        teams: dict[str, dict] = {}
        for name, sk in dry:
            for d in session_drivers(sk).values():
                teams.setdefault(d["team_name"], d)
        for team, info in sorted(teams.items()):
            cases = []
            for name, _ in dry:
                if name not in lines:
                    lines[name] = race_line(name)
                track, pts = lines[name]
                try:
                    real = map_real_lap(fetch_fastest_lap(name, year, team=team), track)
                except LookupError as e:
                    print(f"  {year} {team} {name}: {e}", flush=True)
                    continue
                if not real.alignment.ok:
                    continue
                cases.append(TeamCase(track=name, points=pts, drs=drs_zones(track, real),
                                      s_center=cumulative_distance(track.center), length=track.length,
                                      s_car=real.s_car, v_car=real.v_car, lap_time=real.lap.lap_time,
                                      driver=real.lap.driver))
            if len(cases) < 3:
                print(f"{year} {team}: yetersiz veri ({len(cases)} pist)", flush=True)
                continue
            t0 = time.perf_counter()
            fit = fit_team(cases)
            v = fit.vehicle
            err = np.array(list(fit.lap_errors.values()))
            print(f"{year} {team:16s} mu={v.mu:.2f} ClA={v.cl_a:.2f} CdA={v.cd_a:.2f} P={v.power / 1e3:.0f} "
                  f"DRS={v.drs_factor:.2f} cekis={v.traction:.2f} | RMSE {fit.rmse * 3.6:.1f} km/h | "
                  f"tur hatasi ort {err.mean():+.2f} s (|maks| {np.abs(err).max():.2f}) | "
                  f"{len(cases)} pist, {time.perf_counter() - t0:.0f} s", flush=True)
            records.append({
                "year": year, "team": team, "lineage": TEAM_LINEAGE.get(team, team),
                "color": "#" + (info.get("team_colour") or "888888"),
                "drivers": sorted({c.driver for c in cases}),
                "params": {p: round(float(getattr(v, p)), 4 if p != "power" else -2) for p in FIT_PARAMS},
                "rmse_kmh": round(fit.rmse * 3.6, 2),
                "laps": {c.track: {"real": round(c.lap_time, 3), "driver": c.driver,
                                   "model_error": round(fit.lap_errors[c.track], 3)} for c in cases},
            })

    src = ('"""Takim-sezon arac profilleri (scripts/calibrate_teams.py uretir; elle duzenlemeyin).\n\n'
           "Her kayit: sezon, takim, renk, suruculer, kalibre parametreler, hiz hatasi ve\n"
           "kalibrasyonda kullanilan kuru siralama turlari (gercek sure, model hatasi).\n"
           '"""\n\n'
           "TEAM_CARS: list[dict] = " + json.dumps(records, indent=1, ensure_ascii=False) + "\n")
    src = src.replace(": true", ": True").replace(": false", ": False").replace(": null", ": None")
    (ROOT / "racing_line" / "team_data.py").write_text(src, encoding="utf-8")
    print(f"{len(records)} takim-sezon yazildi.")


if __name__ == "__main__":
    main()
