"""Power Flow Analyzer - Fault Analysis Controller"""

from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
import pandas as pd
import numpy as np

try:
    import pandapower.shortcircuit as sc
    SC_AVAILABLE = True
except ImportError:
    SC_AVAILABLE = False

import pandapower as pp

from ..models.network import NetworkModel
from ..utils.constants import FAULT_TYPES


@dataclass
class FaultResults:
    """Results from fault analysis."""
    success: bool = False
    fault_type: str = ''
    fault_bus: int = 0
    ikss_ka: float = 0.0      # Initial short-circuit current
    ip_ka: float = 0.0         # Peak short-circuit current
    skss_mva: float = 0.0      # Short-circuit power
    bus_results: Optional[pd.DataFrame] = None
    line_results: Optional[pd.DataFrame] = None
    contributions: Optional[pd.DataFrame] = None
    error_message: str = ''


class FaultAnalysisController:
    """
    Controller for short-circuit/fault analysis.
    
    Uses pandapower.shortcircuit for calculations.
    """
    
    def __init__(self, network: NetworkModel):
        self._network = network
        self._results: Dict[int, FaultResults] = {}
    
    @property
    def is_available(self) -> bool:
        """Check if short-circuit module is available."""
        return SC_AVAILABLE
    
    def run_3ph_fault(self, bus: int) -> FaultResults:
        """
        Run three-phase symmetric fault analysis.
        
        Args:
            bus: Bus index where fault occurs
            
        Returns:
            FaultResults object
        """
        return self._run_fault(bus, fault_type='3ph')
    
    def run_1ph_fault(self, bus: int) -> FaultResults:
        """
        Run single line-to-ground fault analysis.
        
        Args:
            bus: Bus index
            
        Returns:
            FaultResults object
        """
        return self._run_fault(bus, fault_type='1ph')
    
    def run_2ph_fault(self, bus: int) -> FaultResults:
        """
        Run line-to-line fault analysis.
        
        Args:
            bus: Bus index
            
        Returns:
            FaultResults object
        """
        return self._run_fault(bus, fault_type='2ph')
    
    def _run_fault(self, bus: int, fault_type: str = '3ph') -> FaultResults:
        """
        Run fault analysis.
        
        Args:
            bus: Bus index
            fault_type: '3ph', '1ph', '2ph'
            
        Returns:
            FaultResults object
        """
        results = FaultResults()
        results.fault_bus = bus
        results.fault_type = fault_type
        
        if not SC_AVAILABLE:
            results.error_message = "Short-circuit module not available"
            return results
        
        net = self._network.net
        
        # Check if bus exists
        if bus not in net.bus.index:
            results.error_message = f"Bus {bus} not found"
            return results
        
        try:
            # Create a copy to avoid modifying original
            net_copy = net.deepcopy()
            
            # Run short-circuit calculation
            if fault_type == '3ph':
                sc.calc_sc(net_copy, bus=bus, fault='3ph')
            elif fault_type == '1ph':
                sc.calc_sc(net_copy, bus=bus, fault='1ph')
            elif fault_type == '2ph':
                sc.calc_sc(net_copy, bus=bus, fault='2ph')
            else:
                results.error_message = f"Unknown fault type: {fault_type}"
                return results
            
            # Extract results
            if hasattr(net_copy, 'res_bus_sc'):
                results.bus_results = net_copy.res_bus_sc.copy()
                
                if bus in net_copy.res_bus_sc.index:
                    bus_result = net_copy.res_bus_sc.loc[bus]
                    results.ikss_ka = float(bus_result.get('ikss_ka', 0))
                    results.ip_ka = float(bus_result.get('ip_ka', 0))
                    results.skss_mva = float(bus_result.get('skss_mw', 0))
            
            if hasattr(net_copy, 'res_line_sc'):
                results.line_results = net_copy.res_line_sc.copy()
            
            results.success = True
            
        except Exception as e:
            results.error_message = str(e)
        
        # Store results
        self._results[bus] = results
        
        return results
    
    def run_all_buses(self, fault_type: str = '3ph') -> pd.DataFrame:
        """
        Run fault analysis at all buses.
        
        Args:
            fault_type: Type of fault
            
        Returns:
            DataFrame with fault currents at each bus
        """
        if not SC_AVAILABLE:
            return pd.DataFrame()
        
        net = self._network.net
        
        try:
            net_copy = net.deepcopy()
            
            if fault_type == '3ph':
                sc.calc_sc(net_copy, fault='3ph')
            elif fault_type == '1ph':
                sc.calc_sc(net_copy, fault='1ph')
            else:
                sc.calc_sc(net_copy, fault='3ph')
            
            if hasattr(net_copy, 'res_bus_sc'):
                return net_copy.res_bus_sc.copy()
            
        except Exception as e:
            print(f"Fault analysis error: {e}")
        
        return pd.DataFrame()
    
    def get_max_fault_current(self) -> Dict[str, float]:
        """
        Get maximum fault current in the network.
        
        Returns:
            Dictionary with max fault current info
        """
        all_results = self.run_all_buses('3ph')
        
        if all_results.empty:
            return {'bus': -1, 'ikss_ka': 0, 'skss_mva': 0}
        
        max_idx = all_results['ikss_ka'].idxmax()
        
        return {
            'bus': int(max_idx),
            'ikss_ka': float(all_results.loc[max_idx, 'ikss_ka']),
            'skss_mva': float(all_results.loc[max_idx, 'skss_mw']) if 'skss_mw' in all_results else 0
        }
    
    def get_results(self, bus: int) -> Optional[FaultResults]:
        """Get stored results for a specific bus."""
        return self._results.get(bus)
    
    def clear_results(self):
        """Clear all stored results."""
        self._results.clear()
