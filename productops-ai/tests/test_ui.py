from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from productops.agents.analysts import EXAMPLE
from productops.storage.store import Store


@pytest.fixture
def ui(tmp_path, monkeypatch):
    monkeypatch.setenv("PRODUCTOPS_HOME", str(tmp_path))
    return AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=25
    ).run()


def click(ui, label):
    next(x for x in ui.button if x.label == label).click().run()
    assert not ui.exception and not ui.error


def test_navigation(ui):
    for n in range(10):
        ui.button(key="nav" + str(n)).click().run()
        assert not ui.exception and not ui.error and len(ui.title) == 1


def test_five_minutes(ui, tmp_path):
    assert ui.title[0].value == "Overview"
    click(ui, "Daily Briefing")
    click(ui, "Refresh briefing")
    assert ui.session_state["brief"]["stats"]["mode"] == "Replay"
    click(ui, "Backlog")
    ui.segmented_control(key="backlog_mode").set_value("Story review").run()
    click(ui, "Generate improvement")
    assert len(ui.session_state["review"][-1]["draft"]["ac"]) == 3
    click(ui, "Change Impact")
    click(ui, "Analyze impact")
    click(ui, "Send to approvals")
    ui.text_input[0].set_value("Agree on the boundary").run()
    click(ui, "Approve locally")
    s = Store(tmp_path / "demo.sqlite")
    assert s.current()[1].reqs["REQ-006"] == EXAMPLE and len(s.rows("audit")) == 1
    click(ui, "Integrations and Settings")
    ui.checkbox[0].check().run()
    click(ui, "Reset demo")
    assert s.current()[1].reqs["REQ-006"] != EXAMPLE


def test_settings_isolation(ui):
    click(ui, "Integrations and Settings")
    click(ui, "Switch to connected mode")
    assert ui.session_state["connected"]
    click(ui, "Switch to demo")
    assert not ui.session_state["connected"]
