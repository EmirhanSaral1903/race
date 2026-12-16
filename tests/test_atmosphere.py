import numpy as np
import pytest

from racing_line.atmosphere import air_density, track_density
from racing_line.speed import speed_profile
from racing_line.vehicle import RHO, VEHICLES

from test_speed import stadium


def test_air_density():
    assert air_density(0) == pytest.approx(RHO)
    assert air_density(2240) / RHO == pytest.approx(0.80, abs=0.01)  # Mexico City
    assert track_density("MexicoCity 2025") < track_density("Monza 2025") < RHO
    assert track_density("Bilinmeyen") == pytest.approx(RHO)


def test_thin_air_less_downforce_and_drag():
    vh = VEHICLES["f1_2025"]
    thin = vh.with_(rho=air_density(2240))
    assert thin.downforce(80.0) < vh.downforce(80.0) and thin.drag(80.0) < vh.drag(80.0)
    a, b = speed_profile(stadium(), vh), speed_profile(stadium(), thin)
    assert b.v.max() > a.v.max()        # duzlukte daha az direnc
    assert b.v.min() < a.v.min()        # virajda daha az bastirma


def test_jax_matches_numpy_with_density():
    import jax.numpy as jnp
    from racing_line.speed_jax import _params, make_speed_fn
    vh = VEHICLES["f1_2025"].with_(rho=air_density(1500), v_max=np.inf)
    pts = stadium()
    v_np = speed_profile(pts, vh).v
    v_jax = np.asarray(make_speed_fn(pts)(tuple(jnp.asarray(p) for p in _params(vh)), 1.0))
    np.testing.assert_allclose(v_jax, v_np, rtol=2e-3)
