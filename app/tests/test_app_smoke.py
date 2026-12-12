"""Every app page must load without an error, using only the saved files.

Runs each page script headlessly with Streamlit's test harness. A teammate's new page is
covered automatically as long as it is listed in app/Home.py.
"""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parent.parent
PAGE_FILES = sorted(p.name for p in (APP / "pages").glob("*.py"))


def test_every_page_is_in_the_sidebar():
    home = (APP / "Home.py").read_text()
    for name in PAGE_FILES:
        assert f'"{name}"' in home, f"{name} exists but is not listed in app/Home.py PAGES"


@pytest.mark.parametrize("name", PAGE_FILES)
def test_page_compiles(name):
    """AppTest reports nothing when a page has a syntax error, so compile every page explicitly."""
    path = APP / "pages" / name
    compile(path.read_text(encoding="utf-8"), str(path), "exec")


@pytest.mark.parametrize("name", PAGE_FILES)
def test_page_runs_without_error(name):
    at = AppTest.from_file(str(APP / "pages" / name), default_timeout=120)
    at.run()
    assert not at.exception, f"{name} raised: {[e.message for e in at.exception]}"
    assert len(at.title) >= 1, f"{name} drew no title, so it probably did not run"


def test_home_router_runs():
    at = AppTest.from_file(str(APP / "Home.py"), default_timeout=120)
    at.run()
    assert not at.exception


def test_deployment_entry_point_runs():
    """streamlit_app.py (repo root) is what Streamlit Cloud and Docker start."""
    at = AppTest.from_file(str(APP.parent / "streamlit_app.py"), default_timeout=120)
    at.run()
    assert not at.exception
