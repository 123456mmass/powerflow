"""Phase 1 Tests - Core Setup"""

import sys
from pathlib import Path
import pytest

# Add src to path
src_path = Path(__file__).parent.parent / 'src'
sys.path.insert(0, str(src_path))


class TestAppSetup:
    """Test application setup and initialization."""
    
    def test_app_imports(self):
        """Test that all main modules can be imported."""
        from src.models.network import NetworkModel, PowerFlowSettings, PowerFlowResults
        from src.utils.constants import APP_NAME, APP_VERSION
        from src.utils.helpers import load_stylesheet
        
        assert APP_NAME == "Power Flow Analyzer"
        assert APP_VERSION is not None
    
    def test_network_model_init(self, network_model):
        """Test NetworkModel initialization."""
        assert network_model is not None
        assert network_model.net is not None
        assert network_model.get_bus_count() == 0
        assert network_model.get_line_count() == 0
    
    def test_network_model_empty_summary(self, network_model):
        """Test network summary for empty network."""
        summary = network_model.get_network_summary()
        
        assert summary['buses'] == 0
        assert summary['lines'] == 0
        assert summary['transformers'] == 0
        assert summary['generators'] == 0
        assert summary['loads'] == 0


class TestIEEE14Bus:
    """Test IEEE 14-bus system loading."""
    
    def test_load_ieee14bus(self, ieee14_network):
        """Test that IEEE 14-bus system loads correctly."""
        assert ieee14_network is not None
        assert ieee14_network.get_bus_count() == 14
    
    def test_ieee14_has_buses(self, ieee14_network):
        """Test IEEE 14-bus has correct number of buses."""
        assert ieee14_network.get_bus_count() == 14
    
    def test_ieee14_has_lines(self, ieee14_network):
        """Test IEEE 14-bus has lines."""
        assert ieee14_network.get_line_count() > 0
    
    def test_ieee14_has_generators(self, ieee14_network):
        """Test IEEE 14-bus has generators."""
        assert ieee14_network.get_gen_count() > 0
    
    def test_ieee14_has_loads(self, ieee14_network):
        """Test IEEE 14-bus has loads."""
        assert ieee14_network.get_load_count() > 0
    
    def test_ieee14_network_name(self, ieee14_network):
        """Test IEEE 14-bus network name."""
        assert "14" in ieee14_network.net.name.lower() or "ieee" in ieee14_network.net.name.lower()


class TestDarkTheme:
    """Test dark theme loading."""
    
    def test_dark_theme_file_exists(self):
        """Test that dark theme QSS file exists."""
        from src.utils.helpers import get_styles_dir
        
        theme_path = get_styles_dir() / 'dark_theme.qss'
        assert theme_path.exists()
    
    def test_load_stylesheet(self):
        """Test loading the stylesheet."""
        from src.utils.helpers import load_stylesheet
        
        stylesheet = load_stylesheet('dark_theme.qss')
        assert stylesheet is not None
        assert len(stylesheet) > 0
        assert 'background-color' in stylesheet
    
    def test_dark_theme_has_colors(self):
        """Test that dark theme has proper color definitions."""
        from src.utils.helpers import load_stylesheet
        
        stylesheet = load_stylesheet('dark_theme.qss')
        
        # Check for dark background colors
        assert '#1e1e2e' in stylesheet or '#181825' in stylesheet
        # Check for accent colors
        assert '#89b4fa' in stylesheet


class TestMainWindow:
    """Test main window creation."""
    
    def test_main_window_created(self, main_window):
        """Test that main window is created successfully."""
        assert main_window is not None
    
    def test_main_window_title(self, main_window):
        """Test main window has correct title."""
        from src.utils.constants import APP_NAME
        
        assert APP_NAME in main_window.windowTitle()
    
    def test_main_window_minimum_size(self, main_window):
        """Test main window has minimum size set."""
        assert main_window.minimumWidth() >= 1200
        assert main_window.minimumHeight() >= 800
    
    def test_main_window_has_menubar(self, main_window):
        """Test main window has menu bar."""
        menubar = main_window.menuBar()
        assert menubar is not None
    
    def test_main_window_has_statusbar(self, main_window):
        """Test main window has status bar."""
        statusbar = main_window.statusBar()
        assert statusbar is not None


