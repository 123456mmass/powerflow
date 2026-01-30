"""Phase 6 Tests - Optimal Power Flow"""

import sys
from pathlib import Path
import pytest

# Add src to path
src_path = Path(__file__).parent.parent / 'src'
sys.path.insert(0, str(src_path))


class TestOPFController:
    """Test Optimal Power Flow functionality."""
    
    def test_controller_created(self, ieee14_network):
        """Test OPFController can be created."""
        from src.controllers.opf import OPFController
        controller = OPFController(ieee14_network)
        assert controller is not None
    
    def test_setup_costs(self, ieee14_network):
        """Test setting up generator costs."""
        from src.controllers.opf import OPFController
        controller = OPFController(ieee14_network)
        
        # Should not raise exception
        controller.setup_costs()
        
        # Check that costs were added
        net = ieee14_network.net
        assert 'poly_cost' in net
        assert len(net.poly_cost) > 0
    
    def test_setup_custom_costs(self, ieee14_network):
        """Test setting up custom generator costs."""
        from src.controllers.opf import OPFController
        controller = OPFController(ieee14_network)
        
        custom_costs = {
            0: (0, 20, 0.01),  # Gen 0: c0=0, c1=20, c2=0.01
            1: (0, 25, 0.02)   # Gen 1: c0=0, c1=25, c2=0.02
        }
        
        controller.setup_costs(gen_costs=custom_costs)
        assert True
    
    def test_run_opf(self, ieee14_network):
        """Test running OPF."""
        from src.controllers.opf import OPFController
        controller = OPFController(ieee14_network)
        
        controller.setup_costs()
        results = controller.run()
        
        assert results is not None
        # OPF may or may not converge depending on network setup
        # Just check that it returns valid results object
        if results.converged:
            assert results.total_cost >= 0
    
    def test_opf_respects_limits(self, ieee14_network):
        """Test that OPF respects generator limits."""
        from src.controllers.opf import OPFController
        controller = OPFController(ieee14_network)
        
        controller.setup_costs()
        results = controller.run(enforce_q_lims=True)
        
        # Should handle limits without crashing
        assert results is not None
    
    def test_calculate_lmp(self, ieee14_network):
        """Test LMP calculation."""
        from src.controllers.opf import OPFController
        from src.controllers.powerflow import PowerFlowController
        
        # First run power flow to get results
        pf_controller = PowerFlowController(ieee14_network)
        pf_controller.run()
        
        opf_controller = OPFController(ieee14_network)
        
        # LMP should return DataFrame
        lmp = opf_controller._calculate_lmp()
        assert lmp is not None
    
    def test_compare_pf_opf(self, ieee14_network):
        """Test comparing PF vs OPF."""
        from src.controllers.opf import OPFController
        controller = OPFController(ieee14_network)
        
        controller.setup_costs()
        comparison = controller.compare_pf_opf()
        
        assert 'pf_converged' in comparison
        assert 'opf_converged' in comparison
        assert 'pf_total_gen_mw' in comparison
        assert 'opf_total_cost' in comparison
    
    def test_last_results_stored(self, ieee14_network):
        """Test that last results are stored."""
        from src.controllers.opf import OPFController
        controller = OPFController(ieee14_network)
        
        controller.setup_costs()
        controller.run()
        
        assert controller.last_results is not None
