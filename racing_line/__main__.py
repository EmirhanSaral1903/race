"""Komut satiri: python -m racing_line --track Monza"""

from __future__ import annotations

import argparse
from pathlib import Path

from .optimize import minimum_curvature_line
from .plot import plot_racing_line, plot_track, summary
from .track import AVAILABLE_TRACKS, load_track


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="Pist verisinden minimum egrilik yaris cizgisi hesaplar.")
    p.add_argument("--track", default="Monza", choices=AVAILABLE_TRACKS)
    p.add_argument("--step", type=float, default=3.0, help="Nokta araligi [m]")
    p.add_argument("--vehicle-width", type=float, default=2.0, help="Arac genisligi [m]")
    p.add_argument("--safety-margin", type=float, default=0.5, help="Her iki yanda guvenlik payi [m]")
    p.add_argument("--out", type=Path, default=Path("outputs"))
    args = p.parse_args(argv)

    track = load_track(args.track, step=args.step)
    print(f"{track.name}: {track.length:.0f} m, {track.n_points} nokta")
    print("Pist cizimi:", plot_track(track, args.out / f"{track.name}_track.png"))

    line = minimum_curvature_line(track, args.vehicle_width, args.safety_margin)
    print(f"\n{'':22}{'Orta cizgi':>12}{'Yaris cizgisi':>15}")
    for key, (c, r) in summary(line).items():
        print(f"{key:22}{c:>12}{r:>15}")
    print("\nYaris cizgisi:", plot_racing_line(line, args.out / f"{track.name}_racing_line.png"))


if __name__ == "__main__":
    main()
