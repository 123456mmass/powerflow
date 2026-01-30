"""Phase 2 Tests - Network Editors"""

import sys
from pathlib import Path
import pytest

# Add src to path
src_path = Path(__file__).parent.parent / 'src'
sys.path.insert(0, str(src_path))


class TestBusEditor:
    """Test Bus Editor component."""
    
    def test_bus_editor_created(self, qapp):
        """Test BusEditor can be created."""
        from src.views.components import BusEditor
        editor = BusEditor()
        assert editor is not None
    
    def test_bus_editor_clear(self, qapp):
        """Test BusEditor clear method."""
        from src.views.components import BusEditor
        editor = BusEditor()
        editor.clear()
        
        data = editor.get_data()
        assert data['vm_pu'] == 1.0
        assert data['vn_kv'] == 110
    
    def test_bus_editor_get_data(self, qapp):
        """Test BusEditor get_data method."""
        from src.views.components import BusEditor
        editor = BusEditor()
        editor.clear()
        
        data = editor.get_data()
        assert 'name' in data
        assert 'type' in data
        assert 'vn_kv' in data
        assert 'vm_pu' in data


class TestLineEditor:
    """Test Line Editor component."""
    
    def test_line_editor_created(self, qapp):
        """Test LineEditor can be created."""
        from src.views.components import LineEditor
        editor = LineEditor()
        assert editor is not None
    
    def test_line_editor_clear(self, qapp):
        """Test LineEditor clear method."""
        from src.views.components import LineEditor
        editor = LineEditor()
        editor.update_bus_list([(0, "Bus 0"), (1, "Bus 1")])
        editor.clear()
        
        data = editor.get_data()
        assert data['length_km'] == 10
        assert data['r_ohm_per_km'] == 0.1
    
    def test_line_editor_update_bus_list(self, qapp):
        """Test LineEditor bus list update."""
        from src.views.components import LineEditor
        editor = LineEditor()
        
        buses = [(0, "Bus 0"), (1, "Bus 1"), (2, "Bus 2")]
        editor.update_bus_list(buses)
        
        # Check that combo boxes are populated
        assert editor._from_bus_combo.count() == 3
        assert editor._to_bus_combo.count() == 3


class TestTransformerEditor:
    """Test Transformer Editor component."""
    
    def test_trafo_editor_created(self, qapp):
        """Test TransformerEditor can be created."""
        from src.views.components import TransformerEditor
        editor = TransformerEditor()
        assert editor is not None
    
    def test_trafo_editor_get_data(self, qapp):
        """Test TransformerEditor get_data."""
        from src.views.components import TransformerEditor
        editor = TransformerEditor()
        editor.update_bus_list([(0, "HV"), (1, "LV")])
        
        data = editor.get_data()
        assert 'sn_mva' in data
        assert 'vk_percent' in data
        assert data['tap_pos'] == 0


class TestGeneratorEditor:
    """Test Generator Editor component."""
    
    def test_gen_editor_created(self, qapp):
        """Test GeneratorEditor can be created."""
        from src.views.components import GeneratorEditor
        editor = GeneratorEditor()
        assert editor is not None
    
    def test_gen_editor_get_data(self, qapp):
        """Test GeneratorEditor get_data."""
        from src.views.components import GeneratorEditor
        editor = GeneratorEditor()
        editor.update_bus_list([(0, "Bus 0")])
        
        data = editor.get_data()
        assert 'type' in data
        assert 'p_mw' in data
        assert 'vm_pu' in data


class TestLoadEditor:
    """Test Load Editor component."""
    
    def test_load_editor_created(self, qapp):
        """Test LoadEditor can be created."""
        from src.views.components import LoadEditor
        editor = LoadEditor()
        assert editor is not None
    
    def test_load_editor_get_data(self, qapp):
        """Test LoadEditor get_data."""
        from src.views.components import LoadEditor
        editor = LoadEditor()
        editor.update_bus_list([(0, "Bus 0")])
        
        data = editor.get_data()
        assert 'p_mw' in data
        assert 'q_mvar' in data
        assert data['scaling'] == 1.0


