"""Pist ve yaris cizgisi gorsellestirme."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.collections import LineCollection  # noqa: E402

from .geometry import cumulative_distance  # noqa: E402
from .optimize import RacingLine  # noqa: E402
from .speed import SpeedProfile, format_lap_time  # noqa: E402
from .track import Track  # noqa: E402


def _closed(a: np.ndarray) -> np.ndarray:
    return np.vstack([a, a[:1]])


def draw_track(ax: plt.Axes, track: Track) -> None:
    """Asfalti, sinirlari ve orta cizgiyi ciz."""
    left, right = _closed(track.left_boundary), _closed(track.right_boundary)
    asphalt = np.vstack([left, right[::-1]])
    ax.fill(asphalt[:, 0], asphalt[:, 1], color="0.85", zorder=0, linewidth=0)
    ax.plot(left[:, 0], left[:, 1], color="0.25", lw=0.8)
    ax.plot(right[:, 0], right[:, 1], color="0.25", lw=0.8)
    c = _closed(track.center)
    ax.plot(c[:, 0], c[:, 1], color="0.55", lw=0.6, ls="--", label="Orta cizgi")
    ax.plot(*track.center[0], marker="s", color="black", ms=5, label="Baslangic")
    ax.set_aspect("equal")
    ax.set_xlabel("x [m]")
    ax.set_ylabel("y [m]")


def plot_track(track: Track, out: Path) -> Path:
    fig, ax = plt.subplots(figsize=(10, 8))
    draw_track(ax, track)
    ax.set_title(f"{track.name} - uzunluk {track.length / 1000:.2f} km, {track.n_points} nokta")
    ax.legend(loc="best")
    return _save(fig, out)


def plot_racing_line(line: RacingLine, out: Path) -> Path:
    track = line.track
    s = cumulative_distance(track.center)
    kappa_c, kappa_r = track.curvature, line.curvature

    fig = plt.figure(figsize=(14, 10), constrained_layout=True)
    gs = fig.add_gridspec(3, 2, width_ratios=[1.6, 1])
    ax_map = fig.add_subplot(gs[:, 0])
    ax_k = fig.add_subplot(gs[0, 1])
    ax_a = fig.add_subplot(gs[1, 1], sharex=ax_k)
    ax_t = fig.add_subplot(gs[2, 1])
    ax_t.axis("off")

    # Harita: yaris cizgisi, egrilik buyuklugune gore renkli.
    draw_track(ax_map, track)
    pts = _closed(line.points)
    segs = np.stack([pts[:-1], pts[1:]], axis=1)
    lc = LineCollection(segs, cmap="plasma", linewidths=2.2, zorder=3)
    lc.set_array(np.abs(kappa_r))
    lc.set_clim(0, np.percentile(np.abs(kappa_r), 98))
    ax_map.add_collection(lc)
    fig.colorbar(lc, ax=ax_map, shrink=0.6, label="|egrilik| [1/m]")
    ax_map.set_title(f"{track.name} - minimum egrilik yaris cizgisi")
    ax_map.legend(loc="upper left")

    # En keskin viraja yakinlastirma: tam pist olceginde cizgi farki gorunmez.
    i = int(np.argmax(np.abs(kappa_c)))
    cx, cy = track.center[i]
    r = 120.0
    ins = ax_map.inset_axes([0.52, 0.03, 0.46, 0.38])
    draw_track(ins, track)
    ins.plot(pts[:, 0], pts[:, 1], color="C3", lw=2.0)
    ins.set_xlim(cx - r, cx + r)
    ins.set_ylim(cy - r, cy + r)
    ins.set_xticks([])
    ins.set_yticks([])
    ins.set_xlabel("")
    ins.set_ylabel("")
    ins.set_title(f"En keskin viraj (s = {s[i]:.0f} m)", fontsize=9)
    ax_map.indicate_inset_zoom(ins, edgecolor="0.3")

    ax_k.plot(s, kappa_c, color="0.6", lw=0.8, label="Orta cizgi")
    ax_k.plot(s, kappa_r, color="C3", lw=1.0, label="Yaris cizgisi")
    ax_k.set_ylabel("egrilik [1/m]")
    ax_k.legend(loc="upper right", fontsize=8)
    ax_k.grid(alpha=0.3)

    ax_a.fill_between(s, -track.width_left, track.width_right, color="0.85", label="Pist")
    ax_a.plot(s, line.alpha, color="C0", lw=1.0, label="Yaris cizgisi")
    ax_a.axhline(0, color="0.5", lw=0.6, ls="--")
    ax_a.set_ylabel("saga kayma [m]")
    ax_a.set_xlabel("orta cizgi boyunca mesafe [m]")
    ax_a.legend(loc="upper right", fontsize=8)
    ax_a.grid(alpha=0.3)

    stats = summary(line)
    rows = [[k, f"{v[0]}", f"{v[1]}"] for k, v in stats.items()]
    table = ax_t.table(cellText=rows, colLabels=["", "Orta cizgi", "Yaris cizgisi"],
                       loc="center", cellLoc="center")
    table.scale(1, 1.6)
    return _save(fig, out)


def summary(line: RacingLine) -> dict[str, tuple[str, str]]:
    """Orta cizgi ile yaris cizgisini karsilastiran ozet metrikler."""
    t = line.track
    kc, kr = t.curvature, line.curvature
    dc = np.linalg.norm(np.roll(t.center, -1, 0) - t.center, axis=1)
    dr = np.linalg.norm(np.roll(line.points, -1, 0) - line.points, axis=1)
    return {
        "Uzunluk [m]": (f"{t.length:.0f}", f"{line.length:.0f}"),
        "Toplam k^2 ds [1/m]": (f"{np.sum(kc**2 * dc):.4f}", f"{np.sum(kr**2 * dr):.4f}"),
        "Maks |k| [1/m]": (f"{np.abs(kc).max():.4f}", f"{np.abs(kr).max():.4f}"),
        "Min yaricap [m]": (f"{1 / np.abs(kc).max():.1f}", f"{1 / np.abs(kr).max():.1f}"),
    }


def _save(fig: plt.Figure, out: Path) -> Path:
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=130)
    plt.close(fig)
    return out


def _segment_times(p: SpeedProfile) -> np.ndarray:
    ds = np.linalg.norm(np.roll(p.points, -1, 0) - p.points, axis=1)
    return 2.0 * ds / (p.v + np.roll(p.v, -1))


def plot_speed(track: Track, center: SpeedProfile, race: SpeedProfile, out: Path,
               labels: tuple[str, str] = ("Orta cizgi", "Yaris cizgisi")) -> Path:
    """Faz 3: hiz haritasi, hiz profili, zaman farki ve g-g diyagrami.

    Orta cizgi ve yaris cizgisi noktalari birebir eslestigi icin (ayni normal
    uzerindeler) iki profil, orta cizgi boyunca mesafeye gore cizilir.
    """
    s = cumulative_distance(track.center)
    vh = race.vehicle

    fig = plt.figure(figsize=(15, 10), constrained_layout=True)
    gs = fig.add_gridspec(3, 2, width_ratios=[1.3, 1])
    ax_map = fig.add_subplot(gs[:, 0])
    ax_v = fig.add_subplot(gs[0, 1])
    ax_dt = fig.add_subplot(gs[1, 1], sharex=ax_v)
    ax_gg = fig.add_subplot(gs[2, 1])

    # Harita: yaris cizgisi, hiza gore renkli.
    draw_track(ax_map, track)
    pts = _closed(race.points)
    lc = LineCollection(np.stack([pts[:-1], pts[1:]], axis=1), cmap="turbo",
                        linewidths=2.6, zorder=3)
    lc.set_array(race.v * 3.6)
    ax_map.add_collection(lc)
    fig.colorbar(lc, ax=ax_map, shrink=0.6, label="hiz [km/h]")
    gain = center.lap_time - race.lap_time
    ax_map.set_title(
        f"{track.name} - {vh.name}\n"
        f"{labels[1]} {format_lap_time(race.lap_time)}   |   "
        f"{labels[0]} {format_lap_time(center.lap_time)}   (kazanc {gain:.2f} s)"
    )
    ax_map.legend(loc="upper left")

    ax_v.plot(s, center.v * 3.6, color="0.6", lw=0.9, label=labels[0])
    ax_v.plot(s, race.v * 3.6, color="C3", lw=1.1, label=labels[1])
    ax_v.set_ylabel("hiz [km/h]")
    ax_v.legend(loc="lower right", fontsize=8)
    ax_v.grid(alpha=0.3)

    # Birikimli zaman farki: egri yukseldikce yaris cizgisi zaman kazaniyor.
    delta = np.cumsum(_segment_times(center) - _segment_times(race))
    ax_dt.fill_between(s, 0, delta, color="C2", alpha=0.3)
    ax_dt.plot(s, delta, color="C2", lw=1.1)
    ax_dt.set_ylabel(f"birikimli kazanc [s]\n{labels[1]} vs {labels[0]}")
    ax_dt.set_xlabel("orta cizgi boyunca mesafe [m]")
    ax_dt.grid(alpha=0.3)

    # g-g diyagrami ve tutus siniri (en dusuk / en yuksek hizda).
    ax_gg.scatter(race.ay / 9.81, race.ax / 9.81, s=3, c=race.v * 3.6, cmap="turbo")
    th = np.linspace(0, 2 * np.pi, 200)
    for v_ref, ls in [(race.v.min(), ":"), (race.v.max(), "--")]:
        r = vh.grip(v_ref) / 9.81
        ax_gg.plot(r * np.cos(th), r * np.sin(th), color="0.4", ls=ls, lw=0.8,
                   label=f"tutus siniri @ {v_ref * 3.6:.0f} km/h")
    ax_gg.set_aspect("equal")
    ax_gg.set_xlabel("yanal ivme [g]")
    ax_gg.set_ylabel("boylamsal ivme [g]")
    ax_gg.legend(loc="upper right", fontsize=7)
    ax_gg.grid(alpha=0.3)
    return _save(fig, out)


def plot_comparison(track: Track, line: RacingLine, real, preset: SpeedProfile,
                    calibrated: SpeedProfile, rmse: dict[str, float], out: Path) -> Path:
    """Faz 4: gercek tur ile modelin karsilastirmasi.

    real: compare.RealOnTrack (dongusel import olmasin diye tip verilmedi).
    rmse: {"preset": m/s, "calibrated": m/s}
    """
    lap = real.lap
    s_c = cumulative_distance(track.center)
    L = track.length
    fig = plt.figure(figsize=(16, 11), constrained_layout=True)
    gs = fig.add_gridspec(3, 2, width_ratios=[1.1, 1.4])
    ax_map = fig.add_subplot(gs[:2, 0])
    ax_tab = fig.add_subplot(gs[2, 0])
    ax_v = fig.add_subplot(gs[0, 1])
    ax_dv = fig.add_subplot(gs[1, 1], sharex=ax_v)
    ax_a = fig.add_subplot(gs[2, 1], sharex=ax_v)

    # Harita: bizim cizgi + gercek konumlar; en keskin viraja yakinlastirma.
    draw_track(ax_map, track)
    pts = _closed(line.points)
    ax_map.plot(pts[:, 0], pts[:, 1], color="C3", lw=1.4, label="Model yaris cizgisi")
    ax_map.scatter(real.xy[:, 0], real.xy[:, 1], s=6, color="C0", zorder=4,
                   label=f"Gercek ({lap.driver.split()[-1].title()})")
    ax_map.legend(loc="upper left", fontsize=8)
    ax_map.set_title(f"{track.name} {lap.year} siralama - {lap.driver}, {lap.team}")
    i = int(np.argmax(np.abs(track.curvature)))
    cx, cy = track.center[i]
    ins = ax_map.inset_axes([0.52, 0.03, 0.46, 0.38])
    draw_track(ins, track)
    ins.plot(pts[:, 0], pts[:, 1], color="C3", lw=1.6)
    ins.scatter(real.xy[:, 0], real.xy[:, 1], s=14, color="C0", zorder=4)
    ins.set_xlim(cx - 120, cx + 120)
    ins.set_ylim(cy - 120, cy + 120)
    for a in (ins,):
        a.set_xticks([]); a.set_yticks([]); a.set_xlabel(""); a.set_ylabel("")
    ax_map.indicate_inset_zoom(ins, edgecolor="0.3")

    # Hiz karsilastirmasi.
    o = np.argsort(real.s_car)
    ax_v.plot(real.s_car[o], real.v_car[o] * 3.6, ".", ms=3, color="C0", label="Gercek")
    ax_v.plot(s_c, preset.v * 3.6, color="0.6", lw=1.0, label=f"Model: {preset.vehicle.name}")
    ax_v.plot(s_c, calibrated.v * 3.6, color="C3", lw=1.1, label=f"Model: {calibrated.vehicle.name}")
    ax_v.set_ylabel("hiz [km/h]")
    ax_v.legend(loc="lower right", fontsize=8)
    ax_v.grid(alpha=0.3)

    # Hiz farki (model - gercek), gercek orneklerde.
    for prof, color, lbl in [(preset, "0.6", "hazir"), (calibrated, "C3", "kalibre")]:
        v_model = np.interp(real.s_car, np.append(s_c, L), np.append(prof.v, prof.v[0]))
        ax_dv.plot(real.s_car[o], (v_model - real.v_car)[o] * 3.6, color=color, lw=0.9, label=lbl)
    ax_dv.axhline(0, color="0.3", lw=0.6)
    ax_dv.set_ylabel("model - gercek [km/h]")
    ax_dv.legend(loc="lower right", fontsize=8)
    ax_dv.grid(alpha=0.3)

    # Yanal konum: pist icinde nerede?
    ax_a.fill_between(s_c, -track.width_left, track.width_right, color="0.85", label="Pist")
    ax_a.plot(s_c, line.alpha, color="C3", lw=1.0, label="Model yaris cizgisi")
    ax_a.plot(real.s_pos, real.alpha_pos, ".", ms=4, color="C0", label="Gercek")
    ax_a.set_ylabel("saga kayma [m]")
    ax_a.set_xlabel("orta cizgi boyunca mesafe [m]")
    ax_a.legend(loc="upper right", fontsize=8)
    ax_a.grid(alpha=0.3)
    ax_v.set_xlim(0, L)

    # Ozet tablo.
    ax_tab.axis("off")
    vc = calibrated.vehicle
    rows = [
        ["Tur suresi", format_lap_time(lap.lap_time), format_lap_time(preset.lap_time),
         format_lap_time(calibrated.lap_time)],
        ["Fark", "-", f"{preset.lap_time - lap.lap_time:+.2f} s", f"{calibrated.lap_time - lap.lap_time:+.2f} s"],
        ["Hiz RMSE", "-", f"{rmse['preset'] * 3.6:.1f} km/h", f"{rmse['calibrated'] * 3.6:.1f} km/h"],
        ["Maks hiz", f"{real.v_car.max() * 3.6:.0f} km/h", f"{preset.v.max() * 3.6:.0f} km/h",
         f"{calibrated.v.max() * 3.6:.0f} km/h"],
        ["Kalibre parametreler", "", "",
         f"mu={vc.mu:.2f} ClA={vc.cl_a:.2f}\nCdA={vc.cd_a:.2f} P={vc.power / 1e3:.0f} kW"],
        ["Hizalama hatasi", f"{real.alignment.rms:.1f} m", "", ""],
    ]
    table = ax_tab.table(cellText=rows, colLabels=["", "Gercek", "Model (hazir)", "Model (kalibre)"],
                         loc="center", cellLoc="center")
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    table.scale(1, 1.9)
    return _save(fig, out)


def plot_delta(analysis, real_label: str, model_label: str, title: str, out: Path) -> Path:
    """Hiz (model vs gercek) ve birikimli zaman farki; viraj bolumleri kazancla etiketli."""
    a = analysis
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 7.5), sharex=True,
                                   gridspec_kw={"height_ratios": [1.3, 1]})
    ax1.plot(a.u, a.v_real * 3.6, color="tab:blue", lw=1.3, label=real_label)
    ax1.plot(a.u, a.v_model * 3.6, color="tab:red", lw=1.3, label=model_label)
    ax1.set_ylabel("hiz [km/h]")
    ax1.legend(loc="lower right")
    ax1.set_title(title)
    ax1.grid(alpha=0.3)

    d = a.delta
    ax2.plot(a.u, d, color="black", lw=1.4)
    ax2.fill_between(a.u, 0, d, where=d < 0, color="tab:red", alpha=0.25, label="model onde")
    ax2.fill_between(a.u, 0, d, where=d > 0, color="tab:blue", alpha=0.25, label="gercek onde")
    ax2.axhline(0, color="0.3", lw=0.8)
    ax2.set_ylabel("model - gercek [s]")
    ax2.set_xlabel("bitis cizgisinden mesafe [m]")
    ax2.grid(alpha=0.3)
    ax2.legend(loc="lower left")

    top = ax1.get_ylim()[1]
    for i, c in enumerate(a.corners):
        if i % 2 == 0:
            for ax in (ax1, ax2):
                ax.axvspan(c.start, c.end, color="0.92", zorder=0)
        ax1.text(c.apex, top * 0.97, f"V{c.number}", ha="center", va="top", fontsize=8)
        color = "tab:red" if c.gain > 0 else "tab:blue"
        ax2.text((c.start + c.end) / 2, ax2.get_ylim()[1] * 0.92, f"{c.gain:+.2f}",
                 ha="center", va="top", fontsize=8, color=color)
    ax1.set_xlim(a.u[0], a.u[-1])
    fig.tight_layout()
    return _save(fig, out)
