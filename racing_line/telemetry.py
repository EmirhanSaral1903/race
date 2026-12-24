"""Faz 4: Gercek F1 telemetrisi (OpenF1) ve pist koordinatlarina hizalama.

Veri kaynagi: OpenF1 (https://openf1.org), gecmis seanslar icin ucretsiz ve
hesapsiz. (FastF1'in kullandigi F1 canli zamanlama arsivi artik F1 hesabi
istiyor; bu yuzden OpenF1 tercih edildi.)

Sensorler ~3.7 Hz'de ornekleniyor: 340 km/h'de iki konum ornegi arasi ~25 m.
Bu, hiz karsilastirmasi icin yeterli ama gercek cizginin metre-alti
ayrintisini cozmek icin kabadir.

Hizalama
--------
OpenF1 konumlari (x, y) farkli bir koordinat sisteminde ve farkli birimdedir.
Gercek tur noktalari, birim donusumunden (desimetre -> metre) sonra pist orta
cizgisine bir donme + oteleme (gerekirse yansima) ile ICP (iterative closest
point) kullanilarak oturtulur. Birden cok baslangic acisi denenir; en dusuk
ortalama mesafeyi veren cozum secilir. Hizalama hatasi buyukse (veya gercek tur
pistin bir kismini kapsamiyorsa) pist duzeni degismis olabilir.
"""

from __future__ import annotations

import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from .track import Track

API = "https://api.openf1.org/v1/"
CACHE_DIR = Path(__file__).resolve().parent.parent / "data" / "openf1"

# TUMFTM pist adi -> OpenF1 circuit_short_name
from .f1_tracks import F1_CIRCUITS_2025, SUFFIX as F1_SUFFIX  # noqa: E402

OPENF1_CIRCUITS = {
    "Austin": "Austin", "Budapest": "Hungaroring", "Catalunya": "Catalunya",
    "Melbourne": "Melbourne", "MexicoCity": "Mexico City", "Montreal": "Montreal",
    "Monza": "Monza", "Sakhir": "Sakhir", "SaoPaulo": "Interlagos",
    "Shanghai": "Shanghai", "Silverstone": "Silverstone", "Spa": "Spa-Francorchamps",
    "Spielberg": "Spielberg", "Suzuka": "Suzuka", "YasMarina": "Yas Marina Circuit",
    "Zandvoort": "Zandvoort",
}
OPENF1_CIRCUITS.update({k + F1_SUFFIX: v for k, v in F1_CIRCUITS_2025.items()})


# --------------------------------------------------------------------------- #
# Veri cekme
# --------------------------------------------------------------------------- #

def _get(endpoint: str, params: dict, cache: bool = True) -> list[dict]:
    """OpenF1 sorgusu; sonuc data/openf1 altinda JSON olarak onbellege alinir."""
    # OpenF1 araliklari 'date>=deger' bicimindedir: bunun icin anahtar 'date>'
    # olarak verilir ve araya giren '=' ifadeyi tamamlar. Degerler URL-kodlanir.
    query = "&".join(f"{k}={urllib.parse.quote(str(v), safe='')}" for k, v in params.items())
    url = f"{API}{endpoint}?{query}"
    digest = hashlib.sha1(url.encode()).hexdigest()[:12]
    path = CACHE_DIR / f"{endpoint}_{digest}.json"
    if cache and path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    req = urllib.request.Request(url, headers={"User-Agent": "racing-line-research"})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.load(resp)
            break
        except urllib.error.HTTPError as e:
            # 429: hiz siniri. Sunucunun onerdigi kadar (yoksa ustel) bekleyip tekrar dene.
            if e.code != 429 or attempt == 5:
                raise
            wait = float(e.headers.get("Retry-After") or 2 ** attempt)
            time.sleep(min(wait, 30.0))
    if cache:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")
    return data


@dataclass
class RealLap:
    track: str
    year: int
    driver: str
    team: str
    lap_time: float       # [s] resmi tur suresi
    t_pos: np.ndarray     # (M,) konum ornek zamanlari, tur basindan [s]
    xy_raw: np.ndarray    # (M, 2) OpenF1 koordinatlari
    t_car: np.ndarray     # (K,) arac verisi ornek zamanlari [s]
    speed: np.ndarray     # (K,) [m/s]
    throttle: np.ndarray  # (K,) [%]
    brake: np.ndarray     # (K,) 0/100
    gear: np.ndarray      # (K,)
    drs: np.ndarray       # (K,) bool, DRS kanadi acik mi


