"""2025 F1 takvimindeki pistler, gercek sutuculerin konum verisinden (OpenF1).

TUMFTM veritabani ~2019 tarihlidir: bircok guncel pist (Jeddah, Miami, Las Vegas,
Baku, Singapur, Imola, Katar, ...) yoktur ve bazilarinin duzeni degismistir.
Burada pist geometrisi, bir siralama seansindaki BUTUN pilotlarin hizli
turlarinin konumlarindan cikarilir:

1) Konumlar temizlenir (tekrarlar, tekil sicramalar, veri bosluklari).
2) Butun hizli turlarin (en iyi turun %107'si icindekiler) noktalari bir
   referans tura izdusurulur; pencerelerde yanal kaymanin medyani, pilotlarin
   ortalama yaris cizgisini verir. Cizgi hiza bagli genislikte yumusatilir.
3) Pilotlar neredeyse ayni cizgiyi izledigi icin konumlar pistin KENARLARINI
   vermez. Genislik disaridan alinir (TUMFTM medyani ya da nominal, TRACK_WIDTH).
4) Orta cizgi ters minimum-egrilikle bulunur: minimum-egrilik cizgisi, pilotlarin
   ortalama cizgisine oturan pist (inverse_center).
5) DRS bolgeleri, en hizli turlarin arac verisinden (drs >= 10) cikarilir.

Sonuc, racing_line/f1_track_data/<pist>.csv dosyalarina yazilir (x, y, sag ve sol
genislik, DRS) ve uygulama internet olmadan kullanir. Koordinatlar OpenF1 ile
ayni eksen takimindadir (metre), bu yuzden gercek turlar dogrudan ustune oturur.

Sinirlama: genislik pist boyunca sabit ve kismen nominaldir; kerbler ve kacis
alanlari yoktur.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
from scipy.interpolate import splev, splprep
from scipy.ndimage import gaussian_filter1d, median_filter, minimum_filter1d

from .geometry import cumulative_distance
from .track import Track, resample

DATA_DIR = Path(__file__).parent / "f1_track_data"
SUFFIX = " 2025"

# Pist anahtari (SUFFIX olmadan) -> OpenF1 circuit_short_name
F1_CIRCUITS_2025 = {
    "Melbourne": "Melbourne", "Shanghai": "Shanghai", "Suzuka": "Suzuka", "Sakhir": "Sakhir",
    "Jeddah": "Jeddah", "Miami": "Miami", "Imola": "Imola", "Monaco": "Monte Carlo",
    "Catalunya": "Catalunya", "Montreal": "Montreal", "Spielberg": "Spielberg",
    "Silverstone": "Silverstone", "Spa": "Spa-Francorchamps", "Budapest": "Hungaroring",
    "Zandvoort": "Zandvoort", "Monza": "Monza", "Baku": "Baku", "Singapore": "Singapore",
    "Austin": "Austin", "MexicoCity": "Mexico City", "SaoPaulo": "Interlagos",
    "LasVegas": "Las Vegas", "Lusail": "Lusail", "YasMarina": "Yas Marina Circuit",
}
F1_TRACKS = [k + SUFFIX for k in F1_CIRCUITS_2025]

OPENF1_UNIT = 0.1   # OpenF1 konumlari desimetre
CAR_HALF = 1.0      # arac yari genisligi [m]: arac merkezinin zarfina eklenir
PCT = (2.0, 98.0)   # kullanilan genislik icin alt/ust yuzdelik

# Toplam pist genisligi [m]. Konum verisi pistin kenarlarini vermez (pilotlar
# ayni cizgiyi izler), bu yuzden genislik disaridan alinir: TUMFTM'de bulunan
# pistlerde TUMFTM medyani, digerlerinde yaklasik nominal deger.
TRACK_WIDTH = {
    "Austin": 13.0, "Budapest": 10.0, "Catalunya": 10.9, "Melbourne": 12.2, "MexicoCity": 11.6,
    "Montreal": 9.0, "Monza": 9.0, "Sakhir": 12.9, "SaoPaulo": 11.7, "Shanghai": 12.7,
    "Silverstone": 13.8, "Spa": 9.2, "Spielberg": 10.8, "Suzuka": 9.2, "YasMarina": 12.8,
    "Zandvoort": 9.5,
    # Nominal (TUMFTM'de yok): sokak pistleri daha dar.
    "Monaco": 8.5, "Singapore": 10.0, "Baku": 10.0, "Jeddah": 11.0, "LasVegas": 12.0,
    "Miami": 12.0, "Imola": 10.0, "Lusail": 12.0,
}
DEFAULT_WIDTH = 11.0
SPLINE_S = 0.05   # orta cizgi spline yumusatmasi (kucuk: sikaneler korunur)
REF_S = 4.0       # referans tur spline yumusatmasi
MID_SIGMA = 5.0   # ortalama cizgi yumusatmasi [m]
SPIKE = 4.0       # tekil konum sicramasi esigi [m]
MAX_REF_GAP = 40.0  # referans turda izin verilen en buyuk nokta araligi [m]
JUMP = 2.5        # ardisik nokta araligi cevresinin bu katindan fazla: veri hatasi
GAP_DT = 0.8      # bu kadar saniyeden uzun konum boslugu veri kaybidir
MIN_SHARE = 0.25  # pencerede cevredeki tipik nokta sayisinin bu katindan az nokta: verisiz
PASSES = 2        # ortalama cizgi gecis sayisi
SMOOTH_TIME = 0.4   # hiza bagli yumusatma: sigma = max(MID_SIGMA, SMOOTH_TIME * v) [s]
SMOOTH_SPAN = 50.0  # v: +-bu kadar metredeki en dusuk hiz (fren noktasi viraji bozmasin)
SESSIONS = ("Qualifying", "Practice 3", "Practice 2", "Practice 1")  # ilk KURU seans kullanilir


def is_f1_track(name: str) -> bool:
    return name.endswith(SUFFIX) and name[: -len(SUFFIX)] in F1_CIRCUITS_2025


# --------------------------------------------------------------------------- #
# Yukleme
# --------------------------------------------------------------------------- #

def load_f1_track(name: str, step: float | None = 3.0, smoothing: float = 1.0) -> Track:
    """Uretilmis pisti yukler. Orta cizgi zaten duzgun oldugundan yumusatma
    TUMFTM'e gore SPLINE_S kati kadardir (sikaneler bozulmasin)."""
    data = np.loadtxt(DATA_DIR / f"{name[: -len(SUFFIX)]}.csv", delimiter=",", skiprows=1)
    track = Track(name=name, center=data[:, :2], width_right=data[:, 2], width_left=data[:, 3])
    if step is not None:
        track = resample(track, step=step, smoothing=smoothing * SPLINE_S)
        track.name = name
    return track


