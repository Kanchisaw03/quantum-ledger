"""
Quantum Ledger v2 - PDF Export Utility
Generates professional PDF reports from simulation results.
"""

import sys
import json
import requests
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
except ImportError:
    print("Error: reportlab not installed. Install with: pip install reportlab")
    sys.exit(1)

API_BASE_URL = "http://localhost:8000"


def fetch_simulation_data(run_id: str) -> Optional[Dict[str, Any]]:
    """
    Fetch simulation data from the backend API.
    
    Args:
        run_id: Unique simulation run identifier
        
    Returns:
        Simulation data dictionary or None if not found
    """
    try:
        response = requests.get(f"{API_BASE_URL}/simulations/{run_id}")
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        print(f"Error fetching simulation data: {str(e)}")
    
    return None


def fetch_summary(run_id: str) -> Optional[str]:
    """
    Fetch summary for a simulation.
    
    Args:
        run_id: Unique simulation run identifier
        
    Returns:
        Summary text or None if not found
    """
    try:
        response = requests.get(f"{API_BASE_URL}/summaries/{run_id}")
        if response.status_code == 200:
            data = response.json()
            return data.get("summary")
    except Exception as e:
        print(f"Error fetching summary: {str(e)}")
    
    return None


def create_pdf_report(run_id: str, output_path: str):
    """
    Create a PDF report for a simulation.
    
    Args:
        run_id: Unique simulation run identifier
        output_path: Path where PDF will be saved
    """
    # Fetch data
    print(f"Fetching simulation data for {run_id}...")
    sim_data = fetch_simulation_data(run_id)
    
    if not sim_data:
        print(f"Error: Simulation {run_id} not found")
        sys.exit(1)
    
    print("Fetching summary...")
    summary = fetch_summary(run_id)
    
    # Create PDF
    print(f"Creating PDF report: {output_path}")
    doc = SimpleDocTemplate(output_path, pagesize=letter)
    story = []
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1f4788'),
        spaceAfter=30,
        alignment=TA_CENTER
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#2c5aa0'),
        spaceAfter=12,
        spaceBefore=12
    )
    
    # Title
    story.append(Paragraph("Quantum Ledger v2 Simulation Report", title_style))
    story.append(Spacer(1, 0.3 * inch))
    
    # Metadata
    config = sim_data.get('config', {})
    story.append(Paragraph("Simulation Information", heading_style))
    
    metadata_data = [
        ["Simulation Name:", config.get('simulation_name', 'N/A')],
        ["Run ID:", run_id],
        ["Created:", sim_data.get('created_at', 'N/A')],
        ["Report Generated:", datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
    ]
    
    metadata_table = Table(metadata_data, colWidths=[2 * inch, 4 * inch])
    metadata_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#e8f0f7')),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey),
    ]))
    story.append(metadata_table)
    story.append(Spacer(1, 0.3 * inch))
    
    # Configuration
    story.append(Paragraph("Configuration", heading_style))
    
    config_data = [
        ["Parameter", "Value"],
        ["Number of Paths", str(config.get('num_paths', 'N/A'))],
        ["Time Horizon", str(config.get('time_horizon', 'N/A'))],
        ["Initial Values", json.dumps(config.get('initial_values', {}))],
        ["Drift Rates", json.dumps(config.get('drift_rates', {}))],
        ["Volatilities", json.dumps(config.get('volatilities', {}))],
        ["Correlation", str(config.get('correlation', 'N/A'))],
    ]
    
    config_table = Table(config_data, colWidths=[2.5 * inch, 3.5 * inch])
    config_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c5aa0')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f0f0')]),
    ]))
    story.append(config_table)
    story.append(Spacer(1, 0.3 * inch))
    
    # Results
    story.append(Paragraph("Results & Statistics", heading_style))
    
    results_data = [
        ["Metric", "Value"],
        ["Mean Return (%)", f"{sim_data.get('mean_return', 0):.4f}"],
        ["Std Dev (%)", f"{sim_data.get('std_return', 0):.4f}"],
        ["Min Return (%)", f"{sim_data.get('min_return', 0):.4f}"],
        ["Max Return (%)", f"{sim_data.get('max_return', 0):.4f}"],
        ["5th Percentile (%)", f"{sim_data.get('percentile_5', 0):.4f}"],
        ["25th Percentile (%)", f"{sim_data.get('percentile_25', 0):.4f}"],
        ["Median (%)", f"{sim_data.get('percentile_50', 0):.4f}"],
        ["75th Percentile (%)", f"{sim_data.get('percentile_75', 0):.4f}"],
        ["95th Percentile (%)", f"{sim_data.get('percentile_95', 0):.4f}"],
        ["VaR 95% (%)", f"{sim_data.get('var_95', 0):.4f}"],
        ["CVaR 95% (%)", f"{sim_data.get('cvar_95', 0):.4f}"],
    ]
    
    results_table = Table(results_data, colWidths=[3 * inch, 3 * inch])
    results_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c5aa0')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f0f0')]),
    ]))
    story.append(results_table)
    story.append(Spacer(1, 0.3 * inch))
    
    # Summary
    if summary:
        story.append(PageBreak())
        story.append(Paragraph("Executive Summary", heading_style))
        story.append(Paragraph(summary, styles['BodyText']))
        story.append(Spacer(1, 0.3 * inch))
    
    # Footer
    story.append(Spacer(1, 0.5 * inch))
    footer_text = "Quantum Ledger v2 – Local Financial Simulation Platform"
    story.append(Paragraph(footer_text, ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.grey,
        alignment=TA_CENTER
    )))
    
    # Build PDF
    doc.build(story)
    print(f"✓ PDF report created: {output_path}")


def main():
    """Main entry point."""
    if len(sys.argv) < 3:
        print("Usage: python export_pdf.py <run_id> <output_path>")
        print("\nExample:")
        print("  python export_pdf.py MarketShock_20240101_120000 report.pdf")
        sys.exit(1)
    
    run_id = sys.argv[1]
    output_path = sys.argv[2]
    
    try:
        create_pdf_report(run_id, output_path)
    except Exception as e:
        print(f"Error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
