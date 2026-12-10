"""Komut satiri: python -m racing_line --track Monza --vehicle f1"""

from __future__ import annotations

import argparse
from pathlib import Path

from .optimize import minimum_curvature_line
from .plot import plot_comparison, plot_racing_line, plot_speed, plot_track, summary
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
    p.add_argument("--line", choices=["curvature", "time"], default="curvature",
                   help="curvature: minimum egrilik (hizli); time: minimum tur suresi (~10-30 s)")
    p.add_argument("--starts", type=int, default=1,
                   help="Minimum-zaman icin baslangic sayisi (en iyisi secilir)")
    p.add_argument("--knot-spacing", type=float, default=10.0,
                   help="Minimum-zaman icin spline dugum araligi [m]")
    p.add_argument("--compare", action="store_true",
                   help="Gercek F1 siralama turuyla karsilastir ve araci kalibre et (OpenF1)")
    p.add_argument("--year", type=int, default=2025, help="Karsilastirma sezonu (--compare ile)")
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

    if args.line == "time":
        line = min_time(track, line, vehicle, args)

    if args.compare:
        compare_with_real(track, line, vehicle, args.year, args.out)


def min_time(track, mc_line, vehicle, args):
    from .min_time import minimum_time_line

    print("\nMinimum-zaman optimizasyonu (JAX gradyani, her 250 adimda ilerleme)...")
    res = minimum_time_line(
        track, vehicle, start=mc_line, vehicle_width=args.vehicle_width,
        safety_margin=args.safety_margin, knot_spacing=args.knot_spacing, n_starts=args.starts,
        callback=lambda i, t: print(f"  adim {i:4d}: en iyi {format_lap_time(t)}") if i % 250 == 0 else None)
    if len(res.start_times) > 1:
        print("Baslangiclarin sonuclari:", ", ".join(format_lap_time(t) for t in res.start_times))
    print(f"Min egrilik {format_lap_time(res.start_lap_time)} -> min zaman {format_lap_time(res.lap_time)} "
          f"(kazanc {res.start_lap_time - res.lap_time:.3f} s, {res.seconds:.0f} s)")
    out = args.out / f"{track.name}_{args.vehicle}_mintime.png"
    print("Min-zaman grafigi:", plot_speed(track, speed_profile(mc_line.points, vehicle),
                                            speed_profile(res.line.points, vehicle), out,
                                            labels=("Min egrilik", "Min zaman")))
    return res.line


def compare_with_real(track, line, vehicle, year: int, out: Path) -> None:
    from .compare import calibrate, map_real_lap
    from .telemetry import fetch_fastest_lap

    lap = fetch_fastest_lap(track.name, year)
    real = map_real_lap(lap, track)
    al = real.alignment
    print(f"\nGercek tur: {lap.year} {lap.driver} ({lap.team}) {format_lap_time(lap.lap_time)}")
    print(f"Hizalama: RMS {al.rms:.1f} m, kapsama %{al.coverage * 100:.0f}")
    if not al.ok:
        print("UYARI: Gercek tur pist verisine iyi oturmuyor. Pist duzeni TUMFTM verisinden "
              "(~2019) sonra degismis olabilir; karsilastirma guvenilir degil.")

    cal = calibrate(vehicle, [(line.points, track, real)])
    vc = cal.vehicle
    preset_prof = speed_profile(line.points, vehicle)
    cal_prof = speed_profile(line.points, vc)
    print(f"Kalibre parametreler: mu={vc.mu:.2f} ClA={vc.cl_a:.2f} CdA={vc.cd_a:.2f} P={vc.power / 1e3:.0f} kW")
    print(f"{'':16}{'tur suresi':>12}{'fark':>10}{'hiz RMSE':>12}")
    print(f"{'Gercek':16}{format_lap_time(lap.lap_time):>12}")
    for name, prof, err in [("Model (hazir)", preset_prof, cal.rmse_before),
                            ("Model (kalibre)", cal_prof, cal.rmse_after)]:
        print(f"{name:16}{format_lap_time(prof.lap_time):>12}{prof.lap_time - lap.lap_time:>+9.2f}s"
              f"{err * 3.6:>8.1f} km/h")
    path = plot_comparison(track, line, real, preset_prof, cal_prof,
                           {"preset": cal.rmse_before, "calibrated": cal.rmse_after},
                           out / f"{track.name}_{year}_compare.png")
    print("Karsilastirma:", path)


if __name__ == "__main__":
    main()
