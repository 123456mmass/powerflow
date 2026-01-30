"""Power Flow Analyzer - Helper Functions"""

import os
from pathlib import Path


def get_app_dir() -> Path:
    """Get the application root directory."""
    return Path(__file__).parent.parent.parent


def get_assets_dir() -> Path:
    """Get the assets directory."""
    return get_app_dir() / 'assets'


def get_styles_dir() -> Path:
    """Get the styles directory."""
    return get_assets_dir() / 'styles'


def get_examples_dir() -> Path:
    """Get the examples directory."""
    return get_app_dir() / 'examples'


def load_stylesheet(filename: str = 'dark_theme.qss') -> str:
    """Load a QSS stylesheet from the styles directory."""
    style_path = get_styles_dir() / filename
    if style_path.exists():
        with open(style_path, 'r', encoding='utf-8') as f:
            return f.read()
    return ''


def format_power(value: float, unit: str = 'MW') -> str:
    """Format power value with unit."""
    if abs(value) >= 1000:
        return f"{value/1000:.2f} G{unit[0]}{unit[1]}"
    elif abs(value) >= 1:
        return f"{value:.2f} {unit}"
    else:
        return f"{value*1000:.2f} k{unit[0]}{unit[1]}"


def format_voltage(value: float, in_pu: bool = True) -> str:
    """Format voltage value."""
    if in_pu:
        return f"{value:.4f} pu"
    else:
        return f"{value:.2f} kV"


def format_angle(value: float) -> str:
    """Format angle in degrees."""
    return f"{value:.2f}°"


def format_percent(value: float) -> str:
    """Format percentage value."""
    return f"{value:.1f}%"


def validate_bus_name(name: str) -> bool:
    """Validate bus name."""
    if not name or len(name) > 50:
        return False
    return True


def validate_positive(value: float) -> bool:
    """Validate that value is positive."""
    return value > 0


def validate_non_negative(value: float) -> bool:
    """Validate that value is non-negative."""
    return value >= 0


def validate_voltage_pu(value: float) -> bool:
    """Validate voltage in per-unit."""
    return 0.5 <= value <= 1.5


def validate_angle(value: float) -> bool:
    """Validate angle in degrees."""
    return -180 <= value <= 180


def clamp(value: float, min_val: float, max_val: float) -> float:
    """Clamp value between min and max."""
    return max(min_val, min(max_val, value))
