"""Power Flow Analyzer - Load Editor Component"""

from typing import Optional, List
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QComboBox, QDoubleSpinBox, QCheckBox,
    QPushButton, QLabel, QMessageBox, QGroupBox
)
from PyQt6.QtCore import pyqtSignal

from ...utils.validators import validate_load_data


class LoadEditor(QWidget):
    """Editor widget for load data."""
    
    load_saved = pyqtSignal(dict)  # Emitted when load is saved
    load_deleted = pyqtSignal(int)  # Emitted when load is deleted
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._load_idx: Optional[int] = None
        self._bus_list: List[tuple] = []
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup the editor UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Title
        self._title_label = QLabel("Add New Load")
        self._title_label.setObjectName("title")
        layout.addWidget(self._title_label)
        
        # Form
        form_group = QGroupBox("Load Properties")
        form_layout = QFormLayout(form_group)
        
        # Name
        self._name_edit = QLineEdit()
        self._name_edit.setPlaceholderText("Enter load name")
        form_layout.addRow("Name:", self._name_edit)
        
        # Bus
        self._bus_combo = QComboBox()
        form_layout.addRow("Bus:", self._bus_combo)
        
        # Load Type
        self._type_combo = QComboBox()
        self._type_combo.addItem("Constant Power", "PQ")
        self._type_combo.addItem("Constant Current", "I")
        self._type_combo.addItem("Constant Impedance", "Z")
        self._type_combo.setCurrentIndex(0)
        form_layout.addRow("Load Type:", self._type_combo)
        
        # Active Power (MW)
        self._p_spin = QDoubleSpinBox()
        self._p_spin.setRange(-10000, 10000)
        self._p_spin.setValue(50)
        self._p_spin.setDecimals(2)
        self._p_spin.setSuffix(" MW")
        form_layout.addRow("Active Power (P):", self._p_spin)
        
        # Reactive Power (MVAR)
        self._q_spin = QDoubleSpinBox()
        self._q_spin.setRange(-10000, 10000)
        self._q_spin.setValue(10)
        self._q_spin.setDecimals(2)
        self._q_spin.setSuffix(" MVAR")
        form_layout.addRow("Reactive Power (Q):", self._q_spin)
        
        # Scaling
        self._scale_spin = QDoubleSpinBox()
        self._scale_spin.setRange(-100, 1000)
        self._scale_spin.setValue(1.0)
        self._scale_spin.setDecimals(4)
        self._scale_spin.setSingleStep(0.1)
        form_layout.addRow("Scaling Factor:", self._scale_spin)
        
        # Controllable (for OPF)
        self._controllable_check = QCheckBox("Controllable (for OPF)")
        self._controllable_check.setChecked(False)
        form_layout.addRow(self._controllable_check)
        
        # In Service
        self._in_service_check = QCheckBox("In Service")
        self._in_service_check.setChecked(True)
        form_layout.addRow(self._in_service_check)
        
        layout.addWidget(form_group)
        
        # Quick Values Group
        quick_group = QGroupBox("Quick Values")
        quick_layout = QHBoxLayout(quick_group)
        
        self._load10_btn = QPushButton("10 MW")
        self._load10_btn.clicked.connect(lambda: self._p_spin.setValue(10))
        quick_layout.addWidget(self._load10_btn)
        
        self._load50_btn = QPushButton("50 MW")
        self._load50_btn.clicked.connect(lambda: self._p_spin.setValue(50))
        quick_layout.addWidget(self._load50_btn)
        
        self._load100_btn = QPushButton("100 MW")
        self._load100_btn.clicked.connect(lambda: self._p_spin.setValue(100))
        quick_layout.addWidget(self._load100_btn)
        
        self._load200_btn = QPushButton("200 MW")
        self._load200_btn.clicked.connect(lambda: self._p_spin.setValue(200))
        quick_layout.addWidget(self._load200_btn)
        
        layout.addWidget(quick_group)
        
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
        
        self._bus_combo.clear()
        
        for idx, name in buses:
            display = f"{idx}: {name}" if name else f"Bus {idx}"
            self._bus_combo.addItem(display, idx)
    
    def load_load(self, load_idx: int, load_data: dict):
        """Load load data into the editor."""
        self._load_idx = load_idx
        self._title_label.setText(f"Edit Load {load_idx}")
        
        self._name_edit.setText(load_data.get('name', ''))
        
        bus = load_data.get('bus', 0)
        bus_idx = self._bus_combo.findData(bus)
        if bus_idx >= 0:
            self._bus_combo.setCurrentIndex(bus_idx)
        
        self._p_spin.setValue(load_data.get('p_mw', 0))
        self._q_spin.setValue(load_data.get('q_mvar', 0))
        self._scale_spin.setValue(load_data.get('scaling', 1.0))
        self._controllable_check.setChecked(load_data.get('controllable', False))
        self._in_service_check.setChecked(load_data.get('in_service', True))
        
        self._delete_btn.setEnabled(True)
    
    def clear(self):
        """Clear the editor."""
        self._load_idx = None
        self._title_label.setText("Add New Load")
        
        self._name_edit.clear()
        if self._bus_combo.count() > 0:
            self._bus_combo.setCurrentIndex(0)
        
        self._type_combo.setCurrentIndex(0)
        self._p_spin.setValue(50)
        self._q_spin.setValue(10)
        self._scale_spin.setValue(1.0)
        self._controllable_check.setChecked(False)
        self._in_service_check.setChecked(True)
        
        self._delete_btn.setEnabled(False)
    
    def get_data(self) -> dict:
        """Get current form data."""
        return {
            'name': self._name_edit.text().strip(),
            'bus': self._bus_combo.currentData(),
            'type': self._type_combo.currentData(),
            'p_mw': self._p_spin.value(),
            'q_mvar': self._q_spin.value(),
            'scaling': self._scale_spin.value(),
            'controllable': self._controllable_check.isChecked(),
            'in_service': self._in_service_check.isChecked()
        }
    
    def _on_save(self):
        """Handle save button click."""
        data = self.get_data()
        
        # Validate
        is_valid, error = validate_load_data(
            bus=data['bus'],
            p_mw=data['p_mw'],
            q_mvar=data['q_mvar']
        )
        
        if not is_valid:
            QMessageBox.warning(self, "Validation Error", error)
            return
        
        # Add load index if editing
        if self._load_idx is not None:
            data['idx'] = self._load_idx
        
        self.load_saved.emit(data)
    
    def _on_delete(self):
        """Handle delete button click."""
        if self._load_idx is None:
            return
        
        reply = QMessageBox.question(
            self, "Confirm Delete",
            f"Are you sure you want to delete Load {self._load_idx}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.load_deleted.emit(self._load_idx)
            self.clear()
