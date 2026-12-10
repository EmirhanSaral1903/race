"""2025 siralama pole turlarindan DRS bolgelerini cikarip racing_line/drs_data.py'ye yazar.

    python scripts/make_drs_zones.py   # internet gerekir

Bolgeler orta cizgi boyunca pist uzunlugunun KESRI olarak saklanir; boylece
farkli nokta araliklariyla (--step) yuklenen pistlerde de gecerlidir. Hizalamasi
basarisiz (pist duzeni degismis) pistler atlanir.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from racing_line import load_track  # noqa: E402
from racing_line.compare import drs_zones, map_real_lap  # noqa: E402
from racing_line.geometry import cumulative_distance  # noqa: E402
from racing_line.telemetry import OPENF1_CIRCUITS, fetch_fastest_lap  # noqa: E402

MIN_ZONE = 50.0  # [m] daha kisa acik parcalar gurultu sayilir


def intervals(mask: np.ndarray, s: np.ndarray, length: float) -> list[tuple[float, float]]:
    """Periyodik bool maskedeki ardisik True parcalari -> [(bas, son)] kesir olarak."""
    if mask.all() or not mask.any():
        return []
    shift = int(np.argmin(mask))  # bir False noktadan basla: parcalar bolunmesin
    m = np.roll(mask, -shift)
    idx = np.roll(np.arange(len(mask)), -shift)
    out = []
    i = 0
    while i < len(m):
        if m[i]:
            j = i
            while j + 1 < len(m) and m[j + 1]:
                j += 1
            a, b = s[idx[i]], s[idx[j]]
            if (b - a) % length >= MIN_ZONE:
                out.append((float(round(a / length, 4)), float(round(b / length, 4))))
            i = j + 1
        else:
            i += 1
    return sorted(out)


def main() -> None:
    lines = []
    for name in sorted(OPENF1_CIRCUITS):
        try:
            track = load_track(name)
            real = map_real_lap(fetch_fastest_lap(name, 2025), track)
        except Exception as e:  # noqa: BLE001
            print(f"{name}: atlandi ({e})")
            continue
        if not real.alignment.ok:
            print(f"{name}: atlandi (hizalama RMS {real.alignment.rms:.1f} m)")
            continue
        zones = intervals(drs_zones(track, real), cumulative_distance(track.center), track.length)
        print(f"{name}: {len(zones)} bolge {zones}")
        lines.append(f"    {name!r}: {zones},")
    src = ('"""2025 siralama pole turlarindan cikarilmis DRS bolgeleri (scripts/make_drs_zones.py uretir).\n\n'
           'Her bolge (baslangic, bitis): orta cizgi boyunca pist uzunlugunun kesri.\n'
           'Bitis < baslangic ise bolge baslangic/bitis cizgisini kesiyor demektir.\n"""\n\n'
           "DRS_ZONES: dict[str, list[tuple[float, float]]] = {\n" + "\n".join(lines) + "\n}\n")
    (ROOT / "racing_line" / "drs_data.py").write_text(src, encoding="utf-8")


if __name__ == "__main__":
    main()
