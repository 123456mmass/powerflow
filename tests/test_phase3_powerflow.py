"""Phase 3 Tests - Power Flow Engine"""

import sys
from pathlib import Path
import pytest
import numpy as np

# Add src to path
src_path = Path(__file__).parent.parent / 'src'
sys.path.insert(0, str(src_path))


class TestPowerFlowController:
    """Test PowerFlowController functionality."""
    
    def test_controller_created(self, ieee14_network):
        """Test PowerFlowController can be created."""
        from src.controllers.powerflow import PowerFlowController
        controller = PowerFlowController(ieee14_network)
        
        assert controller is not None
        assert controller.network == ieee14_network
    
    def test_run_newton_raphson(self, ieee14_network):
        """Test Newton-Raphson algorithm."""
        from src.controllers.powerflow import PowerFlowController
        from src.models.network import PowerFlowSettings
        
        controller = PowerFlowController(ieee14_network)
        settings = PowerFlowSettings(algorithm='nr')
        
        results = controller.run(settings)
        
        assert results.converged is True
        assert results.iterations > 0
        assert results.iterations < 20  # Should converge quickly
    
    def test_run_gs(self, ieee14_network):
        """Test Gauss-Seidel algorithm."""
        from src.controllers.powerflow import PowerFlowController
        from src.models.network import PowerFlowSettings
        
        controller = PowerFlowController(ieee14_network)
        settings = PowerFlowSettings(algorithm='gs')
        
        results = controller.run(settings)
        
        # Gauss-Seidel may not converge for IEEE 14
        # But we should get a result object either way
        assert results is not None
        if results.converged:
            assert results.iterations > 0
    
    def test_run_fast_decoupled_bx(self, ieee14_network):
        """Test Fast Decoupled BX algorithm."""
        from src.controllers.powerflow import PowerFlowController
        from src.models.network import PowerFlowSettings
        
        controller = PowerFlowController(ieee14_network)
        settings = PowerFlowSettings(algorithm='fdbx')
        
        results = controller.run(settings)
        
        assert results.converged is True
        assert results.iterations > 0
    
    def test_run_fast_decoupled_xb(self, ieee14_network):
        """Test Fast Decoupled XB algorithm."""
        from src.controllers.powerflow import PowerFlowController
        from src.models.network import PowerFlowSettings
        
        controller = PowerFlowController(ieee14_network)
        settings = PowerFlowSettings(algorithm='fdxb')
        
        results = controller.run(settings)
        
        assert results.converged is True
        assert results.iterations > 0
    
    def test_convergence_success(self, ieee14_network):
        """Test successful convergence."""
        from src.controllers.powerflow import PowerFlowController
        from src.models.network import PowerFlowSettings
        
        controller = PowerFlowController(ieee14_network)
        settings = PowerFlowSettings(algorithm='nr', tolerance=1e-6)
        
        results = controller.run(settings)
        
        assert results.converged is True
        assert results.error_message == ''
        assert results.bus_results is not None
        assert len(results.bus_results) == 14
    
    def test_convergence_failure(self, network_model):
        """Test handling of non-convergence."""
        from src.controllers.powerflow import PowerFlowController
        from src.models.network import PowerFlowSettings
        
        # Create a problematic network
        bus1 = network_model.add_bus(name="Bus 1", vn_kv=110, bus_type="slack")
        network_model.add_generator(bus=bus1, p_mw=0, vm_pu=1.0, slack=True)
        
        bus2 = network_model.add_bus(name="Bus 2", vn_kv=110, bus_type="pq")
        network_model.add_load(bus=bus2, p_mw=1e9, q_mvar=0)  # Unrealistically large load
        
        network_model.add_line(
            from_bus=bus1, to_bus=bus2, length_km=10,
            r_ohm_per_km=1e-6, x_ohm_per_km=1e-6  # Very low impedance
        )
        
        controller = PowerFlowController(network_model)
        settings = PowerFlowSettings(algorithm='nr', max_iterations=5)
        
        results = controller.run(settings)
        
        # Should handle gracefully
        assert results.converged is False
        assert results.error_message != ''
    
    def test_bus_results_correct(self, ieee14_network):
        """Test that bus results are correct."""
        from src.controllers.powerflow import PowerFlowController
        from src.models.network import PowerFlowSettings
        
        controller = PowerFlowController(ieee14_network)
        settings = PowerFlowSettings(algorithm='nr')
        
        results = controller.run(settings)
        
        assert results.converged is True
        assert results.bus_results is not None
        
        bus_results = results.bus_results
        assert 'vm_pu' in bus_results.columns
        assert 'va_degree' in bus_results.columns
        assert 'p_mw' in bus_results.columns
        assert 'q_mvar' in bus_results.columns
        
        # All voltage magnitudes should be reasonable
        for vm in bus_results['vm_pu']:
            assert 0.8 < vm < 1.2
    
    def test_line_results_correct(self, ieee14_network):
        """Test that line results are correct."""
        from src.controllers.powerflow import PowerFlowController
        from src.models.network import PowerFlowSettings
        
        controller = PowerFlowController(ieee14_network)
        settings = PowerFlowSettings(algorithm='nr')
        
        results = controller.run(settings)
        
        assert results.converged is True
        assert results.line_results is not None
        
        line_results = results.line_results
        assert 'p_from_mw' in line_results.columns
        assert 'q_from_mvar' in line_results.columns
        assert 'pl_mw' in line_results.columns
    
    def test_loss_calculation(self, ieee14_network):
        """Test loss calculations."""
        from src.controllers.powerflow import PowerFlowController
        from src.models.network import PowerFlowSettings
        
        controller = PowerFlowController(ieee14_network)
        settings = PowerFlowSettings(algorithm='nr')
        
        results = controller.run(settings)
        
        assert results.converged is True
        
        # Losses should be positive
        assert results.total_loss_p_mw >= 0
        
        # Conservation of power: Gen = Load + Loss
        assert abs(results.total_gen_p_mw - results.total_load_p_mw - results.total_loss_p_mw) < 0.1


