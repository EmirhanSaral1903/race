"""2025 F1 takvimindeki butun pistleri OpenF1 konum verisinden uretir.

    python scripts/make_f1_tracks.py            # hepsi (internet gerekir, ilk calistirma ~30-40 dk)
    python scripts/make_f1_tracks.py Monaco Baku

Ciktilar racing_line/f1_track_data/<pist>.csv, hazir cizgiler (lines.npz) ve ozet
docs/f1_tracks.md'dir. Ozet yalnizca butun pistler uretildiginde yazilir.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from racing_line.default_lines import racing_line, save_lines  # noqa: E402
from racing_line.f1_tracks import F1_CIRCUITS_2025, build_f1_track, load_f1_track, save_f1_track  # noqa: E402
from racing_line.speed import format_lap_time, speed_profile  # noqa: E402
from racing_line.telemetry import session_best_laps  # noqa: E402
from racing_line.f1_tracks import _session  # noqa: E402
from racing_line.vehicle import VEHICLES  # noqa: E402


NOMINAL = ("Monaco", "Singapore", "Baku", "Jeddah", "LasVegas", "Miami", "Imola", "Lusail")


def main(keys: list[str], build=build_f1_track) -> None:
    rows = []
    for key in keys:
        t0 = time.perf_counter()
        data, st = build(key)
        save_f1_track(key, data)
        save_lines([key])
        track = load_f1_track(key + " 2025")
        lt = speed_profile(racing_line(track).points, VEHICLES["f1_2025"]).lap_time
        sk = _session(2025, F1_CIRCUITS_2025[key], st.session.replace(" (islak)", ""))
        real = min(l["lap_duration"] for l in session_best_laps(sk))
        source = "nominal" if key in NOMINAL else "TUMFTM"
        rows.append(f"| {key} | {st.session} | {st.laps} | {track.length:.0f} | {st.width:.1f} ({source}) | "
                    f"{st.fit_rms:.2f} | {st.drs_share * 100:.0f} | {format_lap_time(real)} | {format_lap_time(lt)} |")
        print(rows[-1], f"{time.perf_counter() - t0:.0f} s", flush=True)
    if len(keys) == len(F1_CIRCUITS_2025):
        out = ROOT / "docs" / "f1_tracks.md"
        out.write_text(
            "# 2025 F1 takvimi pistleri (OpenF1'den uretildi)\n\n"
            "`python scripts/make_f1_tracks.py` ile uretilir. Seans: kullanilan ilk kuru seans. "
            "Genislik: TUMFTM medyani ya da nominal deger. Cizgi RMS: orta cizginin minimum-egrilik "
            "cizgisi ile pilotlarin ortalama cizgisi arasindaki fark. Model: `f1_2025` ile "
            "minimum-egrilik cizgisi (minimum-zaman cizgisi daha hizlidir).\n\n"
            "| Pist | Seans | Tur | Uzunluk [m] | Genislik [m] | Cizgi RMS [m] | DRS [%] | En iyi gercek | Model (min. egrilik) |\n"
            "|---|---|---|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n", encoding="utf-8")
        print(f"yazildi: {out}")


if __name__ == "__main__":
    main(sys.argv[1:] or list(F1_CIRCUITS_2025))