def f1_drs_mask(track: Track) -> np.ndarray | None:
    """Kayitli DRS bolgelerini (ham noktalar) pistin noktalarina tasir."""
    data = np.loadtxt(DATA_DIR / f"{track.name[: -len(SUFFIX)]}.csv", delimiter=",", skiprows=1)
    drs = data[:, 4] > 0.5
    if not drs.any():
        return None
    raw = data[:, :2]
    s_raw = cumulative_distance(raw)
    L_raw = s_raw[-1] + np.linalg.norm(raw[0] - raw[-1])
    f = cumulative_distance(track.center) / track.length
    return np.interp(f, np.append(s_raw / L_raw, 1.0), np.append(drs, drs[0]).astype(float)) > 0.5


# --------------------------------------------------------------------------- #
# Uretim
# --------------------------------------------------------------------------- #

@dataclass
class BuildStats:
    session: str
    laps: int
    drivers: int
    points: int
    length: float
    width: float         # kullanilan pist genisligi [m]
    used_median: float   # pilotlarin kullandigi genislik medyani [m]
    fit_rms: float       # ters cizgi: model cizgisi - gercek cizgi RMS [m]
    drs_share: float


def _periodic_line(points: np.ndarray, step: float, smoothing: float) -> np.ndarray:
    closed = np.vstack([points, points[:1]])
    u = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(closed, axis=0), axis=1))])
    keep = np.concatenate([[True], np.diff(u) > 1e-6])
    closed, u = closed[keep], u[keep]
    tck, _ = splprep([closed[:, 0], closed[:, 1]], u=u, s=smoothing * len(closed), per=1)
    n = max(int(round(u[-1] / step)), 50)
    x, y = splev(np.linspace(0.0, u[-1], n, endpoint=False), tck)
    return np.column_stack([x, y])


