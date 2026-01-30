"""Phase 7 Tests - Export (Excel + PDF)"""

import sys
from pathlib import Path
import pytest

# Add src to path
src_path = Path(__file__).parent.parent / 'src'
sys.path.insert(0, str(src_path))


class TestExcelExport:
    """Test Excel report generation."""
    
    def test_excel_generator_created(self, ieee14_network):
        """Test ExcelReportGenerator can be created."""
        from src.reports import ExcelReportGenerator
        generator = ExcelReportGenerator(ieee14_network)
        assert generator is not None
    
    def test_excel_export_creates_file(self, ieee14_network, tmp_path):
        """Test that Excel export creates a file."""
        from src.reports import ExcelReportGenerator
        from src.controllers.powerflow import PowerFlowController
        
        # Run power flow first
        controller = PowerFlowController(ieee14_network)
        controller.run()
        
        generator = ExcelReportGenerator(ieee14_network)
        output_path = tmp_path / "test_report.xlsx"
        
        result = generator.generate(output_path)
        
        assert result is True
        assert output_path.exists()
        assert output_path.stat().st_size > 0
    
    def test_excel_has_all_sheets(self, ieee14_network, tmp_path):
        """Test that Excel has expected sheets."""
        import openpyxl
        from src.reports import ExcelReportGenerator
        from src.controllers.powerflow import PowerFlowController
        
        controller = PowerFlowController(ieee14_network)
        controller.run()
        
        generator = ExcelReportGenerator(ieee14_network)
        output_path = tmp_path / "test_report.xlsx"
        generator.generate(output_path)
        
        # Open and check sheets
        wb = openpyxl.load_workbook(output_path)
        sheet_names = wb.sheetnames
        
        assert 'Summary' in sheet_names
        assert any('Bus' in s for s in sheet_names)
    
    def test_excel_generate_bytes(self, ieee14_network):
        """Test generating Excel as bytes."""
        from src.reports import ExcelReportGenerator
        from src.controllers.powerflow import PowerFlowController
        
        controller = PowerFlowController(ieee14_network)
        controller.run()
        
        generator = ExcelReportGenerator(ieee14_network)
        data = generator.generate_bytes()
        
        assert data is not None
        assert len(data) > 0
        # XLSX magic bytes (PK zip format)
        assert data[:2] == b'PK'


class TestPDFExport:
    """Test PDF report generation."""
    
    def test_pdf_generator_created(self, ieee14_network):
        """Test PDFReportGenerator can be created."""
        from src.reports import PDFReportGenerator
        generator = PDFReportGenerator(ieee14_network)
        assert generator is not None
    
    def test_pdf_export_creates_file(self, ieee14_network, tmp_path):
        """Test that PDF export creates a file."""
        from src.reports import PDFReportGenerator
        from src.controllers.powerflow import PowerFlowController
        
        controller = PowerFlowController(ieee14_network)
        controller.run()
        
        generator = PDFReportGenerator(ieee14_network)
        output_path = tmp_path / "test_report.pdf"
        
        result = generator.generate(output_path)
        
        assert result is True
        assert output_path.exists()
        assert output_path.stat().st_size > 0
    
    def test_pdf_has_content(self, ieee14_network, tmp_path):
        """Test that PDF has content."""
        from src.reports import PDFReportGenerator
        from src.controllers.powerflow import PowerFlowController
        
        controller = PowerFlowController(ieee14_network)
        controller.run()
        
        generator = PDFReportGenerator(ieee14_network)
        output_path = tmp_path / "test_report.pdf"
        generator.generate(output_path, title="Test Report", author="Test Author")
        
        # Check file size (should be substantial)
        assert output_path.stat().st_size > 1000
    
    def test_pdf_generate_bytes(self, ieee14_network):
        """Test generating PDF as bytes."""
        from src.reports import PDFReportGenerator
        from src.controllers.powerflow import PowerFlowController
        
        controller = PowerFlowController(ieee14_network)
        controller.run()
        
        generator = PDFReportGenerator(ieee14_network)
        data = generator.generate_bytes()
        
        assert data is not None
        assert len(data) > 0
        # PDF magic bytes
        assert data[:4] == b'%PDF'