class TestIEEE14ReferenceValues:
    """Test against IEEE 14-bus reference values."""
    
    def test_ieee14_slack_bus_voltage(self, ieee14_network):
        """Test that slack bus voltage is maintained."""
        from src.controllers.powerflow import PowerFlowController
        from src.models.network import PowerFlowSettings
        
        controller = PowerFlowController(ieee14_network)
        settings = PowerFlowSettings(algorithm='nr')
        
        results = controller.run(settings)
        
        slack_vm = results.bus_results.loc[0, 'vm_pu']
        slack_va = results.bus_results.loc[0, 'va_degree']
        
        # Slack bus voltage should be close to 1.0 pu
        assert abs(slack_vm - 1.06) < 0.001  # IEEE 14 slack setpoint
        assert abs(slack_va - 0) < 0.1
    
    def test_ieee14_total_generation(self, ieee14_network):
        """Test IEEE 14 total generation."""
        from src.controllers.powerflow import PowerFlowController
        from src.models.network import PowerFlowSettings
        
        controller = PowerFlowController(ieee14_network)
        settings = PowerFlowSettings(algorithm='nr')
        
        results = controller.run(settings)
        
        # IEEE 14 total generation is approximately 272.4 MW
        assert 250 < results.total_gen_p_mw < 290
    
    def test_ieee14_total_load(self, ieee14_network):
        """Test IEEE 14 total load."""
        from src.controllers.powerflow import PowerFlowController
        from src.models.network import PowerFlowSettings
        
        controller = PowerFlowController(ieee14_network)
        settings = PowerFlowSettings(algorithm='nr')
        
        results = controller.run(settings)
        
        # IEEE 14 total load is 259 MW
        assert 250 < results.total_load_p_mw < 270
    
    def test_ieee14_losses(self, ieee14_network):
        """Test IEEE 14 losses."""
        from src.controllers.powerflow import PowerFlowController
        from src.models.network import PowerFlowSettings
        
        controller = PowerFlowController(ieee14_network)
        settings = PowerFlowSettings(algorithm='nr')
        
        results = controller.run(settings)
        
        # Losses should be reasonable (around 13 MW)
        assert 5 < results.total_loss_p_mw < 25
        assert results.total_loss_p_mw / results.total_gen_p_mw < 0.1  # < 10%


class TestViolations:
    """Test violation detection."""
    
    def test_get_worst_violations(self, ieee14_network):
        """Test getting worst violations."""
        from src.controllers.powerflow import PowerFlowController
        from src.models.network import PowerFlowSettings
        
        controller = PowerFlowController(ieee14_network)
        settings = PowerFlowSettings(algorithm='nr')
        
        controller.run(settings)
        violations = controller.get_worst_violations(n=5)
        
        assert 'overvoltage_buses' in violations
        assert 'undervoltage_buses' in violations
        assert 'overloaded_lines' in violations
        assert 'overloaded_trafos' in violations
    
    def test_get_line_loading(self, ieee14_network):
        """Test getting line loading."""
        from src.controllers.powerflow import PowerFlowController
        from src.models.network import PowerFlowSettings
        
        controller = PowerFlowController(ieee14_network)
        settings = PowerFlowSettings(algorithm='nr')
        
        controller.run(settings)
        loading = controller.get_line_loading()
        
        assert loading is not None
        assert len(loading) > 0
        assert 'loading_percent' in loading.columns


class TestAlgorithmComparison:
    """Test algorithm comparison functionality."""
    
    def test_compare_algorithms(self, ieee14_network):
        """Test comparing all algorithms."""
        from src.controllers.powerflow import PowerFlowController
        
        controller = PowerFlowController(ieee14_network)
        
        # Run comparison (skips slow ones in test mode)
        comparison = controller.compare_algorithms()
        
        assert comparison is not None
        assert len(comparison) == 4  # 4 algorithms
        assert 'Algorithm' in comparison.columns
        assert 'Converged' in comparison.columns