def _seconds(dates: list[str], t0: datetime) -> np.ndarray:
    return np.array([(datetime.fromisoformat(d) - t0).total_seconds() for d in dates])


def session_key(track: str, year: int, session_name: str = "Qualifying") -> int:
    if track not in OPENF1_CIRCUITS:
        raise ValueError(f"'{track}' icin F1 verisi yok. Secenekler: {', '.join(OPENF1_CIRCUITS)}")
    circuit = OPENF1_CIRCUITS[track]
    sessions = [s for s in _get("sessions", {"year": year, "session_name": session_name})
                if s["circuit_short_name"] == circuit]
    if not sessions:
        raise LookupError(f"{year} {circuit} {session_name} seansi bulunamadi.")
    return sessions[0]["session_key"]


def session_was_wet(sk: int) -> bool:
    """Seans sirasinda yagmur kaydedildi mi (OpenF1 weather)."""
    return any(w.get("rainfall") for w in _get("weather", {"session_key": sk}))


def session_drivers(sk: int) -> dict[int, dict]:
    """surucu numarasi -> OpenF1 surucu kaydi (full_name, team_name, team_colour, ...)."""
    return {d["driver_number"]: d for d in _get("drivers", {"session_key": sk})}


def session_best_laps(sk: int) -> list[dict]:
    """Gecerli tur suresi olan, pit cikisi olmayan turlar."""
    return [l for l in _get("laps", {"session_key": sk})
            if l.get("lap_duration") and l.get("date_start") and not l.get("is_pit_out_lap")]


def fetch_fastest_lap(track: str, year: int = 2025, session_name: str = "Qualifying",
                      team: str | None = None) -> RealLap:
    """Seansin (team verilirse o takimin) en hizli turunu (konum + hiz/gaz/fren) indirir."""
    sk = session_key(track, year, session_name)
    drivers = session_drivers(sk)
    laps = session_best_laps(sk)
    if team is not None:
        laps = [l for l in laps if drivers.get(l["driver_number"], {}).get("team_name") == team]
        if not laps:
            raise LookupError(f"{year} {track}: {team} icin tur yok.")
    best = min(laps, key=lambda l: l["lap_duration"])
    dn = best["driver_number"]
    drv = drivers.get(dn, {})

    t0 = datetime.fromisoformat(best["date_start"])
    t1 = t0 + timedelta(seconds=best["lap_duration"])
    # Turun iki ucunda da biraz pay al ki hizalama/enterpolasyon kenarda kopmasin.
    window = {"session_key": sk, "driver_number": dn,
              "date>": (t0 - timedelta(seconds=2)).isoformat(),
              "date<": (t1 + timedelta(seconds=2)).isoformat()}
    loc = _get("location", window)
    car = _get("car_data", window)
    if len(loc) < 50 or len(car) < 50:
        raise LookupError("Bu tur icin yeterli telemetri yok.")

    return RealLap(
        track=track, year=year,
        driver=drv.get("full_name", str(dn)), team=drv.get("team_name", ""),
        lap_time=float(best["lap_duration"]),
        t_pos=_seconds([p["date"] for p in loc], t0),
        xy_raw=np.array([[p["x"], p["y"]] for p in loc], dtype=float),
        t_car=_seconds([c["date"] for c in car], t0),
        speed=np.array([c["speed"] for c in car], dtype=float) / 3.6,
        throttle=np.array([c["throttle"] for c in car], dtype=float),
        brake=np.array([c["brake"] for c in car], dtype=float),
        gear=np.array([c["n_gear"] for c in car], dtype=float),
        # OpenF1 DRS kodlari: 10, 12, 14 = acik; 8 = bir sonraki bolgede kullanilabilir.
        drs=np.array([(c.get("drs") or 0) >= 10 for c in car], dtype=bool),
    )


# --------------------------------------------------------------------------- #
# Hizalama
# --------------------------------------------------------------------------- #

@dataclass
class Alignment:
    scale: float
    rotation: np.ndarray  # (2, 2), yansima icerebilir
    offset: np.ndarray    # (2,)
    rms: float            # hizalanmis noktalarin orta cizgiye RMS mesafesi [m]
    coverage: float       # gercek tura 15 m'den yakin orta cizgi orani [0-1]

    def apply(self, xy: np.ndarray) -> np.ndarray:
        return self.scale * xy @ self.rotation.T + self.offset

    @property
    def ok(self) -> bool:
        """Kotu uyum genelde pist duzeninin degistigini gosterir (TUMFTM verisi ~2019)."""
        return self.rms < 4.0 and self.coverage > 0.95


