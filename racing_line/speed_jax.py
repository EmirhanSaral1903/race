"""Turevlenebilir tur suresi (JAX).

speed.py'deki ileri-geri gecis yonteminin birebir aynisidir, ancak JAX ile
yazildigi icin tur suresinin TUM cizgi noktalarina gore gradyani tek bir geri
gecisle (reverse-mode otomatik turev) bulunur. Sonlu farkla her degisken icin
ayri bir hiz profili hesaplamak gerekiyordu; burada maliyet degisken sayisindan
bagimsizdir.

Turevlenebilirlik notlari:
- min(), |kappa| gibi islemler her yerde turevli degildir; JAX bu noktalarda
  bir alt-gradyan verir, L-BFGS icin yeterlidir.
- sqrt(0)'in turevi sonsuz oldugundan kokler kucuk bir taban degerle alinir.
- Dongunun baslatildigi nokta (viraj limitinin en dusuk oldugu yer) bir
  secimdir; gradyan bu secimden gecmez (stop_gradient).
"""

from __future__ import annotations

from functools import partial

import jax
import jax.numpy as jnp
import numpy as np

from .geometry import curvature_window
from .speed import CURVATURE_BASELINE
from .vehicle import G, Vehicle

jax.config.update("jax_enable_x64", True)

_EPS = 1e-9
_BIG_SPEED = 1e3  # v_max = inf yerine kullanilan "sinirsiz" hiz [m/s]


def _safe_sqrt(x):
    return jnp.sqrt(jnp.maximum(x, _EPS))


def _curvature(p, k: int):
    """speed.py ile ayni: i-k, i, i+k noktalarindan gecen cember."""
    a = p - jnp.roll(p, k, axis=0)
    b = jnp.roll(p, -k, axis=0) - p
    c = jnp.roll(p, -k, axis=0) - jnp.roll(p, k, axis=0)
    cross = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
    norm = lambda v: _safe_sqrt(jnp.sum(v * v, axis=1))  # noqa: E731
    return 2.0 * cross / (norm(a) * norm(b) * norm(c))


def _params(vh: Vehicle) -> tuple[float, ...]:
    v_max = vh.v_max if np.isfinite(vh.v_max) else _BIG_SPEED
    return (float(vh.mass), float(vh.mu), float(vh.power),
            0.5 * float(vh.rho) * float(vh.cl_a), 0.5 * float(vh.rho) * float(vh.cd_a), float(v_max),
            float(vh.brake_ratio), float(vh.traction))


def _speeds(points, params, k_window: int, drag_scale):
    """(v, ds): her noktadaki hiz (n,) ve parca uzunluklari (n,)."""
    mass, mu, power, k_down, k_drag, v_max, brake_ratio, traction = params
    n = points.shape[0]
    kappa = _curvature(points, k_window)
    ds = _safe_sqrt(jnp.sum((jnp.roll(points, -1, axis=0) - points) ** 2, axis=1))

    # Viraj limiti (bastirma kuvveti dahil).
    denom = jnp.abs(kappa) - mu * k_down / mass
    v_lat = jnp.where(denom > 0, jnp.sqrt(mu * G / jnp.maximum(denom, _EPS)), v_max)
    v_lat = jnp.minimum(v_lat, v_max)

    def grip(v):
        return mu * (G + k_down * v * v / mass)

    def remaining(v, k):
        total, lat = grip(v), v * v * jnp.abs(k)
        return brake_ratio * _safe_sqrt(total * total - lat * lat)

    def accel(v, k, sc):
        engine = power / (mass * jnp.maximum(v, 1.0))
        return jnp.minimum(traction * remaining(v, k), engine) - sc * k_drag * v * v / mass

    def brake(v, k, sc):
        return remaining(v, k) + sc * k_drag * v * v / mass

    # En sinirlayici noktayi basa al (secim turevlenmez).
    i0 = jax.lax.stop_gradient(jnp.argmin(v_lat))
    k = jnp.roll(kappa, -i0)
    d = jnp.roll(ds, -i0)
    vl = jnp.roll(v_lat, -i0)
    sc = jnp.roll(drag_scale, -i0)
    vl_next = jnp.roll(vl, -1)

    # Ileri gecis: v[i] -> v[i+1]
    def fwd(v, x):
        k_i, d_i, lim, sc_i = x
        v_new = jnp.minimum(lim, _safe_sqrt(v * v + 2.0 * accel(v, k_i, sc_i) * d_i))
        return v_new, v_new

    # Iki ileri gecis: ikincisi, tur sonunda varilan hiz viraj limitinden
    # dusukse o hizdan baslar (speed.py ile ayni).
    _, v_tail = jax.lax.scan(fwd, vl[0], (k, d, vl_next, sc))
    v_0 = jnp.minimum(vl[0], v_tail[-1])
    _, v_tail = jax.lax.scan(fwd, v_0, (k, d, vl_next, sc))
    v = jnp.concatenate([v_0[None], v_tail])        # (n+1,)
    v_start = jnp.minimum(v[0], v[n])
    v = v.at[0].set(v_start).at[n].set(v_start)

    # Geri gecis: v[i+1] -> v[i]
    k_next = jnp.roll(k, -1)
    sc_next = jnp.roll(sc, -1)

    def bwd(v_after, x):
        v_fwd_i, k_n, d_i, sc_n = x
        v_i = jnp.minimum(v_fwd_i, _safe_sqrt(v_after * v_after + 2.0 * brake(v_after, k_n, sc_n) * d_i))
        return v_i, v_i

    _, v_head = jax.lax.scan(bwd, v[n], (v[:n], k_next, d, sc_next), reverse=True)
    # Orijinal siraya geri don (i0 kadar geri kaydir).
    return jnp.roll(v_head, i0), ds


