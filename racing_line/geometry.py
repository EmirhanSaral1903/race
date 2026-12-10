"""Kapali egriler icin geometri yardimcilari."""

from __future__ import annotations

import numpy as np


def segment_lengths(points: np.ndarray) -> np.ndarray:
    """Kapali egride i -> i+1 parca uzunluklari (son parca ilk noktaya doner)."""
    return np.linalg.norm(np.roll(points, -1, axis=0) - points, axis=1)


def curvature(points: np.ndarray) -> np.ndarray:
    """Kapali bir poligon icin isaretli egrilik [1/m] (sola donus pozitif).

    Her noktada komsu iki noktadan gecen cemberin (circumcircle) egriligi
    kullanilir; esit olmayan aralikli noktalarda da dogru sonuc verir.
    """
    p_prev = np.roll(points, 1, axis=0)
    p_next = np.roll(points, -1, axis=0)
    a = points - p_prev
    b = p_next - points
    c = p_next - p_prev
    cross = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
    denom = np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1) * np.linalg.norm(c, axis=1)
    return 2.0 * cross / denom


def cumulative_distance(points: np.ndarray) -> np.ndarray:
    """Her noktanin baslangictan itibaren yay uzunlugu konumu [m]."""
    return np.concatenate([[0.0], np.cumsum(segment_lengths(points))[:-1]])
