"""Power Flow Analyzer - Generator Editor Component"""

from typing import Optional, List
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QComboBox, QDoubleSpinBox, QCheckBox,
    QPushButton, QLabel, QMessageBox, QGroupBox
)
from PyQt6.QtCore import pyqtSignal

from ...utils.validators import validate_generator_data


class GeneratorEditor(QWidget):
    """Editor widget for generator/ext_grid data."""
    
    gen_saved = pyqtSignal(dict)  # Emitted when generator is saved
    gen_deleted = pyqtSignal(int, bool)  # (idx, is_ext_grid)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._gen_idx: Optional[int] = None
        self._is_ext_grid: bool = False
        self._bus_list: List[tuple] = []
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup the editor UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Title
        self._title_label = QLabel("Add New Generator")
        self._title_label.setObjectName("title")
        layout.addWidget(self._title_label)
        
        # Form
        form_group = QGroupBox("Generator Properties")
        form_layout = QFormLayout(form_group)
        
        # Type
        self._type_combo = QComboBox()
        self._type_combo.addItem("Generator (PV)", "gen")
        self._type_combo.addItem("External Grid (Slack)", "ext_grid")
        self._type_combo.currentIndexChanged.connect(self._on_type_changed)
        form_layout.addRow("Type:", self._type_combo)
        
        # Name
        self._name_edit = QLineEdit()
        self._name_edit.setPlaceholderText("Enter generator name")
        form_layout.addRow("Name:", self._name_edit)
        
        # Bus
        self._bus_combo = QComboBox()
        form_layout.addRow("Bus:", self._bus_combo)
        
        # Active Power (MW)
        self._p_spin = QDoubleSpinBox()
        self._p_spin.setRange(-10000, 10000)
        self._p_spin.setValue(50)
        self._p_spin.setDecimals(2)
        self._p_spin.setSuffix(" MW")
        form_layout.addRow("Active Power (P):", self._p_spin)
        
        # Voltage Setpoint (pu)
        self._vm_spin = QDoubleSpinBox()
        self._vm_spin.setRange(0.5, 1.5)
        self._vm_spin.setValue(1.0)
        self._vm_spin.setDecimals(4)
        self._vm_spin.setSuffix(" pu")
        form_layout.addRow("Voltage Setpoint:", self._vm_spin)
        
        # Min/Max Power
        limits_group = QGroupBox("Power Limits")
        limits_layout = QFormLayout(limits_group)
        
        self._min_p_spin = QDoubleSpinBox()
        self._min_p_spin.setRange(-10000, 0)
        self._min_p_spin.setValue(0)
        self._min_p_spin.setDecimals(2)
        self._min_p_spin.setSuffix(" MW")
        limits_layout.addRow("Min P:", self._min_p_spin)
        
        self._max_p_spin = QDoubleSpinBox()
        self._max_p_spin.setRange(0, 10000)
        self._max_p_spin.setValue(1000)
        self._max_p_spin.setDecimals(2)
        self._max_p_spin.setSuffix(" MW")
        limits_layout.addRow("Max P:", self._max_p_spin)
        
        self._min_q_spin = QDoubleSpinBox()
        self._min_q_spin.setRange(-10000, 0)
        self._min_q_spin.setValue(-1000)
        self._min_q_spin.setDecimals(2)
        self._min_q_spin.setSuffix(" MVAR")
        limits_layout.addRow("Min Q:", self._min_q_spin)
        
        self._max_q_spin = QDoubleSpinBox()
        self._max_q_spin.setRange(0, 10000)
        self._max_q_spin.setValue(1000)
        self._max_q_spin.setDecimals(2)
        self._max_q_spin.setSuffix(" MVAR")
        limits_layout.addRow("Max Q:", self._max_q_spin)
        
        form_layout.addRow(limits_group)
        
        # Cost (for OPF) - only applicable to generators
        self._cost_group = QGroupBox("Cost Parameters (OPF)")
        cost_layout = QFormLayout(self._cost_group)
        
        self._cost_a_spin = QDoubleSpinBox()
        self._cost_a_spin.setRange(0, 1000)
        self._cost_a_spin.setValue(0)
        self._cost_a_spin.setDecimals(6)
        cost_layout.addRow("Cost a ($/MW²):", self._cost_a_spin)
        
        self._cost_b_spin = QDoubleSpinBox()
        self._cost_b_spin.setRange(0, 1000)
        self._cost_b_spin.setValue(0)
        self._cost_b_spin.setDecimals(4)
        cost_layout.addRow("Cost b ($/MW):", self._cost_b_spin)
        
        self._cost_c_spin = QDoubleSpinBox()
        self._cost_c_spin.setRange(0, 10000)
        self._cost_c_spin.setValue(0)
        self._cost_c_spin.setDecimals(2)
        cost_layout.addRow("Cost c ($):", self._cost_c_spin)
        
        form_layout.addRow(self._cost_group)
        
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
    
    def _on_type_changed(self):
        """Handle generator type change."""
        gen_type = self._type_combo.currentData()
        
        if gen_type == "ext_grid":
            self._title_label.setText("Add External Grid (Slack)")
            self._p_spin.setEnabled(False)  # Slack doesn't have fixed P
            self._min_p_spin.setEnabled(False)
            self._max_p_spin.setEnabled(False)
            self._cost_group.setEnabled(False)
        else:
            self._title_label.setText("Add Generator (PV)")
            self._p_spin.setEnabled(True)
            self._min_p_spin.setEnabled(True)
            self._max_p_spin.setEnabled(True)
            self._cost_group.setEnabled(True)
    
    def update_bus_list(self, buses: List[tuple]):
        """Update the list of available buses."""
        self._bus_list = buses
        
        self._bus_combo.clear()
        
        for idx, name in buses:
            display = f"{idx}: {name}" if name else f"Bus {idx}"
            self._bus_combo.addItem(display, idx)
    
    def load_generator(self, gen_idx: int, gen_data: dict, is_ext_grid: bool = False):
        """Load generator data into the editor."""
        self._gen_idx = gen_idx
        self._is_ext_grid = is_ext_grid
        
        if is_ext_grid:
            self._title_label.setText(f"Edit External Grid {gen_idx}")
            self._type_combo.setCurrentIndex(1)
        else:
            self._title_label.setText(f"Edit Generator {gen_idx}")
            self._type_combo.setCurrentIndex(0)
        
        self._name_edit.setText(gen_data.get('name', ''))
        
        bus = gen_data.get('bus', 0)
        bus_idx = self._bus_combo.findData(bus)
        if bus_idx >= 0:
            self._bus_combo.setCurrentIndex(bus_idx)
        
        if not is_ext_grid:
            self._p_spin.setValue(gen_data.get('p_mw', 0))
            self._min_p_spin.setValue(gen_data.get('min_p_mw', 0))
            self._max_p_spin.setValue(gen_data.get('max_p_mw', 1000))
            self._min_q_spin.setValue(gen_data.get('min_q_mvar', -1000))
            self._max_q_spin.setValue(gen_data.get('max_q_mvar', 1000))
        
        self._vm_spin.setValue(gen_data.get('vm_pu', 1.0))
        self._in_service_check.setChecked(gen_data.get('in_service', True))
        
        self._delete_btn.setEnabled(True)
    
    def clear(self):
        """Clear the editor."""
        self._gen_idx = None
        self._is_ext_grid = False
        self._title_label.setText("Add New Generator")
        
        self._type_combo.setCurrentIndex(0)
        self._name_edit.clear()
        if self._bus_combo.count() > 0:
            self._bus_combo.setCurrentIndex(0)
        
        self._p_spin.setValue(50)
        self._vm_spin.setValue(1.0)
        self._min_p_spin.setValue(0)
        self._max_p_spin.setValue(1000)
        self._min_q_spin.setValue(-1000)
        self._max_q_spin.setValue(1000)
        self._cost_a_spin.setValue(0)
        self._cost_b_spin.setValue(0)
        self._cost_c_spin.setValue(0)
        self._in_service_check.setChecked(True)
        
        self._delete_btn.setEnabled(False)
    
    def get_data(self) -> dict:
        """Get current form data."""
        return {
            'name': self._name_edit.text().strip(),
            'type': self._type_combo.currentData(),
            'bus': self._bus_combo.currentData(),
            'p_mw': self._p_spin.value(),
            'vm_pu': self._vm_spin.value(),
            'min_p_mw': self._min_p_spin.value(),
            'max_p_mw': self._max_p_spin.value(),
            'min_q_mvar': self._min_q_spin.value(),
            'max_q_mvar': self._max_q_spin.value(),
            'cost_a': self._cost_a_spin.value(),
            'cost_b': self._cost_b_spin.value(),
            'cost_c': self._cost_c_spin.value(),
            'in_service': self._in_service_check.isChecked()
        }
    
    def _on_save(self):
        """Handle save button click."""
        data = self.get_data()
        
        # Validate
        if data['type'] == 'gen':
            is_valid, error = validate_generator_data(
                bus=data['bus'],
                p_mw=data['p_mw'],
                vm_pu=data['vm_pu'],
                min_p_mw=data['min_p_mw'],
                max_p_mw=data['max_p_mw'],
                min_q_mvar=data['min_q_mvar'],
                max_q_mvar=data['max_q_mvar']
            )
            
            if not is_valid:
                QMessageBox.warning(self, "Validation Error", error)
                return
        
        # Add generator index if editing
        if self._gen_idx is not None:
            data['idx'] = self._gen_idx
            data['is_ext_grid'] = self._is_ext_grid
        
        self.gen_saved.emit(data)
    
    def _on_delete(self):
        """Handle delete button click."""
        if self._gen_idx is None:
            return
        
        reply = QMessageBox.question(
            self, "Confirm Delete",
            f"Are you sure you want to delete {'External Grid' if self._is_ext_grid else 'Generator'} {self._gen_idx}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.gen_deleted.emit(self._gen_idx, self._is_ext_grid)
            self.clear()
