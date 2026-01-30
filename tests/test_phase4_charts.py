"""Phase 4 Tests - Charts and Visualization"""

import sys
from pathlib import Path
import pytest
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

# Add src to path
src_path = Path(__file__).parent.parent / 'src'
sys.path.insert(0, str(src_path))


class TestVoltageChart:
    """Test voltage profile charts."""
    
    def test_voltage_chart_created(self, ieee14_network):
        """Test VoltageProfileChart can be created."""
        from src.charts import VoltageProfileChart
        chart = VoltageProfileChart(ieee14_network)
        assert chart is not None
    
    def test_voltage_magnitude_chart(self, ieee14_network):
        """Test creating voltage magnitude chart."""
        from src.charts import VoltageProfileChart
        from src.controllers.powerflow import PowerFlowController
        
        # Run power flow first
        controller = PowerFlowController(ieee14_network)
        controller.run()
        
        # Create chart
        chart = VoltageProfileChart(ieee14_network)
        fig = chart.create_voltage_magnitude_chart()
        
        assert fig is not None
        assert isinstance(fig, plt.Figure)
        plt.close(fig)
    
    def test_voltage_angle_chart(self, ieee14_network):
        """Test creating voltage angle chart."""
        from src.charts import VoltageProfileChart
        from src.controllers.powerflow import PowerFlowController
        
        controller = PowerFlowController(ieee14_network)
        controller.run()
        
        chart = VoltageProfileChart(ieee14_network)
        fig = chart.create_voltage_angle_chart()
        
        assert fig is not None
        assert isinstance(fig, plt.Figure)
        plt.close(fig)
    
    def test_chart_save(self, ieee14_network, tmp_path):
        """Test saving chart to file."""
        from src.charts import VoltageProfileChart
        from src.controllers.powerflow import PowerFlowController
        
        controller = PowerFlowController(ieee14_network)
        controller.run()
        
        chart = VoltageProfileChart(ieee14_network)
        fig = chart.create_voltage_magnitude_chart()
        
        output_path = tmp_path / "voltage_chart.png"
        chart.save_chart(fig, str(output_path))
        
        assert output_path.exists()
        assert output_path.stat().st_size > 0


class TestLoadingChart:
    """Test line loading charts."""
    
    def test_loading_chart_created(self, ieee14_network):
        """Test LoadingChart can be created."""
        from src.charts import LoadingChart
        chart = LoadingChart(ieee14_network)
        assert chart is not None
    
    def test_line_loading_chart(self, ieee14_network):
        """Test creating line loading chart."""
        from src.charts import LoadingChart
        from src.controllers.powerflow import PowerFlowController
        
        controller = PowerFlowController(ieee14_network)
        controller.run()
        
        chart = LoadingChart(ieee14_network)
        fig = chart.create_line_loading_chart()
        
        assert fig is not None
        assert isinstance(fig, plt.Figure)
        plt.close(fig)
    
    def test_line_loading_chart_top_n(self, ieee14_network):
        """Test line loading chart with top N filter."""
        from src.charts import LoadingChart
        from src.controllers.powerflow import PowerFlowController
        
        controller = PowerFlowController(ieee14_network)
        controller.run()
        
        chart = LoadingChart(ieee14_network)
        fig = chart.create_line_loading_chart(top_n=5)
        
        assert fig is not None
        plt.close(fig)


class TestLossChart:
    """Test loss distribution charts."""
    
    def test_loss_chart_created(self, ieee14_network):
        """Test LossChart can be created."""
        from src.charts import LossChart
        chart = LossChart(ieee14_network)
        assert chart is not None
    
    def test_loss_pie_chart(self, ieee14_network):
        """Test creating loss pie chart."""
        from src.charts import LossChart
        from src.controllers.powerflow import PowerFlowController
        
        controller = PowerFlowController(ieee14_network)
        controller.run()
        
        chart = LossChart(ieee14_network)
        fig = chart.create_loss_pie_chart()
        
        assert fig is not None
        assert isinstance(fig, plt.Figure)
        plt.close(fig)
    
    def test_loss_breakdown_chart(self, ieee14_network):
        """Test creating loss breakdown chart."""
        from src.charts import LossChart
        from src.controllers.powerflow import PowerFlowController
        
        controller = PowerFlowController(ieee14_network)
        controller.run()
        
        chart = LossChart(ieee14_network)
        fig = chart.create_loss_breakdown_chart(top_n=5)
        
        assert fig is not None
        assert isinstance(fig, plt.Figure)
        plt.close(fig)


class TestChartExport:
    """Test chart export functionality."""
    
    def test_chart_to_bytes(self, ieee14_network):
        """Test getting chart as bytes."""
        from src.charts import VoltageProfileChart
        from src.controllers.powerflow import PowerFlowController
        
        controller = PowerFlowController(ieee14_network)
        controller.run()
        
        chart = VoltageProfileChart(ieee14_network)
        fig = chart.create_voltage_magnitude_chart()
        
        data = chart.get_chart_bytes(fig, format='png')
        
        assert data is not None
        assert len(data) > 0
        # PNG magic bytes
        assert data[:8] == b'\x89PNG\r\n\x1a\n'
