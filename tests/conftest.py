import os

import pytest


@pytest.fixture(scope="session")
def app():
    """Keep one GUI-capable Qt application alive across worker and widget tests."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])