def _lap_points(loc: list[dict], t0: datetime, dur: float) -> np.ndarray:
    """(K, 3): x [m], y [m], hiz [m/s] (ardisik konumlardan)."""
    t1 = t0 + timedelta(seconds=dur)
    rows = [(p["x"] * OPENF1_UNIT, p["y"] * OPENF1_UNIT, (datetime.fromisoformat(p["date"]) - t0).total_seconds())
            for p in loc if t0 <= datetime.fromisoformat(p["date"]) <= t1]
    a = np.asarray(rows, dtype=float).reshape(-1, 3)
    # Ardisik tekrarlar: konum guncellenmeden ayni deger yeniden yayinlanir.
    if len(a):
        a = a[np.concatenate([[True], np.any(np.diff(a[:, :2], axis=0) != 0, axis=1)])]
    if len(a) < 50:  # (tamamen donmus turlar da burada elenir)
        return a[:0]
    # Tekil sicramalari at: komsularinin ortasindan SPIKE metreden fazla sapan
    # nokta (gercek cizgi ~20 m'lik ornek araliginda bu kadar sapamaz).
    # Olcut: noktanin, iki komsusunu birlestiren dogruya DIK uzakligi (ornek
    # araliklari duzensiz oldugundan boyuna fark sayilmaz).
    prv, nxt = np.roll(a[:, :2], 1, 0), np.roll(a[:, :2], -1, 0)
    chord = nxt - prv
    cross = chord[:, 0] * (a[:, 1] - prv[:, 1]) - chord[:, 1] * (a[:, 0] - prv[:, 0])
    keep = np.abs(cross) / np.maximum(np.linalg.norm(chord, axis=1), 1e-6) <= SPIKE
    keep[[0, -1]] = True
    # Veri boslugu (orn. Miami'de kopru alti): konum donar ya da hic gelmez,
    # sonra "ziplar". Boslugun iki ucundaki noktalar da hatalidir, atilir.
    dt = np.diff(a[:, 2])
    # Zaman damgalari titrek oldugundan sicrama, hizla degil ardisik noktalar
    # arasi MESAFEyle (cevresindeki tipik araligin JUMP kati) olculur.
    seg = np.linalg.norm(np.diff(a[:, :2], axis=0), axis=1)
    gap = np.flatnonzero((dt > GAP_DT) | (seg > JUMP * median_filter(seg, 9, mode="nearest")))
    keep[gap] = keep[gap + 1] = False
    a = a[keep]
    if len(a) < 50:
        return a[:0]
    xy, t = a[:, :2], a[:, 2]
    d = np.linalg.norm(xy[2:] - xy[:-2], axis=1) / np.maximum(t[2:] - t[:-2], 1e-3)
    v = np.concatenate([d[:1], d, d[-1:]])
    return np.column_stack([xy, v])


def _close_lap(p: np.ndarray) -> np.ndarray:
    """Turun basa donmeden onceki fazla kismini keser.

    Konum zaman damgalari tur baslangiciyla tam ortusmedigi icin tur, cizgiyi
    biraz gecebilir; periyodik spline o zaman bitiste ilmek yapar. Son %25'te
    baslangica en yakin nokta bulunur ve tur orada kapatilir.
    """
    k = int(0.75 * len(p))
    end = k + int(np.argmin(np.linalg.norm(p[k:, :2] - p[0, :2], axis=1)))
    return p[:end] if end > k else p


def _adaptive_smooth(y: np.ndarray, sigma: np.ndarray) -> np.ndarray:
    """Periyodik, nokta basina farkli genislikli (sigma, nokta biriminde) gauss yumusatmasi."""
    n = len(y)
    out = np.empty(n)
    for i in range(n):
        r = int(np.ceil(3 * sigma[i]))
        k = np.arange(-r, r + 1)
        w = np.exp(-0.5 * (k / sigma[i]) ** 2)
        out[i] = np.dot(w, y[(i + k) % n]) / w.sum()
    return out


