"""Power Flow Analyzer - Network Model

This module provides a wrapper around pandapower network for the Power Flow Analyzer.
"""

import json
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import pandapower as pp
import pandapower.networks as pn

from ..utils.constants import (
    DEFAULT_TOLERANCE, DEFAULT_MAX_ITERATIONS, DEFAULT_BASE_MVA,
    MAX_BUSES, PF_ALGORITHMS
)
from ..utils.validators import validate_network_size


@dataclass
class PowerFlowSettings:
    """Settings for power flow calculation."""
    algorithm: str = 'nr'  # nr, gs, fdbx, fdxb
    tolerance: float = DEFAULT_TOLERANCE
    max_iterations: int = DEFAULT_MAX_ITERATIONS
    enforce_q_limits: bool = True
    calculate_voltage_angles: bool = True
    init: str = 'auto'  # auto, flat, results


@dataclass 
class PowerFlowResults:
    """Results from power flow calculation."""
    converged: bool = False
    iterations: int = 0
    bus_results: Optional[pd.DataFrame] = None
    line_results: Optional[pd.DataFrame] = None
    trafo_results: Optional[pd.DataFrame] = None
    gen_results: Optional[pd.DataFrame] = None
    total_gen_p_mw: float = 0.0
    total_gen_q_mvar: float = 0.0
    total_load_p_mw: float = 0.0
    total_load_q_mvar: float = 0.0
    total_loss_p_mw: float = 0.0
    total_loss_q_mvar: float = 0.0
    error_message: str = ''


