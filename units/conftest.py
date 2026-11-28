"""The add-on's checks are collected only where its packages are installed.

A plain `python -m pytest` in the main project's environment then still counts only the main project's tests.
In the add-on's own environment: python -m pytest units/tests -q
"""
import importlib.util

NEEDED = ("lightgbm", "mlforecast", "pymc", "nutpie")
MISSING = [name for name in NEEDED if importlib.util.find_spec(name) is None]
collect_ignore = ["tests"] if MISSING else []


def pytest_report_header(config):
    if MISSING:
        return (f"many-units add-on: {', '.join(MISSING)} not installed here, so its checks are not collected. "
                "They run in the add-on's own environment, units/.venv.")
    return None
