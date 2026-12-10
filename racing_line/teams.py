"""Takim ve sezon bazinda arac profilleri.

Takimlar aracin gercek ozelliklerini (guc, bastirma, direnc) yayinlamaz. Burada
her takimin her sezondaki ARACI, o sezonun KURU siralama seanslarinda takimin en
hizli turlarinin hiz verisine (OpenF1) kalibre edilir:

    min_theta  sum_pist  sum_j ( v_model(s_j; theta) - v_gercek_j )^2 / K_pist
               + w^2 |z(theta) - z(theta_0)|^2

- Cizgi her pist icin sabittir: `f1_2025` profiliyle bulunmus minimum-zaman
  cizgisi (tum F1 araclari icin cizgi farki kucuktur; kalibrasyonu hizli tutar).
- DRS bolgeleri her takimin kendi turundan alinir.
- Ikinci terim zayif bir oncul (prior): parametreleri `f1_2025` degerlerine
  dogru hafifce ceker. mu ve ClA birbirinin yerine gecebildigi icin, oncul
  olmadan takimlar arasindaki farklar bu yondeki gurultuyle karisir.
- Hiz profili ve Jacobian JAX ile hesaplanir (bir takim-sezon ~ saniyeler).

Sonuclar racing_line/team_data.py dosyasina yazilir (scripts/calibrate_teams.py).
Parametreler EFEKTIF degerlerdir: bir takimin daha yuksek "guc" degeri, ayni
zamanda o sezonki suruculerinin ve kurulumunun etkisini de icerir.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .vehicle import VEHICLES, Vehicle

FIT_PARAMS = ("mu", "cl_a", "cd_a", "power", "drs_factor", "traction")
FIT_BOUNDS = {"mu": (1.5, 3.2), "cl_a": (0.5, 6.0), "cd_a": (0.6, 2.5), "power": (400e3, 900e3),
              "drs_factor": (0.4, 1.0), "traction": (0.2, 0.8)}

# Takim adi degisiklikleri: ayni ekip, farkli isim. Arayuzde gruplamak icin.
TEAM_LINEAGE = {
    "AlphaTauri": "Racing Bulls", "RB": "Racing Bulls", "Racing Bulls": "Racing Bulls",
    "Alfa Romeo": "Sauber", "Kick Sauber": "Sauber",
}


@dataclass
class TeamCase:
    """Bir pistteki gercek tur ve sabit cizgi."""
    track: str
    points: np.ndarray      # (N, 2) cizgi
    drs: np.ndarray         # (N,) bool, takimin kendi turundaki DRS bolgeleri
    s_center: np.ndarray    # (N,) orta cizgi s'si
    length: float
    s_car: np.ndarray       # (K,) hiz orneklerinin s'si
    v_car: np.ndarray       # (K,) [m/s]
    lap_time: float         # gercek tur suresi [s]
    driver: str


@dataclass
class TeamFit:
    vehicle: Vehicle
    rmse: float                   # [m/s], pistlerin karesel ortalamasi
    lap_errors: dict[str, float]  # pist -> model - gercek [s] (sabit cizgide)


def fit_team(cases: list[TeamCase], base: Vehicle | None = None, prior: float = 3.0) -> TeamFit:
    """Bir takim-sezonun aracini verilen pistlerdeki gercek turlara uydurur."""
    import jax
    import jax.numpy as jnp
    from scipy.optimize import least_squares

    from .speed_jax import _params, make_speed_fn

    base = (base or VEHICLES["f1_2025"]).with_(v_max=np.inf)
    lo = np.array([FIT_BOUNDS[p][0] for p in FIT_PARAMS])
    hi = np.array([FIT_BOUNDS[p][1] for p in FIT_PARAMS])
    span = hi - lo
    z0 = np.clip((np.array([getattr(base, p) for p in FIT_PARAMS]) - lo) / span, 0, 1)
    fixed = _params(base)  # (mass, mu, power, k_down, k_drag, v_max, brake_ratio, traction)
    from .vehicle import RHO

    fns = [make_speed_fn(c.points, c.drs) for c in cases]
    grids = [jnp.asarray(np.append(c.s_center, c.length)) for c in cases]

    def residuals(z):
        x = jnp.asarray(lo) + z * jnp.asarray(span)
        mu, cl_a, cd_a, power, drs_factor, traction = x
        params = (fixed[0], mu, power, 0.5 * RHO * cl_a, 0.5 * RHO * cd_a, fixed[5], fixed[6], traction)
        out = []
        for f, g, c in zip(fns, grids, cases):
            v = f(params, drs_factor)
            v_at = jnp.interp(jnp.asarray(c.s_car), g, jnp.append(v, v[0]))
            out.append((v_at - jnp.asarray(c.v_car)) / np.sqrt(len(c.v_car)))
        out.append(prior * (z - jnp.asarray(z0)) / np.sqrt(len(cases)))
        return jnp.concatenate(out)

    res_j = jax.jit(residuals)
    jac_j = jax.jit(jax.jacfwd(residuals))
    sol = least_squares(lambda z: np.asarray(res_j(jnp.asarray(z))), z0,
                        jac=lambda z: np.asarray(jac_j(jnp.asarray(z))),
                        bounds=(0, 1), x_scale=1.0)
    x = lo + sol.x * span
    vehicle = base.with_(**dict(zip(FIT_PARAMS, map(float, x))))

    # Pist basina hiz hatasi ve sabit cizgide tur suresi farki.
    sq, errors = [], {}
    for f, g, c in zip(fns, grids, cases):
        v = np.asarray(f(tuple(jnp.asarray(p) for p in _params(vehicle)), vehicle.drs_factor))
        v_at = np.interp(c.s_car, np.asarray(g), np.append(v, v[0]))
        sq.append(np.mean((v_at - c.v_car) ** 2))
        ds = np.linalg.norm(np.roll(c.points, -1, axis=0) - c.points, axis=1)
        errors[c.track] = float(np.sum(2.0 * ds / (v + np.roll(v, -1))) - c.lap_time)
    return TeamFit(vehicle=vehicle, rmse=float(np.sqrt(np.mean(sq))), lap_errors=errors)


# --------------------------------------------------------------------------- #
# Uretilmis veriye erisim
# --------------------------------------------------------------------------- #

def team_cars() -> list[dict]:
    """team_data.py'deki tum takim-sezon kayitlari (dosya henuz uretilmediyse bos)."""
    try:
        from .team_data import TEAM_CARS
    except ImportError:
        return []
    return TEAM_CARS


def team_vehicle(year: int, team: str) -> Vehicle:
    for rec in team_cars():
        if rec["year"] == year and rec["team"] == team:
            return Vehicle(name=f"{team} {year}", mass=800.0, v_max=np.inf,
                           brake_ratio=VEHICLES["f1_2025"].brake_ratio, **rec["params"])
    raise KeyError(f"{year} {team} icin profil yok.")