def _smooth_keep_shape(y: np.ndarray, sigma: np.ndarray) -> np.ndarray:
    """Virajlari icine cekmeyen yumusatma ("twicing"): S(y) + S(y - S(y)).

    Tek gauss gecisi R yaricapli viraji ~sigma^2 / 2R kadar icine ceker (R = 20 m,
    sigma = 10 m'de ~2.4 m) ve pisti %0.5-2.5 kisaltir. Suzgecin aldigi kisim
    yeniden suzulup geri eklenince bu sapma ikinci mertebeye iner.
    """
    first = _adaptive_smooth(y, sigma)
    return first + _adaptive_smooth(y - first, sigma)


def _max_gap(lap: np.ndarray) -> float:
    """Kapatilmis turdaki en buyuk nokta araligi [m]; son -> ilk nokta (kapanis) dahil."""
    p = _close_lap(lap)[:, :2]
    return float(np.max(np.linalg.norm(np.roll(p, -1, axis=0) - p, axis=1)))


def _session(year: int, circuit: str, name: str) -> int | None:
    from .telemetry import _get
    ss = [x for x in _get("sessions", {"year": year, "session_name": name}) if x["circuit_short_name"] == circuit]
    return ss[0]["session_key"] if ss else None


def _offset_track(center: np.ndarray, half: float | np.ndarray) -> Track:
    half = np.broadcast_to(np.asarray(half, dtype=float), (len(center),)).copy()
    return Track(name="_", center=center, width_right=half, width_left=half.copy())


def _offsets_on(track: Track, xy: np.ndarray) -> np.ndarray:
    """xy cizgisinin track orta cizgisine gore (index-hizali) yanal kaymasi."""
    from .telemetry import project_to_track
    s, a = project_to_track(xy, track)
    L = track.length
    o = np.argsort(s)
    return np.interp(cumulative_distance(track.center), s[o], a[o], period=L)


def inverse_center(observed: np.ndarray, width: float, iterations: int = 15, relax: float = 0.8,
                   step: float = 5.0, sigma: np.ndarray | None = None) -> tuple[np.ndarray, float]:
    """Gozlenen yaris cizgisini ureten orta cizgiyi bulur (ters minimum-egrilik).

    Orta cizgi = gozlenen + d(s) * normal. d, bu pistin minimum-egrilik cizgisi
    gozlenen cizgiye oturana kadar guncellenir:
        d <- S(d + relax * (gozlenen - mincurv(gozlenen + d, W)))
    Donus: (orta cizgi, son RMS fark [m]).

    sigma: gozlenen cizginin noktalarinda yumusatma genisligi [nokta]. Cizginin
    kenara degmedigi serbest bolgelerde orta cizgiyi geri ceken bir kuvvet
    yoktur; orada salinmasin diye d her adimda bununla yumusatilir.
    """
    from .optimize import minimum_curvature_line
    # Orta cizgi = gozlenen cizgi + yanal kayma d(s). Yalnizca d guncellenir ve
    # yumusatilir; koordinatlari tekrar tekrar yumusatmak pisti buzustururdu.
    obs_tr = _offset_track(observed, width / 2)
    nrm = obs_tr.normals
    d = np.zeros(len(observed))
    sig = np.full(len(observed), 10.0 / step) if sigma is None else np.maximum(sigma, 10.0 / step)
    rms = np.inf
    for _ in range(iterations):
        c = observed + d[:, None] * nrm
        tr = _offset_track(c, width / 2)
        line = minimum_curvature_line(tr, max_iterations=10).points
        # Gozlenen ve model cizgisinin, gozlenen cizginin normalleri boyunca farki.
        e = -_offsets_on(obs_tr, line)
        rms = float(np.sqrt(np.mean(e ** 2)))
        d = _adaptive_smooth(d + relax * e, sig)
    return _periodic_line(observed + d[:, None] * nrm, step, smoothing=SPLINE_S), rms


