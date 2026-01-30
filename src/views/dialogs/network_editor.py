"""Power Flow Analyzer - Network Editor Dialog"""

from typing import Optional, Callable
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QSplitter,
    QTreeWidget, QTreeWidgetItem, QStackedWidget,
    QPushButton, QLabel, QMessageBox, QWidget
)
from PyQt6.QtCore import Qt, pyqtSignal

from ...models.network import NetworkModel
from ..components import BusEditor, LineEditor, TransformerEditor, GeneratorEditor, LoadEditor


class NetworkEditorDialog(QDialog):
    """Dialog for editing network components."""
    
    network_changed = pyqtSignal()  # Emitted when network is modified
    
    def __init__(self, network: NetworkModel, parent=None):
        super().__init__(parent)
        self._network = network
        self._setup_ui()
        self._populate_tree()
    
    def _setup_ui(self):
        """Setup the dialog UI."""
        self.setWindowTitle("Network Editor")
        self.setMinimumSize(900, 700)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        
        # Main splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left: Tree view
        left_widget = self._create_tree_panel()
        splitter.addWidget(left_widget)
        
        # Right: Editor stack
        right_widget = self._create_editor_panel()
        splitter.addWidget(right_widget)
        
        splitter.setSizes([300, 600])
        layout.addWidget(splitter)
        
        # Bottom buttons
        btn_layout = QHBoxLayout()
        
        self._close_btn = QPushButton("Close")
        self._close_btn.clicked.connect(self.accept)
        btn_layout.addStretch()
        btn_layout.addWidget(self._close_btn)
        
        layout.addLayout(btn_layout)
    
    def _create_tree_panel(self) -> QHBoxLayout:
        """Create the tree panel with component list."""
        panel = QVBoxLayout()
        
        # Title
        panel.addWidget(QLabel("Network Components"))
        
        # Tree widget
        self._tree = QTreeWidget()
        self._tree.setHeaderHidden(True)
        self._tree.currentItemChanged.connect(self._on_tree_selection)
        panel.addWidget(self._tree)
        
        # Quick add buttons
        btn_layout = QHBoxLayout()
        
        self._add_bus_btn = QPushButton("+ Bus")
        self._add_bus_btn.clicked.connect(lambda: self._show_editor('bus'))
        btn_layout.addWidget(self._add_bus_btn)
        
        self._add_line_btn = QPushButton("+ Line")
        self._add_line_btn.clicked.connect(lambda: self._show_editor('line'))
        btn_layout.addWidget(self._add_line_btn)
        
        panel.addLayout(btn_layout)
        
        widget = QWidget()
        widget.setLayout(panel)
        return widget
    
    def _create_editor_panel(self) -> QWidget:
        """Create the editor panel with stacked editors."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Stack widget for different editors
        self._editor_stack = QStackedWidget()
        
        # Bus editor
        self._bus_editor = BusEditor()
        self._bus_editor.bus_saved.connect(self._on_bus_saved)
        self._bus_editor.bus_deleted.connect(self._on_bus_deleted)
        self._editor_stack.addWidget(self._bus_editor)
        
        # Line editor
        self._line_editor = LineEditor()
        self._line_editor.line_saved.connect(self._on_line_saved)
        self._line_editor.line_deleted.connect(self._on_line_deleted)
        self._editor_stack.addWidget(self._line_editor)
        
        # Transformer editor
        self._trafo_editor = TransformerEditor()
        self._trafo_editor.trafo_saved.connect(self._on_trafo_saved)
        self._trafo_editor.trafo_deleted.connect(self._on_trafo_deleted)
        self._editor_stack.addWidget(self._trafo_editor)
        
        # Generator editor
        self._gen_editor = GeneratorEditor()
        self._gen_editor.gen_saved.connect(self._on_gen_saved)
        self._gen_editor.gen_deleted.connect(self._on_gen_deleted)
        self._editor_stack.addWidget(self._gen_editor)
        
        # Load editor
        self._load_editor = LoadEditor()
        self._load_editor.load_saved.connect(self._on_load_saved)
        self._load_editor.load_deleted.connect(self._on_load_deleted)
        self._editor_stack.addWidget(self._load_editor)
        
        layout.addWidget(self._editor_stack)
        return panel
    
    def _populate_tree(self):
        """Populate the tree with network components."""
        self._tree.clear()
        
        # Buses
        buses_item = QTreeWidgetItem(["🔌 Buses"])
        self._tree.addTopLevelItem(buses_item)
        buses = self._network.get_all_buses()
        for idx, row in buses.iterrows():
            name = row.get('name', f'Bus {idx}')
            item = QTreeWidgetItem([f"  {idx}: {name}"])
            item.setData(0, Qt.ItemDataRole.UserRole, ('bus', idx))
            buses_item.addChild(item)
        
        # Lines
        lines_item = QTreeWidgetItem(["⚡ Lines"])
        self._tree.addTopLevelItem(lines_item)
        lines = self._network.get_all_lines()
        for idx, row in lines.iterrows():
            name = row.get('name', f'Line {idx}')
            from_bus = row.get('from_bus', 0)
            to_bus = row.get('to_bus', 0)
            item = QTreeWidgetItem([f"  {idx}: {from_bus}-{to_bus}"])
            item.setData(0, Qt.ItemDataRole.UserRole, ('line', idx))
            lines_item.addChild(item)
        
        # Transformers
        trafos_item = QTreeWidgetItem(["🔄 Transformers"])
        self._tree.addTopLevelItem(trafos_item)
        trafos = self._network.get_all_transformers()
        for idx, row in trafos.iterrows():
            name = row.get('name', f'Trafo {idx}')
            item = QTreeWidgetItem([f"  {idx}: {name}"])
            item.setData(0, Qt.ItemDataRole.UserRole, ('trafo', idx))
            trafos_item.addChild(item)
        
        # Generators
        gens_item = QTreeWidgetItem(["⚙️ Generators"])
        self._tree.addTopLevelItem(gens_item)
        gens = self._network.get_all_generators()
        for idx, row in gens.iterrows():
            name = row.get('name', f'Gen {idx}')
            item = QTreeWidgetItem([f"  {idx}: {name}"])
            item.setData(0, Qt.ItemDataRole.UserRole, ('gen', idx))
            gens_item.addChild(item)
        
        # External Grids
        ext_grids = self._network.get_all_ext_grids()
        for idx, row in ext_grids.iterrows():
            name = row.get('name', f'Ext Grid {idx}')
            item = QTreeWidgetItem([f"  {idx}: {name} (Slack)"])
            item.setData(0, Qt.ItemDataRole.UserRole, ('ext_grid', idx))
            gens_item.addChild(item)
        
        # Loads
        loads_item = QTreeWidgetItem(["📦 Loads"])
        self._tree.addTopLevelItem(loads_item)
        loads = self._network.get_all_loads()
        for idx, row in loads.iterrows():
            name = row.get('name', f'Load {idx}')
            item = QTreeWidgetItem([f"  {idx}: {name}"])
            item.setData(0, Qt.ItemDataRole.UserRole, ('load', idx))
            loads_item.addChild(item)
        
        self._tree.expandAll()
    
    def _on_tree_selection(self, current: QTreeWidgetItem, previous: QTreeWidgetItem):
        """Handle tree selection change."""
        if current is None:
            return
        
        data = current.data(0, Qt.ItemDataRole.UserRole)
        if data is None:
            return
        
        comp_type, idx = data
        
        if comp_type == 'bus':
            bus_data = self._network.get_bus_data(idx)
            self._bus_editor.load_bus(idx, bus_data)
            self._editor_stack.setCurrentWidget(self._bus_editor)
        elif comp_type == 'line':
            lines = self._network.get_all_lines()
            line_data = lines.loc[idx].to_dict()
            bus_list = [(idx, row['name']) for idx, row in self._network.get_all_buses().iterrows()]
            self._line_editor.update_bus_list(bus_list)
            self._line_editor.load_line(idx, line_data)
            self._editor_stack.setCurrentWidget(self._line_editor)
        elif comp_type == 'trafo':
            trafos = self._network.get_all_transformers()
            trafo_data = trafos.loc[idx].to_dict()
            bus_list = [(idx, row['name']) for idx, row in self._network.get_all_buses().iterrows()]
            self._trafo_editor.update_bus_list(bus_list)
            self._trafo_editor.load_transformer(idx, trafo_data)
            self._editor_stack.setCurrentWidget(self._trafo_editor)
        elif comp_type == 'gen':
            gens = self._network.get_all_generators()
            gen_data = gens.loc[idx].to_dict()
            bus_list = [(idx, row['name']) for idx, row in self._network.get_all_buses().iterrows()]
            self._gen_editor.update_bus_list(bus_list)
            self._gen_editor.load_generator(idx, gen_data, is_ext_grid=False)
            self._editor_stack.setCurrentWidget(self._gen_editor)
        elif comp_type == 'ext_grid':
            ext_grids = self._network.get_all_ext_grids()
            grid_data = ext_grids.loc[idx].to_dict()
            bus_list = [(idx, row['name']) for idx, row in self._network.get_all_buses().iterrows()]
            self._gen_editor.update_bus_list(bus_list)
            self._gen_editor.load_generator(idx, grid_data, is_ext_grid=True)
            self._editor_stack.setCurrentWidget(self._gen_editor)
        elif comp_type == 'load':
            loads = self._network.get_all_loads()
            load_data = loads.loc[idx].to_dict()
            bus_list = [(idx, row['name']) for idx, row in self._network.get_all_buses().iterrows()]
            self._load_editor.update_bus_list(bus_list)
            self._load_editor.load_load(idx, load_data)
            self._editor_stack.setCurrentWidget(self._load_editor)
    
    def _show_editor(self, editor_type: str):
        """Show specific editor for adding new component."""
        bus_list = [(idx, row['name']) for idx, row in self._network.get_all_buses().iterrows()]
        
        if editor_type == 'bus':
            self._bus_editor.clear()
            self._editor_stack.setCurrentWidget(self._bus_editor)
        elif editor_type == 'line':
            self._line_editor.clear()
            self._line_editor.update_bus_list(bus_list)
            self._editor_stack.setCurrentWidget(self._line_editor)
        elif editor_type == 'trafo':
            self._trafo_editor.clear()
            self._trafo_editor.update_bus_list(bus_list)
            self._editor_stack.setCurrentWidget(self._trafo_editor)
        elif editor_type == 'gen':
            self._gen_editor.clear()
            self._gen_editor.update_bus_list(bus_list)
            self._editor_stack.setCurrentWidget(self._gen_editor)
        elif editor_type == 'load':
            self._load_editor.clear()
            self._load_editor.update_bus_list(bus_list)
            self._editor_stack.setCurrentWidget(self._load_editor)
    
    # ==================== Save Handlers ====================
    
    def _on_bus_saved(self, data: dict):
        """Handle bus saved."""
        try:
            if 'idx' in data:
                # Update existing bus
                self._network.update_bus(data['idx'], **{
                    'name': data['name'],
                    'vn_kv': data['vn_kv'],
                    'type': data['type'],
                    'max_vm_pu': data['max_vm_pu'],
                    'min_vm_pu': data['min_vm_pu'],
                    'in_service': data['in_service']
                })
            else:
                # Add new bus
                idx = self._network.add_bus(
                    name=data['name'],
                    vn_kv=data['vn_kv'],
                    bus_type=data['type'],
                    zone=data['zone'],
                    in_service=data['in_service'],
                    max_vm_pu=data['max_vm_pu'],
                    min_vm_pu=data['min_vm_pu']
                )
                self._bus_editor.load_bus(idx, self._network.get_bus_data(idx))
            
            self._populate_tree()
            self.network_changed.emit()
            QMessageBox.information(self, "Success", "Bus saved successfully")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save bus: {e}")
    
    def _on_bus_deleted(self, idx: int):
        """Handle bus deleted."""
        try:
            self._network.delete_bus(idx)
            self._populate_tree()
            self.network_changed.emit()
            QMessageBox.information(self, "Success", "Bus deleted successfully")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to delete bus: {e}")
    
    def _on_line_saved(self, data: dict):
        """Handle line saved."""
        try:
            if 'idx' in data:
                # Update existing line
                self._network.update_line(data['idx'], **{
                    'name': data['name'],
                    'from_bus': data['from_bus'],
                    'to_bus': data['to_bus'],
                    'length_km': data['length_km'],
                    'r_ohm_per_km': data['r_ohm_per_km'],
                    'x_ohm_per_km': data['x_ohm_per_km'],
                    'c_nf_per_km': data['c_nf_per_km'],
                    'max_i_ka': data['max_i_ka'],
                    'in_service': data['in_service']
                })
            else:
                # Add new line
                idx = self._network.add_line(
                    from_bus=data['from_bus'],
                    to_bus=data['to_bus'],
                    length_km=data['length_km'],
                    r_ohm_per_km=data['r_ohm_per_km'],
                    x_ohm_per_km=data['x_ohm_per_km'],
                    c_nf_per_km=data['c_nf_per_km'],
                    max_i_ka=data['max_i_ka'],
                    name=data['name'],
                    in_service=data['in_service']
                )
                lines = self._network.get_all_lines()
                self._line_editor.load_line(idx, lines.loc[idx].to_dict())
            
            self._populate_tree()
            self.network_changed.emit()
            QMessageBox.information(self, "Success", "Line saved successfully")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save line: {e}")
    
    def _on_line_deleted(self, idx: int):
        """Handle line deleted."""
        try:
            self._network.delete_line(idx)
            self._populate_tree()
            self.network_changed.emit()
            QMessageBox.information(self, "Success", "Line deleted successfully")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to delete line: {e}")
    
    def _on_trafo_saved(self, data: dict):
        """Handle transformer saved."""
        try:
            if 'idx' in data:
                # Transformers can't be easily updated - need to delete and recreate
                QMessageBox.information(self, "Info", "Please delete and recreate transformer to modify")
                return
            else:
                # Add new transformer
                idx = self._network.add_transformer(
                    hv_bus=data['hv_bus'],
                    lv_bus=data['lv_bus'],
                    sn_mva=data['sn_mva'],
                    vn_hv_kv=data['vn_hv_kv'],
                    vn_lv_kv=data['vn_lv_kv'],
                    vk_percent=data['vk_percent'],
                    vkr_percent=data['vkr_percent'],
                    name=data['name'],
                    tap_pos=data['tap_pos'],
                    in_service=data['in_service']
                )
                trafos = self._network.get_all_transformers()
                self._trafo_editor.load_transformer(idx, trafos.loc[idx].to_dict())
            
            self._populate_tree()
            self.network_changed.emit()
            QMessageBox.information(self, "Success", "Transformer saved successfully")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save transformer: {e}")
    
    def _on_trafo_deleted(self, idx: int):
        """Handle transformer deleted."""
        try:
            self._network.delete_transformer(idx)
            self._populate_tree()
            self.network_changed.emit()
            QMessageBox.information(self, "Success", "Transformer deleted successfully")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to delete transformer: {e}")
    
    def _on_gen_saved(self, data: dict):
        """Handle generator saved."""
        try:
            if 'idx' in data:
                # Update can be complex - simplify by notifying user
                QMessageBox.information(self, "Info", "Please delete and recreate generator to modify")
                return
            else:
                # Add new generator
                idx = self._network.add_generator(
                    bus=data['bus'],
                    p_mw=data['p_mw'],
                    vm_pu=data['vm_pu'],
                    name=data['name'],
                    min_p_mw=data['min_p_mw'],
                    max_p_mw=data['max_p_mw'],
                    min_q_mvar=data['min_q_mvar'],
                    max_q_mvar=data['max_q_mvar'],
                    in_service=data['in_service'],
                    slack=(data['type'] == 'ext_grid')
                )
                
                if data['type'] == 'ext_grid':
                    ext_grids = self._network.get_all_ext_grids()
                    self._gen_editor.load_generator(idx, ext_grids.loc[idx].to_dict(), is_ext_grid=True)
                else:
                    gens = self._network.get_all_generators()
                    self._gen_editor.load_generator(idx, gens.loc[idx].to_dict(), is_ext_grid=False)
            
            self._populate_tree()
            self.network_changed.emit()
            QMessageBox.information(self, "Success", "Generator saved successfully")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save generator: {e}")
    
    def _on_gen_deleted(self, idx: int, is_ext_grid: bool):
        """Handle generator deleted."""
        try:
            self._network.delete_generator(idx, is_ext_grid=is_ext_grid)
            self._populate_tree()
            self.network_changed.emit()
            QMessageBox.information(self, "Success", "Generator deleted successfully")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to delete generator: {e}")
    
    def _on_load_saved(self, data: dict):
        """Handle load saved."""
        try:
            if 'idx' in data:
                # Simplify update
                QMessageBox.information(self, "Info", "Please delete and recreate load to modify")
                return
            else:
                # Add new load
                idx = self._network.add_load(
                    bus=data['bus'],
                    p_mw=data['p_mw'],
                    q_mvar=data['q_mvar'],
                    name=data['name'],
                    in_service=data['in_service']
                )
                loads = self._network.get_all_loads()
                self._load_editor.load_load(idx, loads.loc[idx].to_dict())
            
            self._populate_tree()
            self.network_changed.emit()
            QMessageBox.information(self, "Success", "Load saved successfully")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save load: {e}")
    
    def _on_load_deleted(self, idx: int):
        """Handle load deleted."""
        try:
            self._network.delete_load(idx)
            self._populate_tree()
            self.network_changed.emit()
            QMessageBox.information(self, "Success", "Load deleted successfully")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to delete load: {e}")