@partial(jax.jit, static_argnums=(2,))
def _lap_time(points, params, k_window: int, drag_scale):
    v, ds = _speeds(points, params, k_window, drag_scale)
    return jnp.sum(2.0 * ds / (v + jnp.roll(v, -1)))


def make_speed_fn(points: np.ndarray, drs: np.ndarray | None = None,
                  curvature_baseline: float = CURVATURE_BASELINE):
    """Sabit bir cizgi icin (Vehicle -> parametre demeti) -> hiz (n,) fonksiyonu.

    Kalibrasyonda kullanilir: parametrelere gore Jacobian jax.jacfwd ile alinir.
    Donen fonksiyon f(params, drs_factor) seklindedir; params = _params(vehicle).
    """
    k_window = curvature_window(points, curvature_baseline)
    p = jnp.asarray(points)
    mask = jnp.zeros(len(points), dtype=bool) if drs is None else jnp.asarray(drs)

    def f(params, drs_factor):
        scale = jnp.where(mask, drs_factor, 1.0)
        return _speeds(p, params, k_window, scale)[0]

    return f


def make_lap_time(center: np.ndarray, normals: np.ndarray, vehicle: Vehicle,
                  curvature_baseline: float = CURVATURE_BASELINE,
                  drs: np.ndarray | None = None):
    """alpha -> (tur suresi, gradyan) fonksiyonu dondurur (NumPy girdi/cikti).

    drs: (N,) bool DRS bolgeleri (speed_profile ile ayni anlam).

    Egrilik tabani (nokta sayisi) orta cizginin nokta araligindan bir kez
    hesaplanir; cizgi kaydikca aralik birkac yuzde degisse de taban sabit kalir.
    """
    k_window = curvature_window(center, curvature_baseline)
    c = jnp.asarray(center)
    nrm = jnp.asarray(normals)
    params = tuple(jnp.asarray(x) for x in _params(vehicle))
    scale = vehicle.drag_scale(drs)
    scale = jnp.ones(len(center)) if scale is None else jnp.asarray(scale, dtype=float)

    def t_of_alpha(alpha):
        return _lap_time(c + alpha[:, None] * nrm, params, k_window, scale)

    vg = jax.jit(jax.value_and_grad(t_of_alpha))
    f = jax.jit(t_of_alpha)

    def value(alpha: np.ndarray) -> float:
        return float(f(jnp.asarray(alpha)))

    def value_and_grad(alpha: np.ndarray) -> tuple[float, np.ndarray]:
        t, g = vg(jnp.asarray(alpha))
        return float(t), np.asarray(g)

    return value, value_and_grad
