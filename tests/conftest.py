"""Pytest configuration and fixtures."""

import sys
from pathlib import Path
import pytest

# Add src to path
src_path = Path(__file__).parent.parent / 'src'
sys.path.insert(0, str(src_path))

from PyQt6.QtWidgets import QApplication


@pytest.fixture(scope='session')
def qapp():
    """Create a QApplication for the test session."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app
    # Don't quit the app - let pytest-qt handle it


@pytest.fixture
def network_model():
    """Create a fresh NetworkModel instance."""
    from src.models.network import NetworkModel
    return NetworkModel()


@pytest.fixture
def ieee14_network():
    """Create a NetworkModel with IEEE 14-bus loaded."""
    from src.models.network import NetworkModel
    model = NetworkModel()
    model.load_ieee14()
    return model


@pytest.fixture
def main_window(qapp):
    """Create a MainWindow instance."""
    from src.views.main_window import MainWindow
    window = MainWindow()
    yield window
    window.close()
