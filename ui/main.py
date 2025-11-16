"""
Quantum Ledger v2 - PySide6 Desktop UI
Interactive dashboard for running simulations and viewing results.
"""

import sys
import json
import requests
from pathlib import Path
from typing import Dict, Any, Optional
import logging

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QSpinBox, QDoubleSpinBox,
    QComboBox, QTableWidget, QTableWidgetItem, QTabWidget,
    QFileDialog, QMessageBox, QProgressBar, QTextEdit, QGroupBox,
    QFormLayout, QScrollArea
)
from PySide6.QtCore import Qt, QThread, Signal, QTimer
from PySide6.QtGui import QFont, QColor
from PySide6.QtCharts import QChart, QChartView, QLineSeries
from PySide6.QtCore import QPointF

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Backend API base URL
API_BASE_URL = "http://localhost:8000"


class SimulationWorker(QThread):
    """Worker thread for running simulations."""
    
    finished = Signal(dict)
    error = Signal(str)
    progress = Signal(str)
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__()
        self.config = config
    
    def run(self):
        """Run simulation in background thread."""
        import time
        try:
            self.progress.emit("Starting simulation...")
            
            # Start simulation
            response = requests.post(
                f"{API_BASE_URL}/simulations/run",
                json=self.config,
                timeout=300
            )
            
            if response.status_code == 200:
                result = response.json()
                
                # Simulate progress updates
                for i in range(1, 11):
                    self.progress.emit(f"Simulation in progress... {i*10}%")
                    time.sleep(0.5)
                
                self.progress.emit("Simulation completed!")
                self.finished.emit(result)
            else:
                self.error.emit(f"API error: {response.text}")
        
        except requests.exceptions.ConnectionError:
            self.error.emit("Cannot connect to backend. Is it running on localhost:8000?")
        except Exception as e:
            self.error.emit(f"Error: {str(e)}")


