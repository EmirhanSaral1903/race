"""Arayuz duman testi: uygulama hatasiz acilir ve temel secimler calisir (ag gerekmez)."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def pick(at, label):
    return next(s for s in at.selectbox if s.label == label)


@pytest.fixture(scope="module")
def app():
    return AppTest.from_file(APP, default_timeout=120).run()


def test_opens_without_errors(app):
    assert not app.exception
    assert any('class="time"' in m.value for m in app.markdown)
    assert len(app.tabs) == 5


def test_switch_track_season_and_generic_car(app):
    pick(app, "Pist").set_value("Monaco 2025").run()
    assert not app.exception
    pick(app, "Sezon").set_value(2023).run()
    assert not app.exception
    pick(app, "Sezon").set_value("Genel").run()
    assert not app.exception and pick(app, "Araç").value == "f1_2025"
