"""Power Flow Analyzer - Transformer Editor Component"""

from typing import Optional, List
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox, QCheckBox,
    QPushButton, QLabel, QMessageBox, QGroupBox
)
from PyQt6.QtCore import pyqtSignal

from ...utils.validators import validate_transformer_data


class TransformerEditor(QWidget):
    """Editor widget for transformer data."""
    
    trafo_saved = pyqtSignal(dict)  # Emitted when transformer is saved
    trafo_deleted = pyqtSignal(int)  # Emitted when transformer is deleted
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._trafo_idx: Optional[int] = None
        self._bus_list: List[tuple] = []
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup the editor UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Title
        self._title_label = QLabel("Add New Transformer")
        self._title_label.setObjectName("title")
        layout.addWidget(self._title_label)
        
        # Form
        form_group = QGroupBox("Transformer Properties")
        form_layout = QFormLayout(form_group)
        
        # Name
        self._name_edit = QLineEdit()
        self._name_edit.setPlaceholderText("Enter transformer name")
        form_layout.addRow("Name:", self._name_edit)
        
        # HV Bus
        self._hv_bus_combo = QComboBox()
        form_layout.addRow("HV Bus:", self._hv_bus_combo)
        
        # LV Bus
        self._lv_bus_combo = QComboBox()
        form_layout.addRow("LV Bus:", self._lv_bus_combo)
        
        # Rated Power (MVA)
        self._sn_spin = QDoubleSpinBox()
        self._sn_spin.setRange(0.1, 10000)
        self._sn_spin.setValue(100)
        self._sn_spin.setDecimals(1)
        self._sn_spin.setSuffix(" MVA")
        form_layout.addRow("Rated Power:", self._sn_spin)
        
        # HV Voltage (kV)
        self._vn_hv_spin = QDoubleSpinBox()
        self._vn_hv_spin.setRange(0.1, 1000)
        self._vn_hv_spin.setValue(110)
        self._vn_hv_spin.setDecimals(1)
        self._vn_hv_spin.setSuffix(" kV")
        form_layout.addRow("HV Voltage:", self._vn_hv_spin)
        
        # LV Voltage (kV)
        self._vn_lv_spin = QDoubleSpinBox()
        self._vn_lv_spin.setRange(0.1, 1000)
        self._vn_lv_spin.setValue(20)
        self._vn_lv_spin.setDecimals(1)
        self._vn_lv_spin.setSuffix(" kV")
        form_layout.addRow("LV Voltage:", self._vn_lv_spin)
        
        # Short-circuit Voltage (%)
        self._vk_spin = QDoubleSpinBox()
        self._vk_spin.setRange(0.1, 50)
        self._vk_spin.setValue(10)
        self._vk_spin.setDecimals(2)
        self._vk_spin.setSuffix(" %")
        form_layout.addRow("Vk (SC Voltage):", self._vk_spin)
        
        # Resistive SC Voltage (%)
        self._vkr_spin = QDoubleSpinBox()
        self._vkr_spin.setRange(0, 50)
        self._vkr_spin.setValue(0.5)
        self._vkr_spin.setDecimals(3)
        self._vkr_spin.setSuffix(" %")
        form_layout.addRow("Vkr (Resistive):", self._vkr_spin)
        
        # Iron Losses (kW)
        self._pfe_spin = QDoubleSpinBox()
        self._pfe_spin.setRange(0, 1000)
        self._pfe_spin.setValue(0)
        self._pfe_spin.setDecimals(2)
        self._pfe_spin.setSuffix(" kW")
        form_layout.addRow("Iron Losses:", self._pfe_spin)
        
        # No-load Current (%)
        self._i0_spin = QDoubleSpinBox()
        self._i0_spin.setRange(0, 10)
        self._i0_spin.setValue(0)
        self._i0_spin.setDecimals(3)
        self._i0_spin.setSuffix(" %")
        form_layout.addRow("No-load Current:", self._i0_spin)
        
        # Tap Position
        self._tap_spin = QSpinBox()
        self._tap_spin.setRange(-20, 20)
        self._tap_spin.setValue(0)
        form_layout.addRow("Tap Position:", self._tap_spin)
        
        # Tap Side
        self._tap_side_combo = QComboBox()
        self._tap_side_combo.addItem("HV Side", "hv")
        self._tap_side_combo.addItem("LV Side", "lv")
        form_layout.addRow("Tap Side:", self._tap_side_combo)
        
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
        
        self._hv_bus_combo.clear()
        self._lv_bus_combo.clear()
        
        for idx, name in buses:
            display = f"{idx}: {name}" if name else f"Bus {idx}"
            self._hv_bus_combo.addItem(display, idx)
            self._lv_bus_combo.addItem(display, idx)
    
    def load_transformer(self, trafo_idx: int, trafo_data: dict):
        """Load transformer data into the editor."""
        self._trafo_idx = trafo_idx
        self._title_label.setText(f"Edit Transformer {trafo_idx}")
        
        self._name_edit.setText(trafo_data.get('name', ''))
        
        # Set HV/LV buses
        hv_bus = trafo_data.get('hv_bus', 0)
        lv_bus = trafo_data.get('lv_bus', 0)
        
        hv_idx = self._hv_bus_combo.findData(hv_bus)
        if hv_idx >= 0:
            self._hv_bus_combo.setCurrentIndex(hv_idx)
        
        lv_idx = self._lv_bus_combo.findData(lv_bus)
        if lv_idx >= 0:
            self._lv_bus_combo.setCurrentIndex(lv_idx)
        
        self._sn_spin.setValue(trafo_data.get('sn_mva', 100))
        self._vn_hv_spin.setValue(trafo_data.get('vn_hv_kv', 110))
        self._vn_lv_spin.setValue(trafo_data.get('vn_lv_kv', 20))
        self._vk_spin.setValue(trafo_data.get('vk_percent', 10))
        self._vkr_spin.setValue(trafo_data.get('vkr_percent', 0.5))
        self._pfe_spin.setValue(trafo_data.get('pfe_kw', 0))
        self._i0_spin.setValue(trafo_data.get('i0_percent', 0))
        self._tap_spin.setValue(trafo_data.get('tap_pos', 0))
        
        tap_side = trafo_data.get('tap_side', 'hv')
        tap_idx = self._tap_side_combo.findData(tap_side)
        if tap_idx >= 0:
            self._tap_side_combo.setCurrentIndex(tap_idx)
        
        self._in_service_check.setChecked(trafo_data.get('in_service', True))
        
        self._delete_btn.setEnabled(True)
    
    def clear(self):
        """Clear the editor."""
        self._trafo_idx = None
        self._title_label.setText("Add New Transformer")
        
        self._name_edit.clear()
        if self._hv_bus_combo.count() > 0:
            self._hv_bus_combo.setCurrentIndex(0)
        if self._lv_bus_combo.count() > 1:
            self._lv_bus_combo.setCurrentIndex(1)
        
        self._sn_spin.setValue(100)
        self._vn_hv_spin.setValue(110)
        self._vn_lv_spin.setValue(20)
        self._vk_spin.setValue(10)
        self._vkr_spin.setValue(0.5)
        self._pfe_spin.setValue(0)
        self._i0_spin.setValue(0)
        self._tap_spin.setValue(0)
        self._tap_side_combo.setCurrentIndex(0)
        self._in_service_check.setChecked(True)
        
        self._delete_btn.setEnabled(False)
    
    def get_data(self) -> dict:
        """Get current form data."""
        return {
            'name': self._name_edit.text().strip(),
            'hv_bus': self._hv_bus_combo.currentData(),
            'lv_bus': self._lv_bus_combo.currentData(),
            'sn_mva': self._sn_spin.value(),
            'vn_hv_kv': self._vn_hv_spin.value(),
            'vn_lv_kv': self._vn_lv_spin.value(),
            'vk_percent': self._vk_spin.value(),
            'vkr_percent': self._vkr_spin.value(),
            'pfe_kw': self._pfe_spin.value(),
            'i0_percent': self._i0_spin.value(),
            'tap_pos': self._tap_spin.value(),
            'tap_side': self._tap_side_combo.currentData(),
            'in_service': self._in_service_check.isChecked()
        }
    
    def _on_save(self):
        """Handle save button click."""
        data = self.get_data()
        
        # Validate
        is_valid, error = validate_transformer_data(
            hv_bus=data['hv_bus'],
            lv_bus=data['lv_bus'],
            sn_mva=data['sn_mva'],
            vn_hv_kv=data['vn_hv_kv'],
            vn_lv_kv=data['vn_lv_kv'],
            vk_percent=data['vk_percent'],
            vkr_percent=data['vkr_percent'],
            tap_pos=data['tap_pos']
        )
        
        if not is_valid:
            QMessageBox.warning(self, "Validation Error", error)
            return
        
        # Add transformer index if editing
        if self._trafo_idx is not None:
            data['idx'] = self._trafo_idx
        
        self.trafo_saved.emit(data)
    
    def _on_delete(self):
        """Handle delete button click."""
        if self._trafo_idx is None:
            return
        
        reply = QMessageBox.question(
            self, "Confirm Delete",
            f"Are you sure you want to delete Transformer {self._trafo_idx}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.trafo_deleted.emit(self._trafo_idx)
            self.clear()
