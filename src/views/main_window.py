"""Power Flow Analyzer - Main Window"""

import sys
from pathlib import Path
from typing import Optional

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QSplitter, QTabWidget, QTreeWidget, QTreeWidgetItem,
    QTableWidget, QTableWidgetItem, QLabel, QPushButton,
    QToolBar, QStatusBar, QMessageBox, QFileDialog,
    QGroupBox, QFormLayout, QComboBox, QDoubleSpinBox,
    QSpinBox, QCheckBox, QHeaderView, QFrame
)
from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtGui import QAction, QIcon, QFont

from ..models.network import NetworkModel, PowerFlowSettings, PowerFlowResults
from ..controllers.powerflow import PowerFlowController
from ..utils.constants import APP_NAME, APP_VERSION, PF_ALGORITHMS
from ..utils.helpers import load_stylesheet, format_power, format_voltage, format_angle, format_percent


class MainWindow(QMainWindow):
    """Main application window."""
    
    network_changed = pyqtSignal()
    results_updated = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        
        self._network = NetworkModel()
        self._pf_controller = PowerFlowController(self._network)
        self._setup_ui()
        self._setup_menu()
        self._setup_toolbar()
        self._setup_statusbar()
        self._apply_theme()
        self._connect_signals()
        
        # Load IEEE 14-bus as default
        self._load_ieee14()
    
    def _setup_ui(self):
        """Setup the main UI layout."""
        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION}")
        self.setMinimumSize(1200, 800)
        self.resize(1400, 900)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout with splitter
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(8)
        
        # Create main splitter
        self._main_splitter = QSplitter(Qt.Orientation.Horizontal)
        main_layout.addWidget(self._main_splitter)
        
        # Left panel (Network tree + Settings)
        left_panel = self._create_left_panel()
        self._main_splitter.addWidget(left_panel)
        
        # Right panel (Diagram + Results)
        right_panel = self._create_right_panel()
        self._main_splitter.addWidget(right_panel)
        
        # Set splitter sizes
        self._main_splitter.setSizes([300, 1100])
    
    def _create_left_panel(self) -> QWidget:
        """Create the left panel with network tree and settings."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        
        # Network tree
        tree_group = QGroupBox("Network Components")
        tree_layout = QVBoxLayout(tree_group)
        
        self._network_tree = QTreeWidget()
        self._network_tree.setHeaderLabels(["Component", "Count"])
        self._network_tree.setColumnWidth(0, 180)
        tree_layout.addWidget(self._network_tree)
        
        layout.addWidget(tree_group, stretch=2)
        
        # Settings panel
        settings_group = QGroupBox("Power Flow Settings")
        settings_layout = QFormLayout(settings_group)
        
        # Algorithm selection
        self._algo_combo = QComboBox()
        for key, value in PF_ALGORITHMS.items():
            self._algo_combo.addItem(value, key)
        settings_layout.addRow("Algorithm:", self._algo_combo)
        
        # Tolerance
        self._tol_spin = QDoubleSpinBox()
        self._tol_spin.setDecimals(8)
        self._tol_spin.setRange(1e-10, 1e-2)
        self._tol_spin.setValue(1e-6)
        self._tol_spin.setSingleStep(1e-7)
        settings_layout.addRow("Tolerance:", self._tol_spin)
        
        # Max iterations
        self._iter_spin = QSpinBox()
        self._iter_spin.setRange(1, 500)
        self._iter_spin.setValue(50)
        settings_layout.addRow("Max Iterations:", self._iter_spin)
        
        # Enforce Q limits
        self._q_limits_check = QCheckBox("Enforce Q Limits")
        self._q_limits_check.setChecked(True)
        settings_layout.addRow(self._q_limits_check)
        
        layout.addWidget(settings_group)
        
        # Run button
        self._run_btn = QPushButton("▶ Run Power Flow")
        self._run_btn.setMinimumHeight(40)
        self._run_btn.clicked.connect(self._run_power_flow)
        layout.addWidget(self._run_btn)
        
        return panel
    
    def _create_right_panel(self) -> QWidget:
        """Create the right panel with diagram and results."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        
        # Vertical splitter for diagram and results
        splitter = QSplitter(Qt.Orientation.Vertical)
        
        # Top: Diagram placeholder
        diagram_group = QGroupBox("Network Diagram")
        diagram_layout = QVBoxLayout(diagram_group)
        
        self._diagram_label = QLabel("Network diagram will be displayed here")
        self._diagram_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._diagram_label.setStyleSheet("color: #6c7086; font-style: italic;")
        self._diagram_label.setMinimumHeight(300)
        diagram_layout.addWidget(self._diagram_label)
        
        splitter.addWidget(diagram_group)
        
        # Bottom: Results tabs
        results_group = QGroupBox("Results")
        results_layout = QVBoxLayout(results_group)
        
        self._results_tabs = QTabWidget()
        
        # Bus results tab
        self._bus_table = self._create_results_table(['Bus', 'V (pu)', 'δ (°)', 'P (MW)', 'Q (MVAR)'])
        self._results_tabs.addTab(self._bus_table, "Bus")
        
        # Line results tab
        self._line_table = self._create_results_table(['Line', 'From', 'To', 'P (MW)', 'Q (MVAR)', 'Loading (%)'])
        self._results_tabs.addTab(self._line_table, "Line")
        
        # Generator results tab
        self._gen_table = self._create_results_table(['Generator', 'Bus', 'P (MW)', 'Q (MVAR)'])
        self._results_tabs.addTab(self._gen_table, "Generator")
        
        # Summary tab
        self._summary_widget = self._create_summary_widget()
        self._results_tabs.addTab(self._summary_widget, "Summary")
        
        results_layout.addWidget(self._results_tabs)
        splitter.addWidget(results_group)
        
        # Set splitter sizes
        splitter.setSizes([400, 400])
        
        layout.addWidget(splitter)
        
        return panel
    
    def _create_results_table(self, headers: list) -> QTableWidget:
        """Create a results table with given headers."""
        table = QTableWidget()
        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setAlternatingRowColors(True)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.horizontalHeader().setStretchLastSection(True)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        return table
    
    def _create_summary_widget(self) -> QWidget:
        """Create the summary widget."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Status label
        self._status_label = QLabel("No results available")
        self._status_label.setObjectName("title")
        layout.addWidget(self._status_label)
        
        # Summary labels
        form_layout = QFormLayout()
        
        self._gen_p_label = QLabel("-")
        self._gen_q_label = QLabel("-")
        self._load_p_label = QLabel("-")
        self._load_q_label = QLabel("-")
        self._loss_p_label = QLabel("-")
        self._loss_q_label = QLabel("-")
        
        form_layout.addRow("Total Generation (P):", self._gen_p_label)
        form_layout.addRow("Total Generation (Q):", self._gen_q_label)
        form_layout.addRow("Total Load (P):", self._load_p_label)
        form_layout.addRow("Total Load (Q):", self._load_q_label)
        form_layout.addRow("Total Losses (P):", self._loss_p_label)
        form_layout.addRow("Total Losses (Q):", self._loss_q_label)
        
        layout.addLayout(form_layout)
        layout.addStretch()
        
        return widget
    
    def _setup_menu(self):
        """Setup the menu bar."""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("File")
        
        new_action = QAction("New Network", self)
        new_action.setShortcut("Ctrl+N")
        new_action.triggered.connect(self._new_network)
        file_menu.addAction(new_action)
        
        open_action = QAction("Open...", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self._open_file)
        file_menu.addAction(open_action)
        
        save_action = QAction("Save", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self._save_file)
        file_menu.addAction(save_action)
        
        save_as_action = QAction("Save As...", self)
        save_as_action.setShortcut("Ctrl+Shift+S")
        save_as_action.triggered.connect(self._save_file_as)
        file_menu.addAction(save_as_action)
        
        file_menu.addSeparator()
        
        load_ieee14_action = QAction("Load IEEE 14-Bus", self)
        load_ieee14_action.triggered.connect(self._load_ieee14)
        file_menu.addAction(load_ieee14_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("Exit", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Edit menu
        edit_menu = menubar.addMenu("Edit")
        
        network_editor_action = QAction("Network Editor...", self)
        network_editor_action.setShortcut("Ctrl+E")
        network_editor_action.triggered.connect(self._open_network_editor)
        edit_menu.addAction(network_editor_action)
        
        # Calculate menu
        calc_menu = menubar.addMenu("Calculate")
        
        run_pf_action = QAction("Run Power Flow", self)
        run_pf_action.setShortcut("F5")
        run_pf_action.triggered.connect(self._run_power_flow)
        calc_menu.addAction(run_pf_action)
        
        run_fault_action = QAction("Run Fault Analysis", self)
        run_fault_action.setShortcut("F6")
        run_fault_action.triggered.connect(self._run_fault_analysis)
        calc_menu.addAction(run_fault_action)
        
        run_opf_action = QAction("Run Optimal Power Flow", self)
        run_opf_action.setShortcut("F7")
        run_opf_action.triggered.connect(self._run_opf)
        calc_menu.addAction(run_opf_action)
        
        # Export menu
        export_menu = menubar.addMenu("Export")
        
        export_excel_action = QAction("Export to Excel...", self)
        export_excel_action.triggered.connect(self._export_excel)
        export_menu.addAction(export_excel_action)
        
        export_pdf_action = QAction("Export to PDF...", self)
        export_pdf_action.triggered.connect(self._export_pdf)
        export_menu.addAction(export_pdf_action)
        
        # Help menu
        help_menu = menubar.addMenu("Help")
        
        about_action = QAction("About", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)
    
    def _setup_toolbar(self):
        """Setup the toolbar."""
        toolbar = QToolBar("Main Toolbar")
        toolbar.setMovable(False)
        toolbar.setIconSize(QSize(24, 24))
        self.addToolBar(toolbar)
        
        # Add toolbar buttons
        new_btn = QPushButton("📄 New")
        new_btn.clicked.connect(self._new_network)
        toolbar.addWidget(new_btn)
        
        open_btn = QPushButton("📂 Open")
        open_btn.clicked.connect(self._open_file)
        toolbar.addWidget(open_btn)
        
        save_btn = QPushButton("💾 Save")
        save_btn.clicked.connect(self._save_file)
        toolbar.addWidget(save_btn)
        
        toolbar.addSeparator()
        
        run_btn = QPushButton("▶ Run")
        run_btn.clicked.connect(self._run_power_flow)
        toolbar.addWidget(run_btn)
        
        fault_btn = QPushButton("⚡ Fault")
        fault_btn.clicked.connect(self._run_fault_analysis)
        toolbar.addWidget(fault_btn)
        
        opf_btn = QPushButton("📈 OPF")
        opf_btn.clicked.connect(self._run_opf)
        toolbar.addWidget(opf_btn)
        
        toolbar.addSeparator()
        
        excel_btn = QPushButton("📊 Excel")
        excel_btn.clicked.connect(self._export_excel)
        toolbar.addWidget(excel_btn)
        
        pdf_btn = QPushButton("📄 PDF")
        pdf_btn.clicked.connect(self._export_pdf)
        toolbar.addWidget(pdf_btn)
    
    def _setup_statusbar(self):
        """Setup the status bar."""
        self._statusbar = QStatusBar()
        self.setStatusBar(self._statusbar)
        self._statusbar.showMessage("Ready")
    
    def _apply_theme(self):
        """Apply the dark theme stylesheet."""
        stylesheet = load_stylesheet('dark_theme.qss')
        if stylesheet:
            self.setStyleSheet(stylesheet)
    
    def _connect_signals(self):
        """Connect signals and slots."""
        self.network_changed.connect(self._update_network_tree)
        self.results_updated.connect(self._update_results_display)
    
    def _update_network_tree(self):
        """Update the network tree with current network data."""
        self._network_tree.clear()
        
        summary = self._network.get_network_summary()
        
        # Add items
        buses_item = QTreeWidgetItem(["🔌 Buses", str(summary['buses'])])
        self._network_tree.addTopLevelItem(buses_item)
        
        lines_item = QTreeWidgetItem(["⚡ Lines", str(summary['lines'])])
        self._network_tree.addTopLevelItem(lines_item)
        
        trafos_item = QTreeWidgetItem(["🔄 Transformers", str(summary['transformers'])])
        self._network_tree.addTopLevelItem(trafos_item)
        
        gens_item = QTreeWidgetItem(["⚙️ Generators", str(summary['generators'])])
        self._network_tree.addTopLevelItem(gens_item)
        
        loads_item = QTreeWidgetItem(["📦 Loads", str(summary['loads'])])
        self._network_tree.addTopLevelItem(loads_item)
        
        self._network_tree.expandAll()
    
    def _update_network_results(self):
        """Update network model results from controller."""
        if self._pf_controller.last_settings:
            self._network._results = self._pf_controller.network.results
    
    def _update_results_display(self):
        """Update the results tables and summary."""
        results = self._network.results
        
        if not results or not results.converged:
            self._status_label.setText("❌ Power flow did not converge")
            self._status_label.setStyleSheet("color: #f38ba8;")
            return
        
        # Update status
        self._status_label.setText(f"✅ Converged in {results.iterations} iterations")
        self._status_label.setStyleSheet("color: #a6e3a1;")
        
        # Update bus table
        if results.bus_results is not None:
            self._update_bus_table(results.bus_results)
        
        # Update line table
        if results.line_results is not None:
            self._update_line_table(results.line_results)
        
        # Update summary
        self._gen_p_label.setText(f"{results.total_gen_p_mw:.2f} MW")
        self._gen_q_label.setText(f"{results.total_gen_q_mvar:.2f} MVAR")
        self._load_p_label.setText(f"{results.total_load_p_mw:.2f} MW")
        self._load_q_label.setText(f"{results.total_load_q_mvar:.2f} MVAR")
        self._loss_p_label.setText(f"{results.total_loss_p_mw:.2f} MW ({results.total_loss_p_mw/results.total_gen_p_mw*100:.2f}%)")
        self._loss_q_label.setText(f"{results.total_loss_q_mvar:.2f} MVAR")
    
    def _update_bus_table(self, bus_results):
        """Update the bus results table."""
        self._bus_table.setRowCount(len(bus_results))
        
        for i, (idx, row) in enumerate(bus_results.iterrows()):
            self._bus_table.setItem(i, 0, QTableWidgetItem(str(idx)))
            self._bus_table.setItem(i, 1, QTableWidgetItem(f"{row['vm_pu']:.4f}"))
            self._bus_table.setItem(i, 2, QTableWidgetItem(f"{row['va_degree']:.2f}"))
            self._bus_table.setItem(i, 3, QTableWidgetItem(f"{row['p_mw']:.2f}"))
            self._bus_table.setItem(i, 4, QTableWidgetItem(f"{row['q_mvar']:.2f}"))
    
    def _update_line_table(self, line_results):
        """Update the line results table."""
        self._line_table.setRowCount(len(line_results))
        lines = self._network.get_all_lines()
        
        for i, (idx, row) in enumerate(line_results.iterrows()):
            self._line_table.setItem(i, 0, QTableWidgetItem(str(idx)))
            self._line_table.setItem(i, 1, QTableWidgetItem(str(lines.loc[idx, 'from_bus'])))
            self._line_table.setItem(i, 2, QTableWidgetItem(str(lines.loc[idx, 'to_bus'])))
            self._line_table.setItem(i, 3, QTableWidgetItem(f"{row['p_from_mw']:.2f}"))
            self._line_table.setItem(i, 4, QTableWidgetItem(f"{row['q_from_mvar']:.2f}"))
            self._line_table.setItem(i, 5, QTableWidgetItem(f"{row['loading_percent']:.1f}%"))
    
    # ==================== Action Handlers ====================
    
    def _new_network(self):
        """Create a new network."""
        self._network.new_network()
        self.network_changed.emit()
        self._statusbar.showMessage("New network created")
    
    def _open_file(self):
        """Open a network file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open Network", "", "JSON Files (*.json);;All Files (*)"
        )
        if file_path:
            try:
                self._network.load_from_json(Path(file_path))
                self.network_changed.emit()
                self._statusbar.showMessage(f"Loaded: {file_path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to load file: {e}")
    
    def _save_file(self):
        """Save the current network."""
        if self._network.file_path:
            self._network.save_to_json(self._network.file_path)
            self._statusbar.showMessage(f"Saved: {self._network.file_path}")
        else:
            self._save_file_as()
    
    def _save_file_as(self):
        """Save the network to a new file."""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Network", "", "JSON Files (*.json);;All Files (*)"
        )
        if file_path:
            try:
                self._network.save_to_json(Path(file_path))
                self._statusbar.showMessage(f"Saved: {file_path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to save file: {e}")
    
    def _load_ieee14(self):
        """Load the IEEE 14-bus test case."""
        try:
            self._network.load_ieee14()
            self.network_changed.emit()
            self._statusbar.showMessage("Loaded IEEE 14-Bus System")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load IEEE 14-bus: {e}")
    
    def _run_power_flow(self):
        """Run power flow calculation."""
        # Get settings from UI
        settings = PowerFlowSettings(
            algorithm=self._algo_combo.currentData(),
            tolerance=self._tol_spin.value(),
            max_iterations=self._iter_spin.value(),
            enforce_q_limits=self._q_limits_check.isChecked()
        )
        
        self._statusbar.showMessage("Running power flow...")
        
        try:
            results = self._pf_controller.run(settings)
            
            if results.converged:
                self._statusbar.showMessage(f"Power flow converged in {results.iterations} iterations")
                
                # Check for violations
                violations = self._pf_controller.get_worst_violations(n=3)
                total_violations = (
                    len(violations.get('overvoltage_buses', [])) +
                    len(violations.get('undervoltage_buses', [])) +
                    len(violations.get('overloaded_lines', [])) +
                    len(violations.get('overloaded_trafos', []))
                )
                
                if total_violations > 0:
                    self._statusbar.showMessage(
                        f"Converged ({results.iterations} iters) - {total_violations} violations!"
                    )
            else:
                self._statusbar.showMessage(f"Power flow failed: {results.error_message}")
            
            self._update_network_results()
            self.results_updated.emit()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Power flow failed: {e}")
            self._statusbar.showMessage("Power flow failed")
    
    def _run_fault_analysis(self):
        """Run fault analysis (placeholder)."""
        QMessageBox.information(self, "Info", "Fault Analysis will be implemented in Phase 5")
    
    def _run_opf(self):
        """Run optimal power flow (placeholder)."""
        QMessageBox.information(self, "Info", "Optimal Power Flow will be implemented in Phase 6")
    
    def _export_excel(self):
        """Export results to Excel (placeholder)."""
        QMessageBox.information(self, "Info", "Excel Export will be implemented in Phase 7")
    
    def _export_pdf(self):
        """Export results to PDF (placeholder)."""
        QMessageBox.information(self, "Info", "PDF Export will be implemented in Phase 7")
    
    def _open_network_editor(self):
        """Open the network editor dialog."""
        from .dialogs.network_editor import NetworkEditorDialog
        dialog = NetworkEditorDialog(self._network, self)
        dialog.network_changed.connect(self._on_network_modified)
        dialog.exec()
    
    def _on_network_modified(self):
        """Handle network modification."""
        self.network_changed.emit()
        self._results = None  # Clear results since network changed
        self._update_network_tree()
    
    def _show_about(self):
        """Show about dialog."""
        QMessageBox.about(
            self,
            f"About {APP_NAME}",
            f"""<h2>{APP_NAME}</h2>
            <p>Version {APP_VERSION}</p>
            <p>A professional power flow analysis tool.</p>
            <p>Features:</p>
            <ul>
                <li>Power Flow Analysis (NR, GS, Fast Decoupled)</li>
                <li>Fault Analysis</li>
                <li>Optimal Power Flow</li>
                <li>Excel & PDF Reports</li>
            </ul>
            <p>Built with Python, PyQt6, and pandapower</p>
            """
        )
