"""Power Flow Analyzer - Line Editor Component"""

from typing import Optional, List
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QComboBox, QDoubleSpinBox, QCheckBox,
    QPushButton, QLabel, QMessageBox, QGroupBox
)
from PyQt6.QtCore import pyqtSignal

from ...utils.validators import validate_line_data


class LineEditor(QWidget):
    """Editor widget for line/branch data."""
    
    line_saved = pyqtSignal(dict)  # Emitted when line is saved
    line_deleted = pyqtSignal(int)  # Emitted when line is deleted
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._line_idx: Optional[int] = None
        self._bus_list: List[tuple] = []  # [(idx, name), ...]
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup the editor UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Title
        self._title_label = QLabel("Add New Line")
        self._title_label.setObjectName("title")
        layout.addWidget(self._title_label)
        
        # Form
        form_group = QGroupBox("Line Properties")
        form_layout = QFormLayout(form_group)
        
        # Name
        self._name_edit = QLineEdit()
        self._name_edit.setPlaceholderText("Enter line name")
        form_layout.addRow("Name:", self._name_edit)
        
        # From Bus
        self._from_bus_combo = QComboBox()
        form_layout.addRow("From Bus:", self._from_bus_combo)
        
        # To Bus
        self._to_bus_combo = QComboBox()
        form_layout.addRow("To Bus:", self._to_bus_combo)
        
        # Length (km)
        self._length_spin = QDoubleSpinBox()
        self._length_spin.setRange(0.001, 10000)
        self._length_spin.setValue(10)
        self._length_spin.setDecimals(3)
        self._length_spin.setSuffix(" km")
        form_layout.addRow("Length:", self._length_spin)
        
        # Resistance (Ohm/km)
        self._r_spin = QDoubleSpinBox()
        self._r_spin.setRange(0, 1000)
        self._r_spin.setValue(0.1)
        self._r_spin.setDecimals(6)
        self._r_spin.setSuffix(" Ω/km")
        form_layout.addRow("Resistance (R):", self._r_spin)
        
        # Reactance (Ohm/km)
        self._x_spin = QDoubleSpinBox()
        self._x_spin.setRange(0.001, 1000)
        self._x_spin.setValue(0.4)
        self._x_spin.setDecimals(6)
        self._x_spin.setSuffix(" Ω/km")
        form_layout.addRow("Reactance (X):", self._x_spin)
        
        # Capacitance (nF/km)
        self._c_spin = QDoubleSpinBox()
        self._c_spin.setRange(0, 10000)
        self._c_spin.setValue(10)
        self._c_spin.setDecimals(3)
        self._c_spin.setSuffix(" nF/km")
        form_layout.addRow("Capacitance (C):", self._c_spin)
        
        # Max Current (kA)
        self._max_i_spin = QDoubleSpinBox()
        self._max_i_spin.setRange(0.001, 100)
        self._max_i_spin.setValue(1.0)
        self._max_i_spin.setDecimals(3)
        self._max_i_spin.setSuffix(" kA")
        form_layout.addRow("Max Current:", self._max_i_spin)
        
        # Parallel lines
        self._parallel_spin = QDoubleSpinBox()
        self._parallel_spin.setRange(1, 10)
        self._parallel_spin.setValue(1)
        self._parallel_spin.setDecimals(0)
        form_layout.addRow("Parallel Lines:", self._parallel_spin)
        
        # In Service
        self._in_service_check = QCheckBox("In Service")
        self._in_service_check.setChecked(True)
        form_layout.addRow(self._in_service_check)
        
        layout.addWidget(form_group)
        
        # Buttons
        btn_layout = QHBoxLayout()
        
        self._save_btn = QPushButton("Save")
        self._save_btn.clicked.connect(self._on_save)
        btn_layout.addWidget(self._save_btn)
        
        self._delete_btn = QPushButton("Delete")
        self._delete_btn.setObjectName("danger")
        self._delete_btn.clicked.connect(self._on_delete)
        self._delete_btn.setEnabled(False)
        btn_layout.addWidget(self._delete_btn)
        
        self._clear_btn = QPushButton("Clear")
        self._clear_btn.setObjectName("secondary")
        self._clear_btn.clicked.connect(self.clear)
        btn_layout.addWidget(self._clear_btn)
        
        layout.addLayout(btn_layout)
        layout.addStretch()
    
    def update_bus_list(self, buses: List[tuple]):
        """Update the list of available buses."""
        self._bus_list = buses
        
        self._from_bus_combo.clear()
        self._to_bus_combo.clear()
        
        for idx, name in buses:
            display = f"{idx}: {name}" if name else f"Bus {idx}"
            self._from_bus_combo.addItem(display, idx)
            self._to_bus_combo.addItem(display, idx)
    
    def load_line(self, line_idx: int, line_data: dict):
        """Load line data into the editor."""
        self._line_idx = line_idx
        self._title_label.setText(f"Edit Line {line_idx}")
        
        self._name_edit.setText(line_data.get('name', ''))
        
        # Set from/to buses
        from_bus = line_data.get('from_bus', 0)
        to_bus = line_data.get('to_bus', 0)
        
        from_idx = self._from_bus_combo.findData(from_bus)
        if from_idx >= 0:
            self._from_bus_combo.setCurrentIndex(from_idx)
        
        to_idx = self._to_bus_combo.findData(to_bus)
        if to_idx >= 0:
            self._to_bus_combo.setCurrentIndex(to_idx)
        
        self._length_spin.setValue(line_data.get('length_km', 10))
        self._r_spin.setValue(line_data.get('r_ohm_per_km', 0.1))
        self._x_spin.setValue(line_data.get('x_ohm_per_km', 0.4))
        self._c_spin.setValue(line_data.get('c_nf_per_km', 10))
        self._max_i_spin.setValue(line_data.get('max_i_ka', 1.0))
        self._parallel_spin.setValue(line_data.get('parallel', 1))
        self._in_service_check.setChecked(line_data.get('in_service', True))
        
        self._delete_btn.setEnabled(True)
    
    def clear(self):
        """Clear the editor."""
        self._line_idx = None
        self._title_label.setText("Add New Line")
        
        self._name_edit.clear()
        if self._from_bus_combo.count() > 0:
            self._from_bus_combo.setCurrentIndex(0)
        if self._to_bus_combo.count() > 1:
            self._to_bus_combo.setCurrentIndex(1)
        
        self._length_spin.setValue(10)
        self._r_spin.setValue(0.1)
        self._x_spin.setValue(0.4)
        self._c_spin.setValue(10)
        self._max_i_spin.setValue(1.0)
        self._parallel_spin.setValue(1)
        self._in_service_check.setChecked(True)
        
        self._delete_btn.setEnabled(False)
    
    def get_data(self) -> dict:
        """Get current form data."""
        return {
            'name': self._name_edit.text().strip(),
            'from_bus': self._from_bus_combo.currentData(),
            'to_bus': self._to_bus_combo.currentData(),
            'length_km': self._length_spin.value(),
            'r_ohm_per_km': self._r_spin.value(),
            'x_ohm_per_km': self._x_spin.value(),
            'c_nf_per_km': self._c_spin.value(),
            'max_i_ka': self._max_i_spin.value(),
            'parallel': int(self._parallel_spin.value()),
            'in_service': self._in_service_check.isChecked()
        }
    
    def _on_save(self):
        """Handle save button click."""
        data = self.get_data()
        
        # Validate
        is_valid, error = validate_line_data(
            from_bus=data['from_bus'],
            to_bus=data['to_bus'],
            length_km=data['length_km'],
            r_ohm_per_km=data['r_ohm_per_km'],
            x_ohm_per_km=data['x_ohm_per_km'],
            c_nf_per_km=data['c_nf_per_km'],
            max_i_ka=data['max_i_ka']
        )
        
        if not is_valid:
            QMessageBox.warning(self, "Validation Error", error)
            return
        
        # Add line index if editing
        if self._line_idx is not None:
            data['idx'] = self._line_idx
        
        self.line_saved.emit(data)
    
    def _on_delete(self):
        """Handle delete button click."""
        if self._line_idx is None:
            return
        
        reply = QMessageBox.question(
            self, "Confirm Delete",
            f"Are you sure you want to delete Line {self._line_idx}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.line_deleted.emit(self._line_idx)
            self.clear()
