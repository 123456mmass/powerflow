"""Power Flow Analyzer - Constants and Configuration"""

# Application Info
APP_NAME = "Power Flow Analyzer"
APP_VERSION = "1.0.0"
APP_AUTHOR = "PowerFlow Team"

# Network Limits
MAX_BUSES = 100
MAX_LINES = 200
MAX_TRANSFORMERS = 50
MAX_GENERATORS = 50
MAX_LOADS = 100

# Power Flow Settings
DEFAULT_TOLERANCE = 1e-6
DEFAULT_MAX_ITERATIONS = 50
DEFAULT_BASE_MVA = 100.0

# Bus Types
BUS_TYPES = {
    'slack': 'Slack (Reference)',
    'pv': 'PV (Generator)',
    'pq': 'PQ (Load)'
}

# Power Flow Algorithms
PF_ALGORITHMS = {
    'nr': 'Newton-Raphson',
    'gs': 'Gauss-Seidel',
    'fdbx': 'Fast Decoupled (BX)',
    'fdxb': 'Fast Decoupled (XB)'
}

# Fault Types
FAULT_TYPES = {
    '3ph': 'Three-Phase Symmetric',
    'slg': 'Single Line to Ground',
    'll': 'Line to Line',
    'llg': 'Double Line to Ground'
}

# Voltage Limits (pu)
V_MIN_DEFAULT = 0.95
V_MAX_DEFAULT = 1.05

# Colors for visualization
COLORS = {
    'bus_slack': '#f9e2af',      # Yellow
    'bus_pv': '#a6e3a1',         # Green
    'bus_pq': '#89b4fa',         # Blue
    'line_normal': '#cdd6f4',    # White
    'line_overload': '#f38ba8',  # Red
    'line_warning': '#fab387',   # Orange
    'voltage_normal': '#a6e3a1', # Green
    'voltage_low': '#f38ba8',    # Red
    'voltage_high': '#fab387',   # Orange
}

# Loading Thresholds (%)
LOADING_WARNING = 80.0
LOADING_CRITICAL = 100.0

# File Extensions
FILE_EXTENSION = '.pfnet'
JSON_EXTENSION = '.json'

# IEEE 14-bus default file
IEEE14_FILE = 'ieee14bus.json'
