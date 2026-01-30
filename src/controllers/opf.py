"""Power Flow Analyzer - Optimal Power Flow Controller"""

from typing import Optional, Dict, Any
from dataclasses import dataclass
import pandas as pd
import numpy as np
import pandapower as pp

from ..models.network import NetworkModel


@dataclass
class OPFResults:
    """Results from optimal power flow."""
    success: bool = False
    converged: bool = False
    objective_value: float = 0.0
    total_cost: float = 0.0
    bus_results: Optional[pd.DataFrame] = None
    gen_results: Optional[pd.DataFrame] = None
    line_results: Optional[pd.DataFrame] = None
    lmp: Optional[pd.DataFrame] = None  # Locational Marginal Prices
    error_message: str = ''


class OPFController:
    """
    Controller for Optimal Power Flow analysis.
    
    Uses pandapower.runopp for OPF calculations.
    """
    
    def __init__(self, network: NetworkModel):
        self._network = network
        self._last_results: Optional[OPFResults] = None
    
    @property
    def last_results(self) -> Optional[OPFResults]:
        """Get last OPF results."""
        return self._last_results
    
    def setup_costs(
        self,
        gen_costs: Optional[Dict[int, tuple]] = None,
        default_cost: tuple = (0, 1, 0)  # (c0, c1, c2) for c0 + c1*P + c2*P^2
    ):
        """
        Setup generator cost functions.
        
        Args:
            gen_costs: Dict mapping gen index to (c0, c1, c2) coefficients
            default_cost: Default cost coefficients
        """
        net = self._network.net
        
        # Clear existing cost tables
        if 'poly_cost' in net:
            net.poly_cost = net.poly_cost.iloc[0:0]
        
        # Add costs for external grids
        for idx in net.ext_grid.index:
            if gen_costs and idx in gen_costs:
                c0, c1, c2 = gen_costs[idx]
            else:
                c0, c1, c2 = default_cost
            
            pp.create_poly_cost(
                net,
                element=idx,
                et='ext_grid',
                cp1_eur_per_mw=c1,
                cp2_eur_per_mw2=c2,
                cp0_eur=c0
            )
        
        # Add costs for generators
        for idx in net.gen.index:
            if gen_costs and idx in gen_costs:
                c0, c1, c2 = gen_costs[idx]
            else:
                c0, c1, c2 = default_cost
            
            pp.create_poly_cost(
                net,
                element=idx,
                et='gen',
                cp1_eur_per_mw=c1,
                cp2_eur_per_mw2=c2,
                cp0_eur=c0
            )
    
    def run(
        self,
        calculate_voltage_angles: bool = True,
        enforce_q_lims: bool = True
    ) -> OPFResults:
        """
        Run Optimal Power Flow.
        
        Args:
            calculate_voltage_angles: Whether to calculate voltage angles
            enforce_q_lims: Whether to enforce reactive power limits
            
        Returns:
            OPFResults object
        """
        results = OPFResults()
        net = self._network.net
        
        try:
            # Ensure costs are set up
            if 'poly_cost' not in net or len(net.poly_cost) == 0:
                self.setup_costs()
            
            # Run OPF
            pp.runopp(
                net,
                calculate_voltage_angles=calculate_voltage_angles,
                enforce_q_lims=enforce_q_lims
            )
            
            results.converged = net.OPF_converged if hasattr(net, 'OPF_converged') else True
            results.success = results.converged
            
            if results.converged:
                # Extract results
                if hasattr(net, 'res_bus'):
                    results.bus_results = net.res_bus.copy()
                
                if hasattr(net, 'res_gen') and len(net.res_gen) > 0:
                    results.gen_results = net.res_gen.copy()
                
                if hasattr(net, 'res_line'):
                    results.line_results = net.res_line.copy()
                
                # Calculate total cost
                results.total_cost = self._calculate_total_cost()
                results.objective_value = results.total_cost
                
                # Calculate LMPs (simplified)
                results.lmp = self._calculate_lmp()
            else:
                results.error_message = "OPF did not converge"
                
        except Exception as e:
            results.success = False
            results.error_message = str(e)
        
        self._last_results = results
        return results
    
    def _calculate_total_cost(self) -> float:
        """Calculate total generation cost."""
        net = self._network.net
        total_cost = 0.0
        
        if 'poly_cost' not in net:
            return 0.0
        
        # Cost from external grids
        for idx in net.ext_grid.index:
            if hasattr(net, 'res_ext_grid') and idx in net.res_ext_grid.index:
                p = net.res_ext_grid.loc[idx, 'p_mw']
                
                # Find cost function
                cost_rows = net.poly_cost[
                    (net.poly_cost['element'] == idx) & 
                    (net.poly_cost['et'] == 'ext_grid')
                ]
                
                if len(cost_rows) > 0:
                    cost = cost_rows.iloc[0]
                    c0 = cost.get('cp0_eur', 0)
                    c1 = cost.get('cp1_eur_per_mw', 0)
                    c2 = cost.get('cp2_eur_per_mw2', 0)
                    total_cost += c0 + c1 * p + c2 * p * p
        
        # Cost from generators
        for idx in net.gen.index:
            if hasattr(net, 'res_gen') and idx in net.res_gen.index:
                p = net.res_gen.loc[idx, 'p_mw']
                
                cost_rows = net.poly_cost[
                    (net.poly_cost['element'] == idx) & 
                    (net.poly_cost['et'] == 'gen')
                ]
                
                if len(cost_rows) > 0:
                    cost = cost_rows.iloc[0]
                    c0 = cost.get('cp0_eur', 0)
                    c1 = cost.get('cp1_eur_per_mw', 0)
                    c2 = cost.get('cp2_eur_per_mw2', 0)
                    total_cost += c0 + c1 * p + c2 * p * p
        
        return total_cost
    
    def _calculate_lmp(self) -> pd.DataFrame:
        """
        Calculate Locational Marginal Prices (simplified).
        
        Note: This is a simplified calculation. Full LMP requires
        sensitivity analysis from the OPF solution.
        """
        net = self._network.net
        
        if not hasattr(net, 'res_bus'):
            return pd.DataFrame()
        
        # Simplified LMP based on voltage magnitude
        # Real LMP would require dual variables from OPF
        lmp_data = []
        
        for bus_idx in net.bus.index:
            vm = net.res_bus.loc[bus_idx, 'vm_pu']
            # Simplified: higher voltage = lower marginal cost
            lmp = 50 / vm  # Base cost normalized by voltage
            
            lmp_data.append({
                'bus': bus_idx,
                'lmp_eur_per_mwh': lmp
            })
        
        return pd.DataFrame(lmp_data)
    
    def compare_pf_opf(self) -> Dict[str, Any]:
        """
        Compare Power Flow vs OPF results.
        
        Returns:
            Dictionary with comparison data
        """
        # Run regular power flow
        pf_results = self._network.run_power_flow()
        
        pf_gen_p = pf_results.total_gen_p_mw if pf_results.converged else 0
        pf_loss = pf_results.total_loss_p_mw if pf_results.converged else 0
        
        # Run OPF
        opf_results = self.run()
        
        opf_gen_p = 0
        opf_loss = 0
        
        if opf_results.converged:
            net = self._network.net
            if hasattr(net, 'res_ext_grid'):
                opf_gen_p += net.res_ext_grid['p_mw'].sum()
            if hasattr(net, 'res_gen'):
                opf_gen_p += net.res_gen['p_mw'].sum()
            if hasattr(net, 'res_line'):
                opf_loss += net.res_line['pl_mw'].sum()
        
        return {
            'pf_converged': pf_results.converged,
            'opf_converged': opf_results.converged,
            'pf_total_gen_mw': pf_gen_p,
            'opf_total_gen_mw': opf_gen_p,
            'pf_total_loss_mw': pf_loss,
            'opf_total_loss_mw': opf_loss,
            'opf_total_cost': opf_results.total_cost,
            'gen_reduction_mw': pf_gen_p - opf_gen_p,
            'loss_reduction_mw': pf_loss - opf_loss
        }
