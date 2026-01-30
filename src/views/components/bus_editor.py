"""Power Flow Analyzer - Bus Editor Component"""

from typing import Optional, Callable
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QComboBox, QDoubleSpinBox, QCheckBox,
    QPushButton, QLabel, QMessageBox, QGroupBox
)
from PyQt6.QtCore import pyqtSignal

from ...utils.constants import BUS_TYPES, V_MIN_DEFAULT, V_MAX_DEFAULT
from ...utils.validators import validate_bus_data


class BusEditor(QWidget):
    """Editor widget for bus data."""
    
    bus_saved = pyqtSignal(dict)  # Emitted when bus is saved
    bus_deleted = pyqtSignal(int)  # Emitted when bus is deleted
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._bus_idx: Optional[int] = None
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup the editor UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Title
        self._title_label = QLabel("Add New Bus")
        self._title_label.setObjectName("title")
        layout.addWidget(self._title_label)
        
        # Form
        form_group = QGroupBox("Bus Properties")
        form_layout = QFormLayout(form_group)
        
        # Name
        self._name_edit = QLineEdit()
        self._name_edit.setPlaceholderText("Enter bus name")
        form_layout.addRow("Name:", self._name_edit)
        
        # Bus Type
        self._type_combo = QComboBox()
        for key, value in BUS_TYPES.items():
            self._type_combo.addItem(value, key)
        form_layout.addRow("Type:", self._type_combo)
        
        # Nominal Voltage (kV)
        self._vn_spin = QDoubleSpinBox()
        self._vn_spin.setRange(0.1, 1000)
        self._vn_spin.setValue(110)
        self._vn_spin.setDecimals(1)
        self._vn_spin.setSuffix(" kV")
        form_layout.addRow("Nominal Voltage:", self._vn_spin)
        
        # Voltage Magnitude (pu)
        self._vm_spin = QDoubleSpinBox()
        self._vm_spin.setRange(0.5, 1.5)
        self._vm_spin.setValue(1.0)
        self._vm_spin.setDecimals(4)
        self._vm_spin.setSingleStep(0.01)
        self._vm_spin.setSuffix(" pu")
        form_layout.addRow("Voltage Magnitude:", self._vm_spin)
        
        # Voltage Angle (degrees)
        self._va_spin = QDoubleSpinBox()
        self._va_spin.setRange(-180, 180)
        self._va_spin.setValue(0)
        self._va_spin.setDecimals(2)
        self._va_spin.setSuffix(" °")
        form_layout.addRow("Voltage Angle:", self._va_spin)
        
        # Min Voltage (pu)
        self._min_vm_spin = QDoubleSpinBox()
        self._min_vm_spin.setRange(0.5, 1.5)
        self._min_vm_spin.setValue(V_MIN_DEFAULT)
        self._min_vm_spin.setDecimals(3)
        self._min_vm_spin.setSuffix(" pu")
        form_layout.addRow("Min Voltage:", self._min_vm_spin)
        
        # Max Voltage (pu)
        self._max_vm_spin = QDoubleSpinBox()
        self._max_vm_spin.setRange(0.5, 1.5)
        self._max_vm_spin.setValue(V_MAX_DEFAULT)
        self._max_vm_spin.setDecimals(3)
        self._max_vm_spin.setSuffix(" pu")
        form_layout.addRow("Max Voltage:", self._max_vm_spin)
        
        # Zone
        self._zone_edit = QLineEdit()
        self._zone_edit.setPlaceholderText("Optional zone identifier")
        form_layout.addRow("Zone:", self._zone_edit)
        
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
    
    def load_bus(self, bus_idx: int, bus_data: dict):
        """Load bus data into the editor."""
        self._bus_idx = bus_idx
        self._title_label.setText(f"Edit Bus {bus_idx}")
        
        name_value = bus_data.get('name', '')
        self._name_edit.setText('' if name_value is None else str(name_value))
        
        # Set bus type based on what's in the network
        bus_type = bus_data.get('type', 'pq')
        if isinstance(bus_type, str):
            idx = self._type_combo.findData(bus_type)
            if idx >= 0:
                self._type_combo.setCurrentIndex(idx)
        
        self._vn_spin.setValue(bus_data.get('vn_kv', 110))
        self._vm_spin.setValue(bus_data.get('vm_pu', 1.0))
        self._va_spin.setValue(bus_data.get('va_degree', 0))
        self._min_vm_spin.setValue(bus_data.get('min_vm_pu', V_MIN_DEFAULT))
        self._max_vm_spin.setValue(bus_data.get('max_vm_pu', V_MAX_DEFAULT))
        self._zone_edit.setText(str(bus_data.get('zone', '')))
        self._in_service_check.setChecked(bus_data.get('in_service', True))
        
        self._delete_btn.setEnabled(True)
    
    def clear(self):
        """Clear the editor."""
        self._bus_idx = None
        self._title_label.setText("Add New Bus")
        
        self._name_edit.clear()
        self._type_combo.setCurrentIndex(2)  # PQ default
        self._vn_spin.setValue(110)
        self._vm_spin.setValue(1.0)
        self._va_spin.setValue(0)
        self._min_vm_spin.setValue(V_MIN_DEFAULT)
        self._max_vm_spin.setValue(V_MAX_DEFAULT)
        self._zone_edit.clear()
        self._in_service_check.setChecked(True)
        
        self._delete_btn.setEnabled(False)
    
    def get_data(self) -> dict:
        """Get current form data."""
        return {
            'name': self._name_edit.text().strip(),
            'type': self._type_combo.currentData(),
            'vn_kv': self._vn_spin.value(),
            'vm_pu': self._vm_spin.value(),
            'va_degree': self._va_spin.value(),
            'min_vm_pu': self._min_vm_spin.value(),
            'max_vm_pu': self._max_vm_spin.value(),
            'zone': self._zone_edit.text().strip(),
            'in_service': self._in_service_check.isChecked()
        }
    
    def _on_save(self):
        """Handle save button click."""
        data = self.get_data()
        
        # Validate
        is_valid, error = validate_bus_data(
            name=data['name'],
            bus_type=data['type'],
            vn_kv=data['vn_kv'],
            vm_pu=data['vm_pu'],
            va_degree=data['va_degree'],
            max_vm_pu=data['max_vm_pu'],
            min_vm_pu=data['min_vm_pu']
        )
        
        if not is_valid:
            QMessageBox.warning(self, "Validation Error", error)
            return
        
        # Add bus index if editing
        if self._bus_idx is not None:
            data['idx'] = self._bus_idx
        
        self.bus_saved.emit(data)
    
    def _on_delete(self):
        """Handle delete button click."""
        if self._bus_idx is None:
            return
        
        reply = QMessageBox.question(
            self, "Confirm Delete",
            f"Are you sure you want to delete Bus {self._bus_idx}?\n"
            "This will also delete all connected elements.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.bus_deleted.emit(self._bus_idx)
            self.clear()
