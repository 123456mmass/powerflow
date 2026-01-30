"""Phase 5 Tests - Fault Analysis"""

import sys
from pathlib import Path
import pytest

# Add src to path
src_path = Path(__file__).parent.parent / 'src'
sys.path.insert(0, str(src_path))


class TestFaultAnalysisController:
    """Test Fault Analysis functionality."""
    
    def test_controller_created(self, ieee14_network):
        """Test FaultAnalysisController can be created."""
        from src.controllers.fault_analysis import FaultAnalysisController
        controller = FaultAnalysisController(ieee14_network)
        assert controller is not None
    
    def test_availability_check(self, ieee14_network):
        """Test checking if short-circuit module is available."""
        from src.controllers.fault_analysis import FaultAnalysisController
        controller = FaultAnalysisController(ieee14_network)
        # Should return True or False, not raise exception
        assert isinstance(controller.is_available, bool)
    
    def test_3ph_fault(self, ieee14_network):
        """Test three-phase symmetric fault."""
        from src.controllers.fault_analysis import FaultAnalysisController
        controller = FaultAnalysisController(ieee14_network)
        
        if not controller.is_available:
            pytest.skip("Short-circuit module not available")
        
        results = controller.run_3ph_fault(bus=1)
        
        # Should return results even if calculation fails
        assert results is not None
        assert results.fault_bus == 1
        assert results.fault_type == '3ph'
    
    def test_fault_at_multiple_buses(self, ieee14_network):
        """Test fault at multiple buses."""
        from src.controllers.fault_analysis import FaultAnalysisController
        controller = FaultAnalysisController(ieee14_network)
        
        if not controller.is_available:
            pytest.skip("Short-circuit module not available")
        
        for bus in [0, 1, 2]:
            results = controller.run_3ph_fault(bus=bus)
            assert results is not None
            assert results.fault_bus == bus
    
    def test_run_all_buses(self, ieee14_network):
        """Test running fault analysis at all buses."""
        from src.controllers.fault_analysis import FaultAnalysisController
        controller = FaultAnalysisController(ieee14_network)
        
        if not controller.is_available:
            pytest.skip("Short-circuit module not available")
        
        results = controller.run_all_buses('3ph')
        
        # Should return DataFrame (possibly empty)
        assert results is not None
    
    def test_get_max_fault_current(self, ieee14_network):
        """Test getting maximum fault current."""
        from src.controllers.fault_analysis import FaultAnalysisController
        controller = FaultAnalysisController(ieee14_network)
        
        if not controller.is_available:
            pytest.skip("Short-circuit module not available")
        
        max_info = controller.get_max_fault_current()
        
        assert 'bus' in max_info
        assert 'ikss_ka' in max_info
    
    def test_clear_results(self, ieee14_network):
        """Test clearing stored results."""
        from src.controllers.fault_analysis import FaultAnalysisController
        controller = FaultAnalysisController(ieee14_network)
        
        controller.clear_results()
        # Should not raise exception
        assert True
    
    def test_invalid_bus(self, ieee14_network):
        """Test fault at invalid bus."""
        from src.controllers.fault_analysis import FaultAnalysisController
        controller = FaultAnalysisController(ieee14_network)
        
        if not controller.is_available:
            pytest.skip("Short-circuit module not available")
        
        results = controller.run_3ph_fault(bus=999)
        
        assert results.success is False
        assert results.error_message != ''