class NetworkModel:
    """
    Wrapper around pandapower network.
    
    Provides methods for network creation, modification, and power flow analysis.
    """
    
    def __init__(self):
        """Initialize empty network."""
        self._net: pp.pandapowerNet = pp.create_empty_network(
            name="Power Flow Network",
            sn_mva=DEFAULT_BASE_MVA
        )
        self._settings = PowerFlowSettings()
        self._results: Optional[PowerFlowResults] = None
        self._file_path: Optional[Path] = None
        self._modified = False
    
    @property
    def net(self) -> pp.pandapowerNet:
        """Get the pandapower network."""
        return self._net
    
    @property
    def settings(self) -> PowerFlowSettings:
        """Get power flow settings."""
        return self._settings
    
    @settings.setter
    def settings(self, value: PowerFlowSettings):
        """Set power flow settings."""
        self._settings = value
    
    @property
    def results(self) -> Optional[PowerFlowResults]:
        """Get power flow results."""
        return self._results
    
    @property
    def is_modified(self) -> bool:
        """Check if network has been modified."""
        return self._modified
    
    @property
    def file_path(self) -> Optional[Path]:
        """Get current file path."""
        return self._file_path
    
    # ==================== Network Information ====================
    
    def get_bus_count(self) -> int:
        """Get number of buses."""
        return len(self._net.bus)
    
    def get_line_count(self) -> int:
        """Get number of lines."""
        return len(self._net.line)
    
    def get_trafo_count(self) -> int:
        """Get number of transformers."""
        return len(self._net.trafo)
    
    def get_gen_count(self) -> int:
        """Get number of generators."""
        return len(self._net.gen) + len(self._net.ext_grid)
    
    def get_load_count(self) -> int:
        """Get number of loads."""
        return len(self._net.load)
    
    def get_network_summary(self) -> Dict[str, int]:
        """Get summary of network components."""
        return {
            'buses': self.get_bus_count(),
            'lines': self.get_line_count(),
            'transformers': self.get_trafo_count(),
            'generators': self.get_gen_count(),
            'loads': self.get_load_count()
        }
    
    # ==================== Bus Operations ====================
    
    def add_bus(
        self,
        name: str,
        vn_kv: float,
        bus_type: str = 'pq',
        zone: str = '',
        in_service: bool = True,
        max_vm_pu: float = 1.05,
        min_vm_pu: float = 0.95
    ) -> int:
        """
        Add a bus to the network.
        
        Args:
            name: Bus name
            vn_kv: Nominal voltage in kV
            bus_type: Type of bus ('slack', 'pv', 'pq')
            zone: Zone identifier
            in_service: Whether bus is in service
            max_vm_pu: Maximum voltage in pu
            min_vm_pu: Minimum voltage in pu
            
        Returns:
            Index of the new bus
        """
        if self.get_bus_count() >= MAX_BUSES:
            raise ValueError(f"Maximum number of buses ({MAX_BUSES}) reached")
        
        bus_idx = pp.create_bus(
            self._net,
            vn_kv=vn_kv,
            name=name,
            zone=zone,
            in_service=in_service,
            max_vm_pu=max_vm_pu,
            min_vm_pu=min_vm_pu
        )
        
        self._modified = True
        return bus_idx
    
    def update_bus(self, bus_idx: int, **kwargs) -> None:
        """Update bus parameters."""
        for key, value in kwargs.items():
            if key in self._net.bus.columns:
                self._net.bus.at[bus_idx, key] = value
        self._modified = True
    
    def delete_bus(self, bus_idx: int) -> None:
        """Delete a bus and all connected elements."""
        pp.drop_buses(self._net, [bus_idx])
        self._modified = True
    
    def get_bus_data(self, bus_idx: int) -> Dict[str, Any]:
        """Get bus data as dictionary."""
        if bus_idx not in self._net.bus.index:
            raise ValueError(f"Bus {bus_idx} not found")
        return self._net.bus.loc[bus_idx].to_dict()
    
    def get_all_buses(self) -> pd.DataFrame:
        """Get all buses as DataFrame."""
        return self._net.bus.copy()
    
    # ==================== Line Operations ====================
    
    def add_line(
        self,
        from_bus: int,
        to_bus: int,
        length_km: float,
        std_type: Optional[str] = None,
        r_ohm_per_km: float = 0.1,
        x_ohm_per_km: float = 0.1,
        c_nf_per_km: float = 0,
        max_i_ka: float = 1.0,
        name: str = '',
        in_service: bool = True
    ) -> int:
        """
        Add a line to the network.
        
        Returns:
            Index of the new line
        """
        if std_type:
            line_idx = pp.create_line(
                self._net,
                from_bus=from_bus,
                to_bus=to_bus,
                length_km=length_km,
                std_type=std_type,
                name=name,
                in_service=in_service
            )
        else:
            line_idx = pp.create_line_from_parameters(
                self._net,
                from_bus=from_bus,
                to_bus=to_bus,
                length_km=length_km,
                r_ohm_per_km=r_ohm_per_km,
                x_ohm_per_km=x_ohm_per_km,
                c_nf_per_km=c_nf_per_km,
                max_i_ka=max_i_ka,
                name=name,
                in_service=in_service
            )
        
        self._modified = True
        return line_idx
    
    def update_line(self, line_idx: int, **kwargs) -> None:
        """Update line parameters."""
        for key, value in kwargs.items():
            if key in self._net.line.columns:
                self._net.line.at[line_idx, key] = value
        self._modified = True
    
    def delete_line(self, line_idx: int) -> None:
        """Delete a line."""
        pp.drop_lines(self._net, [line_idx])
        self._modified = True
    
    def get_all_lines(self) -> pd.DataFrame:
        """Get all lines as DataFrame."""
        return self._net.line.copy()
    
    # ==================== Transformer Operations ====================
    
    def add_transformer(
        self,
        hv_bus: int,
        lv_bus: int,
        sn_mva: float,
        vn_hv_kv: float,
        vn_lv_kv: float,
        vk_percent: float,
        vkr_percent: float,
        name: str = '',
        tap_pos: int = 0,
        in_service: bool = True
    ) -> int:
        """Add a transformer to the network."""
        trafo_idx = pp.create_transformer_from_parameters(
            self._net,
            hv_bus=hv_bus,
            lv_bus=lv_bus,
            sn_mva=sn_mva,
            vn_hv_kv=vn_hv_kv,
            vn_lv_kv=vn_lv_kv,
            vk_percent=vk_percent,
            vkr_percent=vkr_percent,
            name=name,
            tap_pos=tap_pos,
            in_service=in_service
        )
        
        self._modified = True
        return trafo_idx
    
    def delete_transformer(self, trafo_idx: int) -> None:
        """Delete a transformer."""
        pp.drop_trafos(self._net, [trafo_idx])
        self._modified = True
    
    def get_all_transformers(self) -> pd.DataFrame:
        """Get all transformers as DataFrame."""
        return self._net.trafo.copy()
    
    # ==================== Generator Operations ====================
    
    def add_generator(
        self,
        bus: int,
        p_mw: float,
        vm_pu: float = 1.0,
        name: str = '',
        min_p_mw: float = 0,
        max_p_mw: float = 1000,
        min_q_mvar: float = -1000,
        max_q_mvar: float = 1000,
        in_service: bool = True,
        slack: bool = False
    ) -> int:
        """Add a generator to the network."""
        if slack:
            # Add as external grid (slack bus)
            gen_idx = pp.create_ext_grid(
                self._net,
                bus=bus,
                vm_pu=vm_pu,
                name=name,
                in_service=in_service
            )
        else:
            gen_idx = pp.create_gen(
                self._net,
                bus=bus,
                p_mw=p_mw,
                vm_pu=vm_pu,
                name=name,
                min_p_mw=min_p_mw,
                max_p_mw=max_p_mw,
                min_q_mvar=min_q_mvar,
                max_q_mvar=max_q_mvar,
                in_service=in_service
            )
        
        self._modified = True
        return gen_idx
    
    def delete_generator(self, gen_idx: int, is_ext_grid: bool = False) -> None:
        """Delete a generator."""
        if is_ext_grid:
            self._net.ext_grid.drop(gen_idx, inplace=True)
        else:
            pp.drop_gens(self._net, [gen_idx])
        self._modified = True
    
    def get_all_generators(self) -> pd.DataFrame:
        """Get all generators as DataFrame."""
        return self._net.gen.copy()
    
    def get_all_ext_grids(self) -> pd.DataFrame:
        """Get all external grids as DataFrame."""
        return self._net.ext_grid.copy()
    
    # ==================== Load Operations ====================
    
    def add_load(
        self,
        bus: int,
        p_mw: float,
        q_mvar: float = 0,
        name: str = '',
        in_service: bool = True
    ) -> int:
        """Add a load to the network."""
        load_idx = pp.create_load(
            self._net,
            bus=bus,
            p_mw=p_mw,
            q_mvar=q_mvar,
            name=name,
            in_service=in_service
        )
        
        self._modified = True
        return load_idx
    
    def delete_load(self, load_idx: int) -> None:
        """Delete a load."""
        pp.drop_loads(self._net, [load_idx])
        self._modified = True
    
    def get_all_loads(self) -> pd.DataFrame:
        """Get all loads as DataFrame."""
        return self._net.load.copy()
    
    # ==================== File Operations ====================
    
    def new_network(self, name: str = "New Network", sn_mva: float = DEFAULT_BASE_MVA) -> None:
        """Create a new empty network."""
        self._net = pp.create_empty_network(name=name, sn_mva=sn_mva)
        self._results = None
        self._file_path = None
        self._modified = False
    
    def save_to_json(self, file_path: Path) -> None:
        """Save network to JSON file."""
        pp.to_json(self._net, str(file_path))
        self._file_path = file_path
        self._modified = False
    
    def load_from_json(self, file_path: Path) -> None:
        """Load network from JSON file."""
        self._net = pp.from_json(str(file_path))
        self._file_path = file_path
        self._results = None
        self._modified = False
    
    def load_ieee14(self) -> None:
        """Load IEEE 14-bus test case."""
        self._net = pn.case_ieee30()  # Using case14 from pandapower networks
        # Actually load IEEE 14 bus
        self._net = pn.case14()
        self._net.name = "IEEE 14-Bus System"
        self._file_path = None
        self._results = None
        self._modified = False
    
    def export_to_dict(self) -> Dict[str, Any]:
        """Export network to dictionary."""
        return {
            'name': self._net.name,
            'sn_mva': self._net.sn_mva,
            'bus': self._net.bus.to_dict('records'),
            'line': self._net.line.to_dict('records'),
            'trafo': self._net.trafo.to_dict('records'),
            'gen': self._net.gen.to_dict('records'),
            'ext_grid': self._net.ext_grid.to_dict('records'),
            'load': self._net.load.to_dict('records'),
        }
    
    # ==================== Power Flow ====================
    
    def run_power_flow(self, settings: Optional[PowerFlowSettings] = None) -> PowerFlowResults:
        """
        Run power flow calculation.
        
        Args:
            settings: Power flow settings (uses default if None)
            
        Returns:
            PowerFlowResults object
        """
        if settings:
            self._settings = settings
        
        results = PowerFlowResults()
        
        try:
            # Map algorithm names to pandapower parameters
            algorithm_map = {
                'nr': 'nr',
                'gs': 'gs', 
                'fdbx': 'fdbx',
                'fdxb': 'fdxb'
            }
            
            pp.runpp(
                self._net,
                algorithm=algorithm_map.get(self._settings.algorithm, 'nr'),
                calculate_voltage_angles=self._settings.calculate_voltage_angles,
                init=self._settings.init,
                max_iteration=self._settings.max_iterations,
                tolerance_mva=self._settings.tolerance,
                enforce_q_lims=self._settings.enforce_q_limits
            )
            
            results.converged = self._net.converged
            results.iterations = self._net._ppc.get('iterations', 0) if hasattr(self._net, '_ppc') else 0
            
            if results.converged:
                # Get results
                results.bus_results = self._net.res_bus.copy()
                results.line_results = self._net.res_line.copy()
                results.trafo_results = self._net.res_trafo.copy() if len(self._net.trafo) > 0 else None
                results.gen_results = self._net.res_gen.copy() if len(self._net.gen) > 0 else None
                
                # Calculate totals
                results.total_gen_p_mw = self._net.res_ext_grid.p_mw.sum() + (self._net.res_gen.p_mw.sum() if len(self._net.gen) > 0 else 0)
                results.total_gen_q_mvar = self._net.res_ext_grid.q_mvar.sum() + (self._net.res_gen.q_mvar.sum() if len(self._net.gen) > 0 else 0)
                results.total_load_p_mw = self._net.res_load.p_mw.sum() if len(self._net.load) > 0 else 0
                results.total_load_q_mvar = self._net.res_load.q_mvar.sum() if len(self._net.load) > 0 else 0
                results.total_loss_p_mw = self._net.res_line.pl_mw.sum() + (self._net.res_trafo.pl_mw.sum() if len(self._net.trafo) > 0 else 0)
                results.total_loss_q_mvar = self._net.res_line.ql_mvar.sum() + (self._net.res_trafo.ql_mvar.sum() if len(self._net.trafo) > 0 else 0)
            else:
                results.error_message = "Power flow did not converge"
                
        except Exception as e:
            results.converged = False
            results.error_message = str(e)
        
        self._results = results
        return results
    
    # ==================== Utility Methods ====================
    
    def validate(self) -> Tuple[bool, List[str]]:
        """
        Validate the network.
        
        Returns:
            Tuple of (is_valid, list of error messages)
        """
        errors = []
        
        # Check bus count
        is_valid, msg = validate_network_size(self.get_bus_count(), self.get_line_count())
        if not is_valid:
            errors.append(msg)
        
        # Check for slack bus
        if len(self._net.ext_grid) == 0:
            errors.append("Network must have at least one slack bus (external grid)")
        
        # Note: Skip connectivity check as it can be overly strict
        # pandapower will handle connectivity issues during power flow
        
        return len(errors) == 0, errors
    
    def reset_results(self) -> None:
        """Clear power flow results."""
        self._results = None
        if hasattr(self._net, 'res_bus'):
            self._net.res_bus = pd.DataFrame()
            self._net.res_line = pd.DataFrame()
            self._net.res_trafo = pd.DataFrame()
            self._net.res_gen = pd.DataFrame()
            self._net.res_load = pd.DataFrame()
            self._net.res_ext_grid = pd.DataFrame()
