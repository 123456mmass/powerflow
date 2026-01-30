"""Power Flow Analyzer - Power Flow Controller

Handles power flow calculations using various algorithms.
"""

from typing import Optional, Dict, Any, Tuple
import pandas as pd
import numpy as np
import pandapower as pp

from ..models.network import NetworkModel, PowerFlowSettings, PowerFlowResults
from ..utils.constants import PF_ALGORITHMS, DEFAULT_TOLERANCE, DEFAULT_MAX_ITERATIONS


class PowerFlowController:
    """
    Controller for power flow analysis.
    
    Wraps pandapower power flow functions with additional features.
    """
    
    def __init__(self, network: NetworkModel):
        """
        Initialize the power flow controller.
        
        Args:
            network: The NetworkModel instance to analyze
        """
        self._network = network
        self._last_settings: Optional[PowerFlowSettings] = None
        self._convergence_history: list = []
    
    @property
    def network(self) -> NetworkModel:
        """Get the associated network model."""
        return self._network
    
    @property
    def last_settings(self) -> Optional[PowerFlowSettings]:
        """Get the last power flow settings used."""
        return self._last_settings
    
    @property
    def convergence_history(self) -> list:
        """Get convergence history from last run."""
        return self._convergence_history
    
    def run(self, settings: Optional[PowerFlowSettings] = None) -> PowerFlowResults:
        """
        Run power flow calculation.
        
        Args:
            settings: Power flow settings. Uses defaults if None.
            
        Returns:
            PowerFlowResults object with calculation results
        """
        if settings is None:
            settings = PowerFlowSettings()
        
        self._last_settings = settings
        self._convergence_history = []
        
        # Map algorithm to pandapower parameter
        algo_map = {
            'nr': 'nr',      # Newton-Raphson
            'gs': 'gs',      # Gauss-Seidel
            'fdbx': 'fdbx',  # Fast Decoupled BX
            'fdxb': 'fdxb'   # Fast Decoupled XB
        }
        
        pp_algo = algo_map.get(settings.algorithm, 'nr')
        
        try:
            # Run power flow
            pp.runpp(
                self._network.net,
                algorithm=pp_algo,
                calculate_voltage_angles=settings.calculate_voltage_angles,
                init=settings.init,
                max_iteration=settings.max_iterations,
                tolerance_mva=settings.tolerance,
                enforce_q_lims=settings.enforce_q_limits,
                numba=True  # Enable numba acceleration if available
            )
            
            # Extract results
            results = self._extract_results()
            
            # Store convergence info if available
            if hasattr(self._network.net, '_ppc') and 'iterations' in self._network.net._ppc:
                results.iterations = self._network.net._ppc['iterations']
            
            # Update network model results
            self._network._results = results
            
            return results
            
        except pp.LoadflowNotConverged as e:
            results = PowerFlowResults()
            results.converged = False
            results.error_message = f"Load flow did not converge: {str(e)}"
            return results
            
        except Exception as e:
            results = PowerFlowResults()
            results.converged = False
            results.error_message = f"Power flow error: {str(e)}"
            return results
    
    def _extract_results(self) -> PowerFlowResults:
        """Extract results from pandapower network."""
        results = PowerFlowResults()
        net = self._network.net
        
        # Check convergence
        results.converged = net.converged if hasattr(net, 'converged') else False
        
        if not results.converged:
            results.error_message = "Power flow did not converge"
            return results
        
        # Extract bus results
        if hasattr(net, 'res_bus') and len(net.res_bus) > 0:
            results.bus_results = net.res_bus.copy()
        
        # Extract line results
        if hasattr(net, 'res_line') and len(net.res_line) > 0:
            results.line_results = net.res_line.copy()
        
        # Extract transformer results
        if hasattr(net, 'res_trafo') and len(net.res_trafo) > 0:
            results.trafo_results = net.res_trafo.copy()
        
        # Extract generator results
        if hasattr(net, 'res_gen') and len(net.res_gen) > 0:
            results.gen_results = net.res_gen.copy()
        
        # Calculate totals
        # Generation
        gen_p = 0.0
        gen_q = 0.0
        
        if hasattr(net, 'res_ext_grid') and len(net.res_ext_grid) > 0:
            gen_p += net.res_ext_grid['p_mw'].sum()
            gen_q += net.res_ext_grid['q_mvar'].sum()
        
        if hasattr(net, 'res_gen') and len(net.res_gen) > 0:
            gen_p += net.res_gen['p_mw'].sum()
            gen_q += net.res_gen['q_mvar'].sum()
        
        results.total_gen_p_mw = float(gen_p)
        results.total_gen_q_mvar = float(gen_q)
        
        # Load
        if hasattr(net, 'res_load') and len(net.res_load) > 0:
            results.total_load_p_mw = float(net.res_load['p_mw'].sum())
            results.total_load_q_mvar = float(net.res_load['q_mvar'].sum())
        
        # Losses
        line_loss_p = 0.0
        line_loss_q = 0.0
        
        if hasattr(net, 'res_line') and len(net.res_line) > 0:
            line_loss_p = net.res_line['pl_mw'].sum()
            line_loss_q = net.res_line['ql_mvar'].sum()
        
        trafo_loss_p = 0.0
        trafo_loss_q = 0.0
        
        if hasattr(net, 'res_trafo') and len(net.res_trafo) > 0:
            trafo_loss_p = net.res_trafo['pl_mw'].sum()
            trafo_loss_q = net.res_trafo['ql_mvar'].sum()
        
        results.total_loss_p_mw = float(line_loss_p + trafo_loss_p)
        results.total_loss_q_mvar = float(line_loss_q + trafo_loss_q)
        
        return results
    
    def get_bus_loading(self) -> pd.DataFrame:
        """
        Calculate loading percentage for each bus.
        
        Returns:
            DataFrame with bus loading information
        """
        if not self._network.results or not self._network.results.converged:
            return pd.DataFrame()
        
        net = self._network.net
        buses = net.bus.copy()
        
        # Add voltage results
        if hasattr(net, 'res_bus'):
            buses['vm_pu'] = net.res_bus['vm_pu']
            buses['va_degree'] = net.res_bus['va_degree']
            
            # Calculate voltage deviation from nominal
            buses['v_deviation'] = abs(buses['vm_pu'] - 1.0)
            
            # Calculate loading based on voltage limits
            v_max = buses['max_vm_pu']
            v_min = buses['min_vm_pu']
            v_actual = buses['vm_pu']
            
            # Loading is percentage of voltage range used
            v_range = v_max - v_min
            buses['v_loading_pct'] = ((v_actual - v_min) / v_range * 100).clip(0, 100)
        
        return buses
    
    def get_line_loading(self) -> pd.DataFrame:
        """
        Get line loading information.
        
        Returns:
            DataFrame with line loading percentages
        """
        if not self._network.results or not self._network.results.converged:
            return pd.DataFrame()
        
        net = self._network.net
        
        if not hasattr(net, 'res_line') or len(net.res_line) == 0:
            return pd.DataFrame()
        
        lines = net.line.copy()
        lines['loading_percent'] = net.res_line['loading_percent']
        lines['p_from_mw'] = net.res_line['p_from_mw']
        lines['q_from_mvar'] = net.res_line['q_from_mvar']
        lines['pl_mw'] = net.res_line['pl_mw']
        
        return lines
    
    def get_worst_violations(self, n: int = 5) -> Dict[str, Any]:
        """
        Get the worst violations in the network.
        
        Args:
            n: Number of worst violations to return
            
        Returns:
            Dictionary with worst violations
        """
        if not self._network.results or not self._network.results.converged:
            return {}
        
        violations = {
            'overvoltage_buses': [],
            'undervoltage_buses': [],
            'overloaded_lines': [],
            'overloaded_trafos': []
        }
        
        net = self._network.net
        
        # Voltage violations
        if hasattr(net, 'res_bus'):
            buses = net.bus.copy()
            res_buses = net.res_bus.copy()
            
            for idx in buses.index:
                v_actual = res_buses.loc[idx, 'vm_pu']
                v_max = buses.loc[idx, 'max_vm_pu']
                v_min = buses.loc[idx, 'min_vm_pu']
                
                if v_actual > v_max:
                    violations['overvoltage_buses'].append({
                        'bus': idx,
                        'v_actual': v_actual,
                        'v_limit': v_max,
                        'violation': v_actual - v_max
                    })
                elif v_actual < v_min:
                    violations['undervoltage_buses'].append({
                        'bus': idx,
                        'v_actual': v_actual,
                        'v_limit': v_min,
                        'violation': v_min - v_actual
                    })
        
        # Line overloads
        if hasattr(net, 'res_line'):
            lines = net.line.copy()
            res_lines = net.res_line.copy()
            
            for idx in lines.index:
                loading = res_lines.loc[idx, 'loading_percent']
                if loading > 100:
                    violations['overloaded_lines'].append({
                        'line': idx,
                        'from_bus': lines.loc[idx, 'from_bus'],
                        'to_bus': lines.loc[idx, 'to_bus'],
                        'loading_percent': loading,
                        'excess': loading - 100
                    })
        
        # Transformer overloads
        if hasattr(net, 'res_trafo'):
            trafos = net.trafo.copy()
            res_trafos = net.res_trafo.copy()
            
            for idx in trafos.index:
                loading = res_trafos.loc[idx, 'loading_percent']
                if loading > 100:
                    violations['overloaded_trafos'].append({
                        'trafo': idx,
                        'loading_percent': loading,
                        'excess': loading - 100
                    })
        
        # Sort by severity and limit to n
        violations['overvoltage_buses'] = sorted(
            violations['overvoltage_buses'],
            key=lambda x: x['violation'],
            reverse=True
        )[:n]
        
        violations['undervoltage_buses'] = sorted(
            violations['undervoltage_buses'],
            key=lambda x: x['violation'],
            reverse=True
        )[:n]
        
        violations['overloaded_lines'] = sorted(
            violations['overloaded_lines'],
            key=lambda x: x['excess'],
            reverse=True
        )[:n]
        
        violations['overloaded_trafos'] = sorted(
            violations['overloaded_trafos'],
            key=lambda x: x['excess'],
            reverse=True
        )[:n]
        
        return violations
    
    def compare_algorithms(self) -> pd.DataFrame:
        """
        Run all algorithms and compare their performance.
        
        Returns:
            DataFrame comparing algorithm performance
        """
        results = []
        
        for algo_key, algo_name in PF_ALGORITHMS.items():
            settings = PowerFlowSettings(algorithm=algo_key)
            
            import time
            start_time = time.time()
            
            result = self.run(settings)
            
            elapsed_time = time.time() - start_time
            
            results.append({
                'Algorithm': algo_name,
                'Converged': result.converged,
                'Iterations': result.iterations,
                'Time (ms)': round(elapsed_time * 1000, 2),
                'Total Loss (MW)': round(result.total_loss_p_mw, 4) if result.converged else None
            })
        
        return pd.DataFrame(results)
    
    def get_ybus_matrix(self) -> Optional[np.ndarray]:
        """
        Get the Y-bus (admittance) matrix.
        
        Returns:
            Y-bus matrix as numpy array, or None if not available
        """
        try:
            net = self._network.net
            
            # Build Ybus using pandapower
            pp.runpp(net, init='flat', calculate_voltage_angles=True)
            
            if hasattr(net, '_ppc') and 'Ybus' in net._ppc:
                return net._ppc['Ybus'].toarray()
            
            return None
            
        except Exception:
            return None