class SummaryWorker(QThread):
    """Worker thread for generating summaries."""
    
    finished = Signal(str)
    error = Signal(str)
    progress = Signal(str)
    
    def __init__(self, run_id: str):
        super().__init__()
        self.run_id = run_id
    
    def run(self):
        """Generate summary in background thread."""
        try:
            self.progress.emit("Generating summary...")
            logger.info(f"SummaryWorker: Sending request to {API_BASE_URL}/summaries/generate for run_id: {self.run_id}")
            
            response = requests.post(
                f"{API_BASE_URL}/summaries/generate",
                json={"run_id": self.run_id, "max_length": 150},
                timeout=120
            )
            
            logger.info(f"SummaryWorker: Response status code: {response.status_code}")
            logger.info(f"SummaryWorker: Response text: {response.text[:200]}")
            
            if response.status_code == 200:
                result = response.json()
                logger.info(f"SummaryWorker: Response JSON keys: {result.keys()}")
                logger.info(f"SummaryWorker: Summary length: {len(result.get('summary', ''))}")
                
                self.progress.emit("Summary generated!")
                summary_text = result.get("summary", "")
                logger.info(f"SummaryWorker: Emitting summary (first 100 chars): {summary_text[:100]}")
                self.finished.emit(summary_text)
            else:
                logger.error(f"SummaryWorker: API error status {response.status_code}: {response.text}")
                self.error.emit(f"API error: {response.text}")
        
        except Exception as e:
            logger.error(f"SummaryWorker: Exception: {type(e).__name__}: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            self.error.emit(f"Error: {str(e)}")


class QuantumLedgerUI(QMainWindow):
    """Main application window for Quantum Ledger v2."""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Quantum Ledger v2 - Financial Simulation Dashboard")
        self.setGeometry(100, 100, 1400, 900)
        
        self.current_run_id = None
        self.simulation_worker = None
        self.summary_worker = None
        
        self._setup_ui()
        self._check_backend_connection()
    
    def _setup_ui(self):
        """Set up the user interface."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout()
        central_widget.setLayout(main_layout)
        
        # Left panel: Configuration
        left_panel = self._create_config_panel()
        main_layout.addWidget(left_panel, 1)
        
        # Right panel: Results and visualization
        right_panel = self._create_results_panel()
        main_layout.addWidget(right_panel, 2)
    
    def _create_config_panel(self) -> QWidget:
        """Create the configuration panel."""
        panel = QWidget()
        layout = QVBoxLayout()
        
        # Title
        title = QLabel("Simulation Configuration")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)
        
        # Configuration form
        form_layout = QFormLayout()
        
        # Simulation name
        self.sim_name_input = QLineEdit("MarketShock")
        form_layout.addRow("Simulation Name:", self.sim_name_input)
        
        # Number of paths
        self.num_paths_input = QSpinBox()
        self.num_paths_input.setMinimum(100)
        self.num_paths_input.setMaximum(1_000_000)
        self.num_paths_input.setValue(10000)
        form_layout.addRow("Number of Paths:", self.num_paths_input)
        
        # Time horizon
        self.time_horizon_input = QSpinBox()
        self.time_horizon_input.setMinimum(1)
        self.time_horizon_input.setMaximum(10000)
        self.time_horizon_input.setValue(252)
        form_layout.addRow("Time Horizon:", self.time_horizon_input)
        
        # Initial values
        self.stock_initial = QDoubleSpinBox()
        self.stock_initial.setValue(100.0)
        form_layout.addRow("Stock Initial Value:", self.stock_initial)
        
        self.bond_initial = QDoubleSpinBox()
        self.bond_initial.setValue(95.0)
        form_layout.addRow("Bond Initial Value:", self.bond_initial)
        
        # Drift rates
        self.stock_drift = QDoubleSpinBox()
        self.stock_drift.setDecimals(4)
        self.stock_drift.setValue(0.07)
        form_layout.addRow("Stock Drift Rate:", self.stock_drift)
        
        self.bond_drift = QDoubleSpinBox()
        self.bond_drift.setDecimals(4)
        self.bond_drift.setValue(0.03)
        form_layout.addRow("Bond Drift Rate:", self.bond_drift)
        
        # Volatilities
        self.stock_vol = QDoubleSpinBox()
        self.stock_vol.setDecimals(4)
        self.stock_vol.setValue(0.15)
        form_layout.addRow("Stock Volatility:", self.stock_vol)
        
        self.bond_vol = QDoubleSpinBox()
        self.bond_vol.setDecimals(4)
        self.bond_vol.setValue(0.05)
        form_layout.addRow("Bond Volatility:", self.bond_vol)
        
        # Correlation
        self.correlation_input = QDoubleSpinBox()
        self.correlation_input.setMinimum(-1.0)
        self.correlation_input.setMaximum(1.0)
        self.correlation_input.setDecimals(2)
        self.correlation_input.setValue(0.2)
        form_layout.addRow("Correlation:", self.correlation_input)
        
        layout.addLayout(form_layout)
        
        # Buttons
        button_layout = QVBoxLayout()
        
        self.load_config_btn = QPushButton("Load Config from JSON")
        self.load_config_btn.clicked.connect(self._load_config_from_file)
        button_layout.addWidget(self.load_config_btn)
        
        self.run_simulation_btn = QPushButton("Run Simulation")
        self.run_simulation_btn.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold; padding: 10px;")
        self.run_simulation_btn.clicked.connect(self._run_simulation)
        button_layout.addWidget(self.run_simulation_btn)
        
        layout.addLayout(button_layout)
        
        # Status
        self.status_label = QLabel("Ready")
        layout.addWidget(self.status_label)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        layout.addStretch()
        
        panel.setLayout(layout)
        return panel
    
    def _create_results_panel(self) -> QWidget:
        """Create the results and visualization panel."""
        panel = QWidget()
        layout = QVBoxLayout()
        
        # Tabs for different views
        tabs = QTabWidget()
        
        # Statistics tab
        stats_widget = self._create_statistics_tab()
        tabs.addTab(stats_widget, "Statistics")
        
        # Summary tab
        summary_widget = self._create_summary_tab()
        tabs.addTab(summary_widget, "Summary")
        
        # History tab
        history_widget = self._create_history_tab()
        tabs.addTab(history_widget, "History")
        
        layout.addWidget(tabs)
        panel.setLayout(layout)
        return panel
    
    def _create_statistics_tab(self) -> QWidget:
        """Create the statistics display tab."""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Results table
        self.results_table = QTableWidget()
        self.results_table.setColumnCount(2)
        self.results_table.setHorizontalHeaderLabels(["Metric", "Value"])
        layout.addWidget(self.results_table)
        
        # Export buttons
        export_layout = QHBoxLayout()
        
        self.export_csv_btn = QPushButton("Export to CSV")
        self.export_csv_btn.clicked.connect(self._export_csv)
        export_layout.addWidget(self.export_csv_btn)
        
        self.export_pdf_btn = QPushButton("Export to PDF")
        self.export_pdf_btn.clicked.connect(self._export_pdf)
        export_layout.addWidget(self.export_pdf_btn)
        
        layout.addLayout(export_layout)
        
        widget.setLayout(layout)
        return widget
    
    def _create_summary_tab(self) -> QWidget:
        """Create the summary tab."""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Generate summary button (at top)
        button_layout = QHBoxLayout()
        
        self.generate_summary_btn = QPushButton("Generate AI Summary")
        self.generate_summary_btn.setStyleSheet("background-color: #2196F3; color: white; font-weight: bold; padding: 10px;")
        self.generate_summary_btn.clicked.connect(self._generate_summary)
        self.generate_summary_btn.setEnabled(False)  # Disabled until simulation runs
        button_layout.addWidget(self.generate_summary_btn)
        
        # Export button
        export_btn = QPushButton("Export Summary as PDF")
        export_btn.setStyleSheet("background-color: #FF9800; color: white; font-weight: bold; padding: 10px;")
        export_btn.clicked.connect(self._export_summary_pdf)
        button_layout.addWidget(export_btn)
        
        layout.addLayout(button_layout)
        
        # Summary text display
        self.summary_text = QTextEdit()
        self.summary_text.setReadOnly(True)
        self.summary_text.setPlaceholderText("Run a simulation and click 'Generate AI Summary' to see results here.")
        layout.addWidget(self.summary_text)
        
        widget.setLayout(layout)
        return widget
    
    def _create_history_tab(self) -> QWidget:
        """Create the simulation history tab."""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # History table
        self.history_table = QTableWidget()
        self.history_table.setColumnCount(4)
        self.history_table.setHorizontalHeaderLabels(["Run ID", "Name", "Date", "Mean Return"])
        self.history_table.itemClicked.connect(self._on_history_selected)
        layout.addWidget(self.history_table)
        
        # Refresh button
        refresh_btn = QPushButton("Refresh History")
        refresh_btn.clicked.connect(self._load_history)
        layout.addWidget(refresh_btn)
        
        widget.setLayout(layout)
        return widget
    
    def _check_backend_connection(self):
        """Check if backend is running."""
        try:
            response = requests.get(f"{API_BASE_URL}/health", timeout=2)
            if response.status_code == 200:
                self.status_label.setText("✓ Connected to backend")
                self.status_label.setStyleSheet("color: green;")
                self._load_history()
            else:
                self._show_connection_error()
        except:
            self._show_connection_error()
    
    def _show_connection_error(self):
        """Show connection error message."""
        self.status_label.setText("✗ Cannot connect to backend")
        self.status_label.setStyleSheet("color: red;")
        QMessageBox.warning(
            self,
            "Backend Connection Error",
            "Cannot connect to backend at localhost:8000.\n\n"
            "Please ensure the backend is running:\n"
            "  uvicorn backend.main:app --reload"
        )
    
    def _load_config_from_file(self):
        """Load configuration from a JSON file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Load Simulation Config",
            "",
            "JSON Files (*.json)"
        )
        
        if not file_path:
            return
        
        try:
            with open(file_path, 'r') as f:
                config = json.load(f)
            
            # Populate form fields
            self.sim_name_input.setText(config.get("simulation_name", ""))
            self.num_paths_input.setValue(config.get("num_paths", 10000))
            self.time_horizon_input.setValue(config.get("time_horizon", 252))
            
            initial = config.get("initial_values", {})
            self.stock_initial.setValue(initial.get("Stock", 100.0))
            self.bond_initial.setValue(initial.get("Bond", 95.0))
            
            drift = config.get("drift_rates", {})
            self.stock_drift.setValue(drift.get("Stock", 0.07))
            self.bond_drift.setValue(drift.get("Bond", 0.03))
            
            vol = config.get("volatilities", {})
            self.stock_vol.setValue(vol.get("Stock", 0.15))
            self.bond_vol.setValue(vol.get("Bond", 0.05))
            
            self.correlation_input.setValue(config.get("correlation", 0.2))
            
            self.status_label.setText("✓ Config loaded from file")
            self.status_label.setStyleSheet("color: green;")
        
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load config: {str(e)}")
    
    def _run_simulation(self):
        """Run a simulation with current configuration."""
        if self.simulation_worker and self.simulation_worker.isRunning():
            QMessageBox.warning(self, "Warning", "Simulation already running")
            return
        
        # Build configuration
        config = {
            "simulation_name": self.sim_name_input.text(),
            "num_paths": self.num_paths_input.value(),
            "time_horizon": self.time_horizon_input.value(),
            "initial_values": {
                "Stock": self.stock_initial.value(),
                "Bond": self.bond_initial.value()
            },
            "drift_rates": {
                "Stock": self.stock_drift.value(),
                "Bond": self.bond_drift.value()
            },
            "volatilities": {
                "Stock": self.stock_vol.value(),
                "Bond": self.bond_vol.value()
            },
            "correlation": self.correlation_input.value()
        }
        
        # Disable button and show progress
        self.run_simulation_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        
        # Run simulation in worker thread
        self.simulation_worker = SimulationWorker(config)
        self.simulation_worker.progress.connect(self._on_simulation_progress)
        self.simulation_worker.finished.connect(self._on_simulation_finished)
        self.simulation_worker.error.connect(self._on_simulation_error)
        self.simulation_worker.start()
    
    def _on_simulation_progress(self, message: str):
        """Handle simulation progress update."""
        self.status_label.setText(message)
        
        # Extract percentage from message if present
        if "%" in message:
            try:
                percent = int(message.split()[-1].rstrip("%"))
                self.progress_bar.setValue(percent)
            except (ValueError, IndexError):
                pass
    
    def _on_simulation_finished(self, result: Dict[str, Any]):
        """Handle simulation completion."""
        self.current_run_id = result.get("run_id")
        self.status_label.setText(f"✓ Simulation completed: {self.current_run_id}")
        self.status_label.setStyleSheet("color: green;")
        
        self.run_simulation_btn.setEnabled(True)
        self.generate_summary_btn.setEnabled(True)  # Enable summary button
        self.progress_bar.setVisible(False)
        
        # Load and display results
        self._load_results(self.current_run_id)
        self._load_history()
        
        QMessageBox.information(self, "Success", "Simulation completed successfully!")
    
    def _on_simulation_error(self, error: str):
        """Handle simulation error."""
        self.status_label.setText(f"✗ Error: {error}")
        self.status_label.setStyleSheet("color: red;")
        
        self.run_simulation_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        
        QMessageBox.critical(self, "Simulation Error", error)
    
    def _load_results(self, run_id: str):
        """Load and display results for a simulation."""
        try:
            response = requests.get(f"{API_BASE_URL}/simulations/{run_id}")
            
            if response.status_code == 200:
                result = response.json()
                self._display_results(result)
            else:
                QMessageBox.warning(self, "Error", f"Failed to load results: {response.text}")
        
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error loading results: {str(e)}")
    
    def _display_results(self, result: Dict[str, Any]):
        """Display results in the statistics table."""
        self.results_table.setRowCount(0)
        
        # Add statistics rows
        metrics = [
            ("Mean Return (%)", result.get("mean_return")),
            ("Std Dev (%)", result.get("std_return")),
            ("Min Return (%)", result.get("min_return")),
            ("Max Return (%)", result.get("max_return")),
            ("5th Percentile (%)", result.get("percentile_5")),
            ("95th Percentile (%)", result.get("percentile_95")),
            ("VaR 95% (%)", result.get("var_95")),
            ("CVaR 95% (%)", result.get("cvar_95")),
        ]
        
        for i, (metric, value) in enumerate(metrics):
            self.results_table.insertRow(i)
            self.results_table.setItem(i, 0, QTableWidgetItem(metric))
            self.results_table.setItem(i, 1, QTableWidgetItem(f"{value:.4f}" if value else "N/A"))
    
    def _generate_summary(self):
        """Generate an AI summary for the current simulation."""
        if not self.current_run_id:
            QMessageBox.warning(self, "Warning", "No simulation selected")
            return
        
        self.generate_summary_btn.setEnabled(False)
        self.summary_text.setText("Generating summary...")
        
        self.summary_worker = SummaryWorker(self.current_run_id)
        self.summary_worker.progress.connect(self._on_summary_progress)
        self.summary_worker.finished.connect(self._on_summary_finished)
        self.summary_worker.error.connect(self._on_summary_error)
        self.summary_worker.start()
    
    def _on_summary_progress(self, message: str):
        """Handle summary generation progress."""
        self.status_label.setText(message)
    
    def _on_summary_finished(self, summary: str):
        """Handle summary generation completion."""
        self.summary_text.setText(summary)
        self.generate_summary_btn.setEnabled(True)
        self.status_label.setText("✓ Summary generated")
        self.status_label.setStyleSheet("color: green;")
    
    def _on_summary_error(self, error: str):
        """Handle summary generation error."""
        self.summary_text.setText(f"Error: {error}")
        self.generate_summary_btn.setEnabled(True)
        self.status_label.setText(f"✗ Error: {error}")
        self.status_label.setStyleSheet("color: red;")
    
    def _load_history(self):
        """Load simulation history."""
        try:
            response = requests.get(f"{API_BASE_URL}/simulations?limit=20")
            
            if response.status_code == 200:
                data = response.json()
                simulations = data.get("simulations", [])
                
                self.history_table.setRowCount(0)
                for i, sim in enumerate(simulations):
                    self.history_table.insertRow(i)
                    self.history_table.setItem(i, 0, QTableWidgetItem(sim.get("run_id", "")))
                    self.history_table.setItem(i, 1, QTableWidgetItem(sim.get("simulation_name", "")))
                    self.history_table.setItem(i, 2, QTableWidgetItem(sim.get("created_at", "")[:10]))
                    self.history_table.setItem(i, 3, QTableWidgetItem(f"{sim.get('mean_return', 0):.2f}%"))
        
        except Exception as e:
            logger.error(f"Error loading history: {str(e)}")
    
    def _on_history_selected(self, item):
        """Handle history table selection."""
        row = item.row()
        run_id = self.history_table.item(row, 0).text()
        self.current_run_id = run_id
        self._load_results(run_id)
    
    def _export_csv(self):
        """Export results to CSV."""
        if not self.current_run_id:
            QMessageBox.warning(self, "Warning", "No simulation selected")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export to CSV",
            f"{self.current_run_id}.csv",
            "CSV Files (*.csv)"
        )
        
        if not file_path:
            return
        
        try:
            response = requests.get(f"{API_BASE_URL}/export/{self.current_run_id}/csv")
            
            if response.status_code == 200:
                data = response.json()
                with open(file_path, 'w') as f:
                    f.write(data.get("content", ""))
                QMessageBox.information(self, "Success", f"Exported to {file_path}")
            else:
                QMessageBox.warning(self, "Error", f"Export failed: {response.text}")
        
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Export error: {str(e)}")
    
    def _export_pdf(self):
        """Export results to PDF."""
        if not self.current_run_id:
            QMessageBox.warning(self, "Warning", "No simulation selected")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export to PDF",
            f"{self.current_run_id}.pdf",
            "PDF Files (*.pdf)"
        )
        
        if not file_path:
            return
        
        try:
            # Call backend PDF export
            response = requests.get(f"{API_BASE_URL}/export/{self.current_run_id}/json")
            
            if response.status_code == 200:
                # For now, show a message (full PDF generation in scripts/export_pdf.py)
                QMessageBox.information(
                    self,
                    "PDF Export",
                    f"PDF export functionality is available via:\n"
                    f"python scripts/export_pdf.py {self.current_run_id} {file_path}"
                )
            else:
                QMessageBox.warning(self, "Error", f"Export failed: {response.text}")
        
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Export error: {str(e)}")
    
    def _export_summary_pdf(self):
        """Export summary as PDF."""
        if not self.current_run_id:
            QMessageBox.warning(self, "Warning", "No simulation selected")
            return
        
        if not self.summary_text.toPlainText():
            QMessageBox.warning(self, "Warning", "No summary generated yet. Generate a summary first.")
            return
        
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib.units import inch
            from reportlab.lib import colors
            
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Save Summary as PDF",
                f"{self.current_run_id}_summary.pdf",
                "PDF Files (*.pdf)"
            )
            
            if not file_path:
                return
            
            # Create PDF
            doc = SimpleDocTemplate(file_path, pagesize=letter)
            story = []
            styles = getSampleStyleSheet()
            
            # Title
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                textColor=colors.HexColor('#1976D2'),
                spaceAfter=30,
                alignment=1
            )
            story.append(Paragraph("Quantum Ledger v2 - Simulation Summary", title_style))
            story.append(Spacer(1, 0.3*inch))
            
            # Run ID
            story.append(Paragraph(f"<b>Run ID:</b> {self.current_run_id}", styles['Normal']))
            story.append(Spacer(1, 0.1*inch))
            
            # Summary content
            summary_text = self.summary_text.toPlainText()
            story.append(Paragraph("<b>Summary:</b>", styles['Heading2']))
            story.append(Spacer(1, 0.1*inch))
            
            for line in summary_text.split('\n'):
                if line.strip():
                    story.append(Paragraph(line, styles['Normal']))
            
            # Build PDF
            doc.build(story)
            
            QMessageBox.information(self, "Success", f"Summary exported to:\n{file_path}")
        
        except ImportError:
            QMessageBox.warning(self, "Error", "reportlab not installed. Install with: pip install reportlab")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"PDF export error: {str(e)}")


def main():
    """Main entry point for the application."""
    app = QApplication(sys.argv)
    window = QuantumLedgerUI()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
