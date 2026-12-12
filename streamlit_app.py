"""Deployment entry point (Streamlit Community Cloud, Docker, Cloud Run).

    streamlit run streamlit_app.py

It simply runs app/Home.py, which holds the sidebar page list. Starting from the repo root
matters: Streamlit puts this folder on the import path (so `import common`, `import app` work),
and because there is no `pages/` folder next to this file, Streamlit never falls back to its
older automatic page mode. That fallback broke a page opened by direct link before the home page.
"""
import runpy
from pathlib import Path

runpy.run_path(str(Path(__file__).resolve().parent / "app" / "Home.py"), run_name="__main__")
