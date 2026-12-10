"""Zaman farki analizi: model turu gercek turdan NEREDE kazaniyor ya da kaybediyor?

Iki tur, gercek turun baslangic noktasindan (bitis cizgisi) itibaren pist
boyunca ayni mesafelerde karsilastirilir. Gercek turun zamani, hiz verisinin
mesafeye gore integraliyle bulunur ve resmi tur suresine olceklenir (konum
ornekleri ~3.7 Hz ve metrelerce gurultulu oldugu icin dogrudan t(s) okumak
testere disi gibi bir egri veriyordu):

    delta(u) = t_model(u) - t_gercek(u)      (negatif: model onde)

u, orta cizgi boyunca bitis cizgisinden mesafedir. Modelin hiz profili yaris
cizgisi noktalarinda hesaplanir; nokta i, orta cizgi noktasi i ile eslesir.

Pist, modelin hiz profilindeki yerel minimumlardan (virajin en yavas noktasi)
"viraj bolumlerine" ayrilir; bolum sinirlari iki viraj arasindaki en hizli
noktalardir. Her bolum bir frenleme + viraj + cikis icerir ve delta'nin bolum
icindeki degisimi o virajda kazanilan/kaybedilen sureyi verir.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.signal import find_peaks

from .compare import RealOnTrack, speed_at
from .geometry import cumulative_distance
from .speed import SpeedProfile
from .track import Track


@dataclass
class Corner:
    number: int
    apex: float        # [m] bitis cizgisinden mesafe (u)
    start: float       # [m] bolum baslangici (u)
    end: float         # [m] bolum sonu (u)
    v_min_model: float  # [m/s]
    v_min_real: float   # [m/s]
    gain: float        # [s] bolumde modelin kazanci (pozitif = model hizli)


@dataclass
class DeltaAnalysis:
    u: np.ndarray          # (G,) bitis cizgisinden mesafe [m]
    t_model: np.ndarray    # (G,) [s]
    t_real: np.ndarray     # (G,) [s]
    v_model: np.ndarray    # (G,) [m/s]
    v_real: np.ndarray     # (G,) [m/s]
    s0: float              # bitis cizgisinin orta cizgi s'si [m]
    corners: list[Corner]

    @property
    def delta(self) -> np.ndarray:
        return self.t_model - self.t_real


def _model_time(track: Track, profile: SpeedProfile) -> np.ndarray:
    """(N+1,) her orta cizgi indeksine varis zamani; son eleman tur suresi."""
    v = profile.v
    ds = np.linalg.norm(np.roll(profile.points, -1, axis=0) - profile.points, axis=1)
    dt = 2.0 * ds / (v + np.roll(v, -1))
    return np.concatenate([[0.0], np.cumsum(dt)])


def time_delta(track: Track, profile: SpeedProfile, real: RealOnTrack, step: float = 2.0,
               prominence: float = 15.0 / 3.6, merge: float = 150.0) -> DeltaAnalysis:
    """Model hiz profili ile gercek tur arasinda zaman farki ve viraj bolumleri.

    prominence: viraj sayilmasi icin hiz minimumunun cevresine gore derinligi [m/s].
    merge:      bu kadar metreden yakin minimumlar tek viraj sayilir (sikanlar).
    """
    if real.t_win is None or real.s_win is None:
        raise ValueError("Gercek turun zaman-konum penceresi yok (map_real_lap ile uretin).")
    L = track.length
    s_c = cumulative_distance(track.center)
    s_grid = np.append(s_c, L)

    # Bitis cizgisinin konumu: t = 0 anindaki s.
    t_w, s_w = real.t_win, np.maximum.accumulate(real.s_win)
    s0 = float(np.interp(0.0, t_w, s_w))
    u = np.linspace(0.0, L, int(round(L / step)) + 1)
    order = np.argsort(real.s_car)
    v_real = np.interp((s0 + u) % L, real.s_car[order], real.v_car[order], period=L)
    # Gercek zaman: dt = du / v, resmi tur suresine olceklenir.
    dt = np.diff(u) * 2.0 / (v_real[:-1] + v_real[1:])
    t_real = np.concatenate([[0.0], np.cumsum(dt)])
    t_real *= real.lap.lap_time / t_real[-1]

    # Model: orta cizgi s'sine gore varis zamani, bitis cizgisinden itibaren.
    T = _model_time(track, profile)
    lap = T[-1]

    def t_at(s):  # periyodik, s icin surekli zaman
        k, r = np.divmod(s, L)
        return k * lap + np.interp(r, s_grid, T)

    t_model = t_at(s0 + u) - t_at(s0)
    v_model = speed_at(track, profile.v, s0 + u)

    corners = _corners(u, t_model - t_real, v_model, v_real, prominence, merge)
    return DeltaAnalysis(u=u, t_model=t_model, t_real=t_real, v_model=v_model, v_real=v_real,
                         s0=s0, corners=corners)


def _corners(u, delta, v_model, v_real, prominence, merge) -> list[Corner]:
    apex, _ = find_peaks(-v_model, prominence=prominence)
    if len(apex) == 0:
        return []
    # Yakin minimumlari (sikan) birlestir: gruptaki en yavas nokta apeks olur.
    groups = [[apex[0]]]
    for a in apex[1:]:
        if u[a] - u[groups[-1][-1]] < merge:
            groups[-1].append(a)
        else:
            groups.append([a])
    apex = np.array([g[int(np.argmin(v_model[g]))] for g in groups])
    # Bolum sinirlari: ardisik iki viraj arasindaki en hizli nokta. Ilk bolum
    # turun basindan, son bolum turun sonuna kadar uzanir.
    bounds = [0]
    for a, b in zip(apex[:-1], apex[1:]):
        bounds.append(a + int(np.argmax(v_model[a:b + 1])))
    bounds.append(len(u) - 1)
    out = []
    for i, a in enumerate(apex):
        lo, hi = bounds[i], bounds[i + 1]
        out.append(Corner(
            number=i + 1, apex=float(u[a]), start=float(u[lo]), end=float(u[hi]),
            v_min_model=float(v_model[a]),
            v_min_real=float(v_real[max(lo, a - 15):min(hi, a + 15) + 1].min()),
            gain=float(delta[lo] - delta[hi]),
        ))
    return out


def corner_table(analysis: DeltaAnalysis) -> list[dict]:
    """Her viraj bolumu icin okunur satirlar (km/h, s)."""
    return [{"viraj": c.number, "apeks [m]": round(c.apex), "bolum [m]": f"{c.start:.0f}-{c.end:.0f}",
             "min hiz model [km/h]": round(c.v_min_model * 3.6), "min hiz gercek [km/h]": round(c.v_min_real * 3.6),
             "model kazanci [s]": round(c.gain, 3)} for c in analysis.corners]
