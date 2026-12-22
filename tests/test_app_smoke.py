# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: tests/test_app_smoke.py - Headless load of every Streamlit page
# ------------------------------------------------------------

"""Every Streamlit page loads, and the main button on each page does not raise."""

from pathlib import Path

import pytest

pytest.importorskip("streamlit.testing.v1")
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
PAGES = [
    "pages/01_Agent_PEAS.py",
    "pages/02_Dhaka_Area_Map.py",
    "pages/03_Uninformed_Search.py",
    "pages/04_Informed_Search.py",
    "pages/05_TSP_GA.py",
    "pages/06_CSP.py",
    "pages/07_First_Order_Logic.py",
    "pages/08_Expert_System.py",
    "pages/09_Uncertainty.py",
    "pages/10_Fuzzy_Logic.py",
    "pages/11_Machine_Learning.py",
    "pages/12_Game_Search.py",
    "pages/13_Day_and_Learning.py",
    "pages/14_Manager_Chat.py",
    "pages/15_Algorithm_Comparison.py",
]

CLICK_LABELS = {
    "Load demo example",
    "Load demo example / new game",
    "Load impossible example",
    "Run agent",
    "Play",
    "Step",
    "Compare every pair",
    "Reset history",
}


def _ok(at: AppTest) -> None:
    assert not at.exception, at.exception


def _wanted(label: str) -> bool:
    return label in CLICK_LABELS or label.startswith("Load demo")


def _click_main(at: AppTest) -> None:
    # Click by position so two buttons with the same label (two Play controls)
    # are both pressed. A rerun keeps the same button order.
    index = 0
    while True:
        buttons = [button for button in list(at.button) if _wanted(button.label or "")]
        if index >= len(buttons):
            break
        buttons[index].click()
        at.run(timeout=180)
        _ok(at)
        index += 1
    for download in list(at.download_button):
        download.click()
        at.run()
        _ok(at)


def test_home_and_every_module_page():
    at = AppTest.from_file(str(ROOT / "app" / "Home.py"), default_timeout=180)
    at.run()
    _ok(at)
    assert any(title.value == "Agent Run" for title in at.title) or at.header or at.title
    _click_main(at)
    for page in PAGES:
        at.switch_page(page).run()
        _ok(at)
        _click_main(at)