class TestConstants:
    """Test constants and configuration."""
    
    def test_app_constants(self):
        """Test application constants."""
        from src.utils.constants import (
            APP_NAME, APP_VERSION, MAX_BUSES, MAX_LINES,
            DEFAULT_TOLERANCE, DEFAULT_MAX_ITERATIONS
        )
        
        assert APP_NAME == "Power Flow Analyzer"
        assert APP_VERSION == "1.0.0"
        assert MAX_BUSES == 100
        assert MAX_LINES == 200
        assert DEFAULT_TOLERANCE == 1e-6
        assert DEFAULT_MAX_ITERATIONS == 50
    
    def test_pf_algorithms(self):
        """Test power flow algorithm definitions."""
        from src.utils.constants import PF_ALGORITHMS
        
        assert 'nr' in PF_ALGORITHMS
        assert 'gs' in PF_ALGORITHMS
        assert 'fdbx' in PF_ALGORITHMS
        assert 'fdxb' in PF_ALGORITHMS
    
    def test_bus_types(self):
        """Test bus type definitions."""
        from src.utils.constants import BUS_TYPES
        
        assert 'slack' in BUS_TYPES
        assert 'pv' in BUS_TYPES
        assert 'pq' in BUS_TYPES


class TestHelpers:
    """Test helper functions."""
    
    def test_format_power(self):
        """Test power formatting."""
        from src.utils.helpers import format_power
        
        assert 'MW' in format_power(100)
        assert 'MW' in format_power(50.5)
    
    def test_format_voltage(self):
        """Test voltage formatting."""
        from src.utils.helpers import format_voltage
        
        result = format_voltage(1.0)
        assert 'pu' in result
        assert '1.0' in result
    
    def test_format_angle(self):
        """Test angle formatting."""
        from src.utils.helpers import format_angle
        
        result = format_angle(45.5)
        assert '°' in result
        assert '45' in result
    
    def test_format_percent(self):
        """Test percentage formatting."""
        from src.utils.helpers import format_percent
        
        result = format_percent(85.5)
        assert '%' in result
        assert '85' in result
    
    def test_clamp(self):
        """Test clamp function."""
        from src.utils.helpers import clamp
        
        assert clamp(5, 0, 10) == 5
        assert clamp(-5, 0, 10) == 0
        assert clamp(15, 0, 10) == 10
    
    def test_validate_voltage_pu(self):
        """Test voltage validation."""
        from src.utils.helpers import validate_voltage_pu
        
        assert validate_voltage_pu(1.0) is True
        assert validate_voltage_pu(0.95) is True
        assert validate_voltage_pu(0.3) is False
        assert validate_voltage_pu(2.0) is False


class TestValidators:
    """Test input validators."""
    
    def test_validate_bus_data(self):
        """Test bus data validation."""
        from src.utils.validators import validate_bus_data
        
        # Valid bus
        is_valid, error = validate_bus_data("Bus 1", "pq", 110.0)
        assert is_valid is True
        assert error is None
        
        # Invalid - empty name
        is_valid, error = validate_bus_data("", "pq", 110.0)
        assert is_valid is False
        assert error is not None
        
        # Invalid - bad bus type
        is_valid, error = validate_bus_data("Bus 1", "invalid", 110.0)
        assert is_valid is False
    
    def test_validate_line_data(self):
        """Test line data validation."""
        from src.utils.validators import validate_line_data
        
        # Valid line
        is_valid, error = validate_line_data(0, 1, 10.0, 0.1, 0.1)
        assert is_valid is True
        
        # Invalid - same bus
        is_valid, error = validate_line_data(0, 0, 10.0, 0.1, 0.1)
        assert is_valid is False
        
        # Invalid - negative length
        is_valid, error = validate_line_data(0, 1, -10.0, 0.1, 0.1)
        assert is_valid is False
    
    def test_validate_network_size(self):
        """Test network size validation."""
        from src.utils.validators import validate_network_size
        
        # Valid
        is_valid, error = validate_network_size(50, 100)
        assert is_valid is True
        
        # Invalid - too many buses
        is_valid, error = validate_network_size(150, 100)
        assert is_valid is False