class TestNetworkOperations:
    """Test network CRUD operations."""
    
    def test_add_bus(self, network_model):
        """Test adding a bus."""
        idx = network_model.add_bus(name="Test Bus", vn_kv=110, bus_type="pq")
        
        assert idx is not None
        assert network_model.get_bus_count() == 1
        
        bus_data = network_model.get_bus_data(idx)
        assert bus_data['name'] == "Test Bus"
        assert bus_data['vn_kv'] == 110
    
    def test_delete_bus(self, network_model):
        """Test deleting a bus."""
        idx = network_model.add_bus(name="Test Bus", vn_kv=110, bus_type="pq")
        assert network_model.get_bus_count() == 1
        
        network_model.delete_bus(idx)
        assert network_model.get_bus_count() == 0
    
    def test_add_line(self, network_model):
        """Test adding a line."""
        bus1 = network_model.add_bus(name="Bus 1", vn_kv=110, bus_type="slack")
        bus2 = network_model.add_bus(name="Bus 2", vn_kv=110, bus_type="pq")
        
        line_idx = network_model.add_line(
            from_bus=bus1, 
            to_bus=bus2, 
            length_km=10,
            r_ohm_per_km=0.1,
            x_ohm_per_km=0.4
        )
        
        assert line_idx is not None
        assert network_model.get_line_count() == 1
    
    def test_delete_line(self, network_model):
        """Test deleting a line."""
        bus1 = network_model.add_bus(name="Bus 1", vn_kv=110, bus_type="slack")
        bus2 = network_model.add_bus(name="Bus 2", vn_kv=110, bus_type="pq")
        line_idx = network_model.add_line(
            from_bus=bus1, to_bus=bus2, length_km=10,
            r_ohm_per_km=0.1, x_ohm_per_km=0.4
        )
        
        assert network_model.get_line_count() == 1
        network_model.delete_line(line_idx)
        assert network_model.get_line_count() == 0
    
    def test_line_validation(self):
        """Test line validation."""
        from src.utils.validators import validate_line_data
        
        # Valid line
        is_valid, error = validate_line_data(0, 1, 10.0, 0.1, 0.4)
        assert is_valid is True
        
        # Same bus
        is_valid, error = validate_line_data(0, 0, 10.0, 0.1, 0.4)
        assert is_valid is False
        
        # Negative length
        is_valid, error = validate_line_data(0, 1, -10.0, 0.1, 0.4)
        assert is_valid is False
    
    def test_max_100_buses(self, network_model):
        """Test maximum 100 buses limit."""
        from src.utils.constants import MAX_BUSES
        
        # Add maximum allowed buses
        for i in range(MAX_BUSES):
            network_model.add_bus(name=f"Bus {i}", vn_kv=110, bus_type="pq")
        
        assert network_model.get_bus_count() == MAX_BUSES
        
        # Next bus should fail
        with pytest.raises(ValueError):
            network_model.add_bus(name="Extra Bus", vn_kv=110, bus_type="pq")


class TestSaveLoad:
    """Test save and load operations."""
    
    def test_save_network_json(self, network_model, tmp_path):
        """Test saving network to JSON."""
        bus1 = network_model.add_bus(name="Bus 1", vn_kv=110, bus_type="slack")
        network_model.add_generator(bus=bus1, p_mw=0, vm_pu=1.0, slack=True)
        
        file_path = tmp_path / "test_network.json"
        network_model.save_to_json(file_path)
        
        assert file_path.exists()
    
    def test_load_network_json(self, network_model, tmp_path):
        """Test loading network from JSON."""
        # Create and save
        bus1 = network_model.add_bus(name="Bus 1", vn_kv=110, bus_type="slack")
        network_model.add_generator(bus=bus1, p_mw=0, vm_pu=1.0, slack=True)
        
        file_path = tmp_path / "test_network.json"
        network_model.save_to_json(file_path)
        
        # Load
        network_model.new_network()
        assert network_model.get_bus_count() == 0
        
        network_model.load_from_json(file_path)
        assert network_model.get_bus_count() == 1
