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


def plot_speed(track: Track, center: SpeedProfile, race: SpeedProfile, out: Path) -> Path:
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
        f"Yaris cizgisi {format_lap_time(race.lap_time)}   |   "
        f"Orta cizgi {format_lap_time(center.lap_time)}   (kazanc {gain:.2f} s)"
    )
    ax_map.legend(loc="upper left")

    ax_v.plot(s, center.v * 3.6, color="0.6", lw=0.9, label="Orta cizgi")
    ax_v.plot(s, race.v * 3.6, color="C3", lw=1.1, label="Yaris cizgisi")
    ax_v.set_ylabel("hiz [km/h]")
    ax_v.legend(loc="lower right", fontsize=8)
    ax_v.grid(alpha=0.3)

    # Birikimli zaman farki: egri yukseldikce yaris cizgisi zaman kazaniyor.
    delta = np.cumsum(_segment_times(center) - _segment_times(race))
    ax_dt.fill_between(s, 0, delta, color="C2", alpha=0.3)
    ax_dt.plot(s, delta, color="C2", lw=1.1)
    ax_dt.set_ylabel("birikimli kazanc [s]")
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
