"""Power Flow Analyzer - Input Validators"""

from typing import Tuple, Optional
from .constants import MAX_BUSES, MAX_LINES, V_MIN_DEFAULT, V_MAX_DEFAULT


class ValidationError(Exception):
    """Custom validation error."""
    pass


def validate_bus_data(
    name: str,
    bus_type: str,
    vn_kv: float,
    vm_pu: float = 1.0,
    va_degree: float = 0.0,
    max_vm_pu: float = V_MAX_DEFAULT,
    min_vm_pu: float = V_MIN_DEFAULT
) -> Tuple[bool, Optional[str]]:
    """
    Validate bus input data.
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not name or not name.strip():
        return False, "Bus name cannot be empty"
    
    if len(name) > 50:
        return False, "Bus name too long (max 50 characters)"
    
    if bus_type not in ['slack', 'pv', 'pq']:
        return False, f"Invalid bus type: {bus_type}"
    
    if vn_kv <= 0:
        return False, "Nominal voltage must be positive"
    
    if vm_pu <= 0:
        return False, "Voltage magnitude must be positive"
    
    if not (0.5 <= vm_pu <= 1.5):
        return False, "Voltage magnitude should be between 0.5 and 1.5 pu"
    
    if not (-180 <= va_degree <= 180):
        return False, "Voltage angle should be between -180° and 180°"
    
    if min_vm_pu >= max_vm_pu:
        return False, "Min voltage must be less than max voltage"
    
    return True, None


def validate_line_data(
    from_bus: int,
    to_bus: int,
    length_km: float,
    r_ohm_per_km: float,
    x_ohm_per_km: float,
    c_nf_per_km: float = 0,
    max_i_ka: float = 1.0
) -> Tuple[bool, Optional[str]]:
    """
    Validate line input data.
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    if from_bus < 0 or to_bus < 0:
        return False, "Bus indices must be non-negative"
    
    if from_bus == to_bus:
        return False, "From and To bus cannot be the same"
    
    if length_km <= 0:
        return False, "Line length must be positive"
    
    if r_ohm_per_km < 0:
        return False, "Resistance cannot be negative"
    
    if x_ohm_per_km <= 0:
        return False, "Reactance must be positive"
    
    if c_nf_per_km < 0:
        return False, "Capacitance cannot be negative"
    
    if max_i_ka <= 0:
        return False, "Maximum current must be positive"
    
    return True, None


def validate_transformer_data(
    hv_bus: int,
    lv_bus: int,
    sn_mva: float,
    vn_hv_kv: float,
    vn_lv_kv: float,
    vk_percent: float,
    vkr_percent: float,
    tap_pos: int = 0
) -> Tuple[bool, Optional[str]]:
    """
    Validate transformer input data.
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    if hv_bus < 0 or lv_bus < 0:
        return False, "Bus indices must be non-negative"
    
    if hv_bus == lv_bus:
        return False, "HV and LV bus cannot be the same"
    
    if sn_mva <= 0:
        return False, "Rated power must be positive"
    
    if vn_hv_kv <= 0 or vn_lv_kv <= 0:
        return False, "Nominal voltages must be positive"
    
    if vn_hv_kv <= vn_lv_kv:
        return False, "HV voltage must be greater than LV voltage"
    
    if vk_percent <= 0 or vk_percent > 100:
        return False, "Short-circuit voltage must be between 0 and 100%"
    
    if vkr_percent < 0 or vkr_percent > vk_percent:
        return False, "Resistive component must be between 0 and vk%"
    
    return True, None


def validate_generator_data(
    bus: int,
    p_mw: float,
    vm_pu: float = 1.0,
    min_p_mw: float = 0,
    max_p_mw: float = 1000,
    min_q_mvar: float = -1000,
    max_q_mvar: float = 1000
) -> Tuple[bool, Optional[str]]:
    """
    Validate generator input data.
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    if bus < 0:
        return False, "Bus index must be non-negative"
    
    if min_p_mw > max_p_mw:
        return False, "Min P must be less than or equal to Max P"
    
    if not (min_p_mw <= p_mw <= max_p_mw):
        return False, f"P must be between {min_p_mw} and {max_p_mw} MW"
    
    if min_q_mvar > max_q_mvar:
        return False, "Min Q must be less than or equal to Max Q"
    
    if not (0.5 <= vm_pu <= 1.5):
        return False, "Voltage setpoint should be between 0.5 and 1.5 pu"
    
    return True, None


def validate_load_data(
    bus: int,
    p_mw: float,
    q_mvar: float = 0
) -> Tuple[bool, Optional[str]]:
    """
    Validate load input data.
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    if bus < 0:
        return False, "Bus index must be non-negative"
    
    # P and Q can be negative (for distributed generation or capacitive loads)
    # No strict validation needed
    
    return True, None


def validate_network_size(num_buses: int, num_lines: int) -> Tuple[bool, Optional[str]]:
    """
    Validate network size is within limits.
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    if num_buses > MAX_BUSES:
        return False, f"Maximum {MAX_BUSES} buses allowed"
    
    if num_lines > MAX_LINES:
        return False, f"Maximum {MAX_LINES} lines allowed"
    
    return True, None
