"""Faz 2: Minimum egrilik yaris cizgisi.

Problem
-------
Yaris cizgisindeki her nokta, orta cizgi noktasinin normal yonunde kaydirilmis
halidir:

    p_i = c_i + alpha_i * n_i ,   -(w_left_i - m) <= alpha_i <= (w_right_i - m)

Burada `m`, aracin yari genisligi + guvenlik payidir. Amac, cizgi boyunca
toplam kare egriligi en aza indirmektir:

    min_alpha  J(alpha) = sum_i kappa_i(alpha)^2 * ds_i

Neden minimum egrilik? Bir virajdaki azami hiz v = sqrt(mu * g / kappa)
oldugundan egriligi azaltmak viraj hizini arttirir. Bu, minimum tur suresinin
iyi ve hizli bir yaklasimidir (Faz 3'te hiz profili ile tur suresi hesaplanacak).

Cozum iki asamada yapilir
-------------------------
1) Baslangic (konveks QP): Egrilik, ikinci farkla p_{i+1} - 2 p_i + p_{i-1}
   seklinde yaklasiklanir. Bu ifade alpha'ya gore DOGRUSAL oldugundan problem
   kutu kisitli bir en kucuk kareler problemidir ve global optimumu OSQP ile
   hemen bulunur. Ancak bu ifade aslinda kappa * ds^2'yi olcer: ds kucukken
   (virajin ici) daha kucuk cikar ve cizgiyi gereginden fazla ice ceker.
   Ornegin sabit genislikli bir cemberde cizgiyi ic kenara yapistirir, oysa
   en az egrilik dis kenardadir.

2) Iyilestirme (Gauss-Newton): Gercek geometrik egrilik (her noktada komsu iki
   noktadan gecen cember) alpha etrafinda dogrusallastirilir:

       kappa(alpha + delta) ~ kappa(alpha) + K delta

   K, her egriligin yalnizca 3 komsu noktaya bagli olmasi sayesinde dongusel
   uc-bantli seyrek bir matristir. Her adim yine bir kutu kisitli QP'dir; adim
   boyu bir guven bolgesiyle sinirlanir ve J azalmadikca adim kucultulur.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import osqp
import scipy.sparse as sp

from .geometry import curvature, segment_lengths
from .track import Track


@dataclass
class RacingLine:
    track: Track
    alpha: np.ndarray   # (N,) orta cizgiden saga kayma [m] (negatif = sol)
    points: np.ndarray  # (N, 2) yaris cizgisi koordinatlari [m]
    iterations: int = 0  # Gauss-Newton adim sayisi

    @property
    def curvature(self) -> np.ndarray:
        return curvature(self.points)

    @property
    def length(self) -> float:
        return float(segment_lengths(self.points).sum())


# --------------------------------------------------------------------------- #
# Yardimcilar
# --------------------------------------------------------------------------- #

def _box_qp(P: sp.spmatrix, q: np.ndarray, lb: np.ndarray, ub: np.ndarray) -> np.ndarray:
    """min 1/2 x^T P x + q^T x,  lb <= x <= ub  (OSQP, seyrek)."""
    scale = 1.0 / max(abs(P.diagonal()).max(), 1e-12)  # sayisal olcekleme
    solver = osqp.OSQP()
    solver.setup(sp.triu(P * scale, format="csc"), q * scale,
                 sp.identity(len(q), format="csc"), lb, ub,
                 verbose=False, eps_abs=1e-7, eps_rel=1e-7,  # polishing kesinligi saglar
                 max_iter=200_000, polishing=True)
    res = solver.solve(raise_error=False)
    if res.info.status not in ("solved", "solved inaccurate"):
        raise RuntimeError(f"Optimizasyon basarisiz: {res.info.status}")
    return np.clip(res.x, lb, ub)


def _second_difference_matrix(n: int) -> sp.csr_matrix:
    """Kapali dongu icin (n x n) ikinci fark matrisi: x_{i-1} - 2 x_i + x_{i+1}."""
    d = sp.diags([np.ones(n - 1), -2.0 * np.ones(n), np.ones(n - 1)], [-1, 0, 1],
                 shape=(n, n), format="lil")
    d[0, n - 1] = 1.0
    d[n - 1, 0] = 1.0
    return d.tocsr()


def _three_point_curvature(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> np.ndarray:
    """a, b, c noktalarindan gecen cemberin isaretli egriligi (vektorel)."""
    u, v, w = b - a, c - b, c - a
    cross = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    return 2.0 * cross / (np.linalg.norm(u, axis=1) * np.linalg.norm(v, axis=1)
                          * np.linalg.norm(w, axis=1))


def _curvature_jacobian(points: np.ndarray, normals: np.ndarray, h: float = 1e-4) -> sp.csr_matrix:
    """d kappa_i / d alpha_j: dongusel uc-bantli matris (merkezi sonlu fark)."""
    n = len(points)
    prev_p, next_p = np.roll(points, 1, 0), np.roll(points, -1, 0)
    prev_n, next_n = np.roll(normals, 1, 0), np.roll(normals, -1, 0)

    def d(fn):
        return (fn(h) - fn(-h)) / (2 * h)

    d_prev = d(lambda e: _three_point_curvature(prev_p + e * prev_n, points, next_p))
    d_cur = d(lambda e: _three_point_curvature(prev_p, points + e * normals, next_p))
    d_next = d(lambda e: _three_point_curvature(prev_p, points, next_p + e * next_n))

    i = np.arange(n)
    rows = np.concatenate([i, i, i])
    cols = np.concatenate([(i - 1) % n, i, (i + 1) % n])
    return sp.csr_matrix((np.concatenate([d_prev, d_cur, d_next]), (rows, cols)), shape=(n, n))


def _node_lengths(points: np.ndarray) -> np.ndarray:
    """Her noktaya dusen yay uzunlugu: komsu iki parcanin ortalamasi."""
    seg = segment_lengths(points)
    return 0.5 * (seg + np.roll(seg, 1))


def curvature_cost(points: np.ndarray) -> float:
    """J = sum kappa_i^2 * ds_i  [1/m]"""
    return float(np.sum(curvature(points) ** 2 * _node_lengths(points)))


# --------------------------------------------------------------------------- #
# Asama 1: konveks baslangic
# --------------------------------------------------------------------------- #

def _initial_qp(center: np.ndarray, normals: np.ndarray, lb: np.ndarray, ub: np.ndarray) -> np.ndarray:
    D = _second_difference_matrix(len(center))
    A = sp.vstack([D @ sp.diags(normals[:, 0]), D @ sp.diags(normals[:, 1])]).tocsc()
    b = np.concatenate([D @ center[:, 0], D @ center[:, 1]])
    # ||A x + b||^2 = x^T (A^T A) x + 2 (A^T b)^T x + sabit
    return _box_qp(2.0 * (A.T @ A), 2.0 * (A.T @ b), lb, ub)


# --------------------------------------------------------------------------- #
# Ana fonksiyon
# --------------------------------------------------------------------------- #

def minimum_curvature_line(
    track: Track,
    vehicle_width: float = 2.0,
    safety_margin: float = 0.5,
    max_iterations: int = 50,
    trust_radius: float = 1.0,
    tol: float = 1e-4,
) -> RacingLine:
    """Pist sinirlari icinde toplam kare egriligi en kucuk olan cizgiyi bulur.

    max_iterations: Gauss-Newton adim siniri (0 -> yalnizca konveks baslangic).
    trust_radius:   bir adimda bir noktanin en fazla kayabilecegi mesafe [m].
    tol:            en buyuk kayma bundan kucukse dur [m].
    """
    margin = vehicle_width / 2.0 + safety_margin
    if np.any(track.width_left + track.width_right < 2 * margin):
        raise ValueError("Pist bazi noktalarda arac + guvenlik payindan dar.")

    center, normals = track.center, track.normals
    lb = -(track.width_left - margin)
    ub = track.width_right - margin

    def points(a: np.ndarray) -> np.ndarray:
        return center + a[:, None] * normals

    alpha = _initial_qp(center, normals, lb, ub)
    cost = curvature_cost(points(alpha))
    radius = trust_radius
    n_iter = 0

    for n_iter in range(1, max_iterations + 1):
        pts = points(alpha)
        kappa = curvature(pts)
        W = sp.diags(_node_lengths(pts))
        K = _curvature_jacobian(pts, normals)

        # min (kappa + K d)^T W (kappa + K d) + mu |d|^2   (mu: Levenberg sonumlemesi)
        P = 2.0 * (K.T @ W @ K)
        P = P + sp.identity(len(alpha)) * (1e-6 * abs(P.diagonal()).max())
        q = 2.0 * (K.T @ (W @ kappa))

        while True:
            step = _box_qp(P, q, np.maximum(lb - alpha, -radius), np.minimum(ub - alpha, radius))
            new_alpha = np.clip(alpha + step, lb, ub)
            new_cost = curvature_cost(points(new_alpha))
            if new_cost < cost or radius < tol:
                break
            radius *= 0.5  # J artti: guven bolgesini daralt

        if new_cost >= cost:  # daha fazla iyilesme yok
            break
        alpha, cost = new_alpha, new_cost
        radius = min(radius * 2.0, trust_radius)
        if np.abs(step).max() < tol:
            break

    return RacingLine(track=track, alpha=alpha, points=points(alpha), iterations=n_iter)