OPENF1_UNIT = 0.1  # OpenF1 x/y birimi: desimetre


def _rigid(src: np.ndarray, dst: np.ndarray, scale: float, reflect: bool):
    """Sabit olcekte src -> dst en kucuk kareler donme (+ istenirse yansima) ve oteleme."""
    mu_s, mu_d = src.mean(0), dst.mean(0)
    U, _, Vt = np.linalg.svd((dst - mu_d).T @ (src - mu_s))
    D = np.eye(2)
    D[1, 1] = (-1.0 if reflect else 1.0) * np.sign(np.linalg.det(U @ Vt))
    R = U @ D @ Vt
    return R, mu_d - scale * R @ mu_s


def align_to_track(xy_raw: np.ndarray, track: Track, scale: float = OPENF1_UNIT,
                   iterations: int = 60) -> Alignment:
    """Gercek tur noktalarini pist orta cizgisine oturtur (coklu baslangicli ICP).

    Olcek bilindigi icin sabit tutulur. Serbest olcekli ICP, noktalari tek bir
    yere buzerek (olcek -> 0) sahte bir "sifir hata" cozumune kacabiliyor.
    """
    dense = _densify(track.center, 1.0)
    tree = cKDTree(dense)
    c_src, c_dst = xy_raw.mean(0), track.center.mean(0)

    best: Alignment | None = None
    for reflect in (False, True):
        F = np.diag([1.0, -1.0]) if reflect else np.eye(2)
        for ang in np.deg2rad(np.arange(0, 360, 20)):
            c, s = np.cos(ang), np.sin(ang)
            R = np.array([[c, -s], [s, c]]) @ F
            t = c_dst - scale * R @ c_src
            for _ in range(iterations):
                _, idx = tree.query(scale * xy_raw @ R.T + t)
                R, t = _rigid(xy_raw, dense[idx], scale, reflect)
            moved = scale * xy_raw @ R.T + t
            rms = float(np.sqrt(np.mean(tree.query(moved)[0] ** 2)))
            if best is None or rms < best.rms:
                # Ornekler hizli bolumlerde >25 m aralikli: noktalara degil, aralarindaki cizgiye uzaklik.
                coverage = float(np.mean(cKDTree(_densify(moved, 2.0)).query(track.center)[0] < 15.0))
                best = Alignment(scale, R, t, rms, coverage)
    return best


def _densify(points: np.ndarray, step: float) -> np.ndarray:
    """Kapali poligonu ~step aralikla sik orneklenmis noktalara cevirir."""
    out = []
    nxt = np.roll(points, -1, 0)
    for a, b in zip(points, nxt):
        k = max(int(np.ceil(np.linalg.norm(b - a) / step)), 1)
        out.append(a + (b - a) * np.linspace(0, 1, k, endpoint=False)[:, None])
    return np.vstack(out)


def project_to_track(xy: np.ndarray, track: Track) -> tuple[np.ndarray, np.ndarray]:
    """Noktalari orta cizgiye izdusurur: (s [m], saga kayma alpha [m])."""
    c = track.center
    seg = np.roll(c, -1, 0) - c
    seg_len = np.linalg.norm(seg, axis=1)
    s_start = np.concatenate([[0.0], np.cumsum(seg_len)[:-1]])
    tree = cKDTree(c)
    n = len(c)

    s_out = np.empty(len(xy))
    a_out = np.empty(len(xy))
    _, nearest = tree.query(xy)
    for j, (p, i) in enumerate(zip(xy, nearest)):
        best = None
        for k in ((i - 1) % n, i):  # en yakin noktaya komsu iki parca
            u = np.clip(np.dot(p - c[k], seg[k]) / seg_len[k] ** 2, 0.0, 1.0)
            foot = c[k] + u * seg[k]
            d = np.linalg.norm(p - foot)
            if best is None or d < best[0]:
                t, r = seg[k] / seg_len[k], p - foot
                side = np.sign(t[0] * r[1] - t[1] * r[0]) or 1.0  # sol pozitif
                best = (d, s_start[k] + u * seg_len[k], -side * d)
        _, s_out[j], a_out[j] = best
    return s_out, a_out


def unwrap_distance(s: np.ndarray, length: float) -> np.ndarray:
    """Baslangic cizgisinden gecerken s'nin sifira donmesini duzeltir (monoton)."""
    return np.unwrap(s, period=length)
