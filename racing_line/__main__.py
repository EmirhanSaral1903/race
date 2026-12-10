"""Komut satiri: python -m racing_line --track Monza --vehicle f1"""

from __future__ import annotations

import argparse
from pathlib import Path

from .optimize import minimum_curvature_line
from .plot import plot_racing_line, plot_speed, plot_track, summary
from .speed import format_lap_time, speed_profile
from .track import AVAILABLE_TRACKS, load_track
from .vehicle import VEHICLES


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="Pist verisinden yaris cizgisi, hiz profili ve tur suresi hesaplar.")
    p.add_argument("--track", default="Monza", choices=AVAILABLE_TRACKS)
    p.add_argument("--vehicle", default="f1", choices=sorted(VEHICLES), help="Hazir arac profili")
    p.add_argument("--mu", type=float, help="Lastik surtunme katsayisini degistir (orn. yagmur icin dusur)")
    p.add_argument("--power", type=float, help="Motor gucu [kW]")
    p.add_argument("--mass", type=float, help="Arac kutlesi [kg]")
    p.add_argument("--step", type=float, default=3.0, help="Nokta araligi [m]")
    p.add_argument("--vehicle-width", type=float, default=2.0, help="Arac genisligi [m]")
    p.add_argument("--safety-margin", type=float, default=0.5, help="Her iki yanda guvenlik payi [m]")
    p.add_argument("--out", type=Path, default=Path("outputs"))
    args = p.parse_args(argv)

    vehicle = VEHICLES[args.vehicle]
    overrides = {k: v for k, v in {"mu": args.mu, "mass": args.mass,
                                    "power": args.power * 1e3 if args.power else None}.items()
                 if v is not None}
    if overrides:
        vehicle = vehicle.with_(**overrides)

    track = load_track(args.track, step=args.step)
    print(f"{track.name}: {track.length:.0f} m, {track.n_points} nokta")
    print("Pist cizimi:", plot_track(track, args.out / f"{track.name}_track.png"))

    line = minimum_curvature_line(track, args.vehicle_width, args.safety_margin)
    center_prof = speed_profile(track.center, vehicle)
    race_prof = speed_profile(line.points, vehicle)

    rows = dict(summary(line))
    rows[f"Tur suresi ({vehicle.name})"] = (format_lap_time(center_prof.lap_time),
                                            format_lap_time(race_prof.lap_time))
    rows["Maks hiz [km/h]"] = (f"{center_prof.v.max() * 3.6:.0f}", f"{race_prof.v.max() * 3.6:.0f}")
    rows["Min hiz [km/h]"] = (f"{center_prof.v.min() * 3.6:.0f}", f"{race_prof.v.min() * 3.6:.0f}")

    print(f"\n{'':26}{'Orta cizgi':>12}{'Yaris cizgisi':>15}")
    for key, (c, r) in rows.items():
        print(f"{key:26}{c:>12}{r:>15}")

    print("\nYaris cizgisi:", plot_racing_line(line, args.out / f"{track.name}_racing_line.png"))
    print("Hiz profili:  ", plot_speed(track, center_prof, race_prof,
                                       args.out / f"{track.name}_{args.vehicle}_speed.png"))


if __name__ == "__main__":
    main()