def build_f1_track(key: str, year: int = 2025, sessions: tuple[str, ...] = SESSIONS,
                   step: float = 5.0, window: float = 8.0, width: float | None = None,
                   log=print) -> tuple[np.ndarray, BuildStats]:
    """Pisti olusturur; (M, 5) dizi [x, y, sag genislik, sol genislik, drs] dondurur."""
    from .telemetry import _get, project_to_track, session_best_laps, session_was_wet

    circuit = F1_CIRCUITS_2025[key]
    sk = session_name = None
    for name in sessions:
        k = _session(year, circuit, name)
        if k is not None and not session_was_wet(k):
            sk, session_name = k, name
            break
    if sk is None:  # hepsi islak: geometri icin yine de ilk seans kullanilir
        for name in sessions:
            k = _session(year, circuit, name)
            if k is not None:
                sk, session_name = k, f"{name} (islak)"
                break
    if sk is None:
        raise LookupError(f"{year} {circuit}: seans bulunamadi.")
    laps = session_best_laps(sk)
    best = min(l["lap_duration"] for l in laps)
    fast = sorted((l for l in laps if l["lap_duration"] <= 1.07 * best), key=lambda l: l["lap_duration"])

    by_driver: dict[int, list[dict]] = {}
    for lap in fast:
        by_driver.setdefault(lap["driver_number"], []).append(lap)
    lap_pts = []
    for dn, dlaps in by_driver.items():
        loc = _get("location", {"session_key": sk, "driver_number": dn})
        for lap in dlaps:
            p = _lap_points(loc, datetime.fromisoformat(lap["date_start"]), lap["lap_duration"])
            if len(p) > 50:
                lap_pts.append((lap["lap_duration"], p))
    lap_pts.sort(key=lambda x: x[0])

    # 1) Referans: en hizli tur. 2) Butun noktalar referansa izdusurulur.
    # Iki gecis: referans once en hizli tur, sonra ilk gecisin ortalama cizgisi
    # (seyrek ornekli tek turun spline'i hizli viraj gecislerinde sapabiliyor).
    # Referans: verisinde buyuk bosluk olmayan en hizli tur (bosluklu turun
    # spline'i orada kose keser ve diger turlarin izdusumu bozulur).
    clean = [p for _, p in lap_pts if _max_gap(p) < MAX_REF_GAP]
    ref_lap = clean[0] if clean else min((p for _, p in lap_pts), key=_max_gap)
    ref = _periodic_line(_close_lap(ref_lap)[:, :2], step, smoothing=REF_S)
    allv = np.vstack([p for _, p in lap_pts])
    allp, speed = allv[:, :2], allv[:, 2]
    for _ in range(PASSES):
        ref_track = _offset_track(ref, 50.0)
        s, a = project_to_track(allp, ref_track)

        # 3) Pencerelerde ortalama (medyan) yaris cizgisi ve kullanilan genislik.
        L = ref_track.length
        s_ref = cumulative_distance(ref)
        lo, hi, mid, vel = (np.empty(len(ref)) for _ in range(4))
        cnt = np.zeros(len(ref))
        for i, si in enumerate(s_ref):
            d = np.abs((s - si + L / 2) % L - L / 2)
            idx = np.flatnonzero(d <= window / 2)
            cnt[i] = len(idx)
            if len(idx) < 8:
                idx = np.argsort(d)[:8]
            sel = a[idx]
            vel[i] = np.median(speed[idx])
            lo[i], hi[i] = np.percentile(sel, PCT)
            mid[i] = np.median(sel)
        # Hizli bolumlerde cizgi keskin kirilamaz: yumusatma uzunlugu hizla artar
        # (seyrek konum ornekleri yuksek hizda sahte kirilmalar uretiyor).
        # Verisiz pencere: nokta sayisi, cevresindeki (+-100 m) tipik sayinin
        # MIN_SHARE katindan az (yogunluk hizla degistigi icin yerel olcut).
        valid = cnt >= np.maximum(MIN_SHARE * median_filter(cnt, int(200 / step) | 1, mode="wrap"), 3)
        if not valid.all():  # verisiz pencereler: komsu gecerli pencerelerden aradegerleme
            mid[~valid] = np.interp(s_ref[~valid], s_ref[valid], mid[valid], period=L)
            vel[~valid] = np.interp(s_ref[~valid], s_ref[valid], vel[valid], period=L)
        mid = gaussian_filter1d(mid, MID_SIGMA / step, mode="wrap")
        # Verisiz bolgede referansin kendisi de guvenilmez: cizgi orada yalnizca
        # gecerli noktalardan gecen spline ile kopru gibi kurulur.
        ref = _periodic_line((ref + mid[:, None] * ref_track.normals)[valid], step, smoothing=SPLINE_S)
    # Hizli bolumlerde cizgi keskin kirilamaz; seyrek konum ornekleri (3.7 Hz,
    # 300 km/s'de ~22 m) orada sahte kirilmalar uretir. Bu yuzden cizginin
    # kendisi hiza bagli genislikte yumusatilir: sigma = max(MID_SIGMA, SMOOTH_TIME * v).
    vel = np.interp(cumulative_distance(ref) / _offset_track(ref, 1.0).length,
                    s_ref / L, minimum_filter1d(gaussian_filter1d(vel, 10.0 / step, mode="wrap"),
                                                int(2 * SMOOTH_SPAN / step) + 1, mode="wrap"))
    sig = np.maximum(MID_SIGMA, SMOOTH_TIME * vel) / step
    observed = _periodic_line(np.column_stack([_smooth_keep_shape(ref[:, 0], sig),
                                               _smooth_keep_shape(ref[:, 1], sig)]), step, smoothing=SPLINE_S)
    sig = np.interp(cumulative_distance(observed) / _offset_track(observed, 1.0).length,
                    cumulative_distance(ref) / _offset_track(ref, 1.0).length, sig)

    # 4) Orta cizgi: gozlenen cizgiyi ureten pist (ters minimum-egrilik).
    W = width if width is not None else TRACK_WIDTH.get(key, DEFAULT_WIDTH)
    center, fit_rms = inverse_center(observed, W, step=step, sigma=sig)
    half = np.full(len(center), W / 2)
    used = hi - lo + 2 * CAR_HALF

    # 5) DRS: en hizli 5 turun arac verisi (orta cizgi uzerinde).
    ctr = _offset_track(center, 50.0)
    Lc = ctr.length
    s_c = cumulative_distance(center)
    drs_votes = np.zeros(len(center))
    for lap in fast[:5]:
        t0 = datetime.fromisoformat(lap["date_start"])
        win = {"session_key": sk, "driver_number": lap["driver_number"],
               "date>": t0.isoformat(), "date<": (t0 + timedelta(seconds=lap["lap_duration"])).isoformat()}
        loc = _get("location", win)
        car = _get("car_data", win)
        if len(loc) < 20 or len(car) < 20:
            continue
        t_loc = np.array([(datetime.fromisoformat(p["date"]) - t0).total_seconds() for p in loc])
        t_car = np.array([(datetime.fromisoformat(c["date"]) - t0).total_seconds() for c in car])
        xy = np.array([[p["x"], p["y"]] for p in loc], dtype=float) * OPENF1_UNIT
        s_loc, _ = project_to_track(xy, ctr)
        s_cont = np.unwrap(s_loc / Lc * 2 * np.pi) * Lc / (2 * np.pi)
        s_car = np.interp(t_car, t_loc, s_cont) % Lc
        open_ = np.array([(c.get("drs") or 0) >= 10 for c in car], dtype=float)
        o = np.argsort(s_car)
        drs_votes += np.interp(s_c, s_car[o], open_[o], period=Lc) > 0.5
    drs = drs_votes >= 3

    stats = BuildStats(session=session_name, laps=len(lap_pts), drivers=len(by_driver), points=len(allp), length=Lc,
                       width=W, used_median=float(np.median(used)), fit_rms=fit_rms,
                       drs_share=float(drs.mean()))
    log(f"{key} ({session_name}): {stats.laps} tur, {stats.drivers} pilot, {Lc:.0f} m, genislik {W:.1f} m "
        f"(kullanilan medyan {stats.used_median:.1f} m), ters cizgi RMS {fit_rms:.2f} m, "
        f"DRS %{drs.mean() * 100:.0f}")
    return np.column_stack([center, half, half, drs.astype(float)]), stats


def save_f1_track(key: str, data: np.ndarray) -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    path = DATA_DIR / f"{key}.csv"
    np.savetxt(path, data, delimiter=",", fmt=["%.2f", "%.2f", "%.2f", "%.2f", "%d"],
               header="x_m,y_m,w_tr_right_m,w_tr_left_m,drs", comments="")
    return path
