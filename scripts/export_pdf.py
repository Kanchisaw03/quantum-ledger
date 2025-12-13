"""
Quantum Ledger v2 - PDF Export Utility
Generates professional PDF reports from simulation and decision analysis results.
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


def fetch_agent_analysis(run_id: str) -> Optional[Dict[str, Any]]:
    """
    Fetch agent analysis for decision runs.
    
    Args:
        run_id: Agent analysis run identifier
        
    Returns:
        Analysis data or None if not found
    """
    try:
        response = requests.get(f"{API_BASE_URL}/scenarios/history")
        if response.status_code == 200:
            data = response.json()
            for scenario in data.get("scenarios", []):
                if scenario.get("run_id") == run_id:
                    return scenario
    except Exception as e:
        print(f"Error fetching agent analysis: {str(e)}")
    
    return None


def create_pdf_report(
    run_id: str, 
    output_path: str,
    recommendation: Optional[Dict[str, Any]] = None
):
    """
    Create a professional PDF report for a simulation or decision analysis.
    
    Args:
        run_id: Unique simulation run identifier
        output_path: Path where PDF will be saved
        recommendation: Optional recommendation data for decision reports
    """
    # Fetch data
    print(f"Fetching simulation data for {run_id}...")
    sim_data = fetch_simulation_data(run_id)
    
    # Check if this is an agent analysis run
    is_agent_run = run_id.startswith("agent_")
    
    if not sim_data and not is_agent_run:
        print(f"Error: Simulation {run_id} not found")
        sys.exit(1)
    
    print("Fetching summary...")
    summary = fetch_summary(run_id) if sim_data else None
    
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
    
    # V2: Updated title to professional terminology
    report_title = "Strategic Decision Intelligence Report" if is_agent_run else "Financial Analysis Report"
    story.append(Paragraph(f"Quantum Ledger v2 - {report_title}", title_style))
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
        ["Expected Return (%)", f"{sim_data.get('mean_return', 0):.4f}"],
        ["Volatility (%)", f"{sim_data.get('std_return', 0):.4f}"],
        ["Min Return (%)", f"{sim_data.get('min_return', 0):.4f}"],
        ["Max Return (%)", f"{sim_data.get('max_return', 0):.4f}"],
        ["5th Percentile (%)", f"{sim_data.get('percentile_5', 0):.4f}"],
        ["95th Percentile (%)", f"{sim_data.get('percentile_95', 0):.4f}"],
        ["Value at Risk 95% (%)", f"{sim_data.get('var_95', 0):.4f}"],
        ["Conditional VaR 95% (%)", f"{sim_data.get('cvar_95', 0):.4f}"],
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
    
    # V2: Add recommendation section if provided
    if recommendation:
        story.append(PageBreak())
        story.append(Paragraph("Strategic Recommendation", heading_style))
        
        # Primary recommendation
        primary = recommendation.get('primary_recommendation', {})
        if primary:
            confidence = primary.get('confidence', 0)
            story.append(Paragraph(
                f"<b>Primary Recommendation</b> (Confidence: {confidence:.0f}%)",
                styles['Heading3']
            ))
            story.append(Paragraph(primary.get('description', ''), styles['BodyText']))
            story.append(Paragraph(
                f"<b>Key Risk:</b> {primary.get('key_risk', 'N/A')}",
                styles['Normal']
            ))
            story.append(Spacer(1, 0.2 * inch))
        
        # Alternatives
        alternatives = recommendation.get('alternatives', [])
        if alternatives:
            story.append(Paragraph("<b>Alternative Options</b>", styles['Heading3']))
            for i, alt in enumerate(alternatives, 1):
                story.append(Paragraph(
                    f"{i}. {alt.get('description', '')} (Confidence: {alt.get('confidence', 0):.0f}%)",
                    styles['Normal']
                ))
            story.append(Spacer(1, 0.2 * inch))
        
        # Explanation
        explanation = recommendation.get('explanation', '')
        if explanation:
            story.append(Paragraph("<b>Analysis Explanation</b>", styles['Heading3']))
            for para in explanation.split('\n\n'):
                if para.strip():
                    story.append(Paragraph(para.strip(), styles['BodyText']))
            story.append(Spacer(1, 0.2 * inch))
    
    # Summary
    if summary:
        story.append(PageBreak())
        story.append(Paragraph("Executive Summary", heading_style))
        story.append(Paragraph(summary, styles['BodyText']))
        story.append(Spacer(1, 0.3 * inch))
    
    # Footer - Updated for v2
    story.append(Spacer(1, 0.5 * inch))
    footer_text = "Quantum Ledger v2 – AI-Driven Decision Intelligence Platform"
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
        print("\nFor decision analysis reports:")
        print("  python export_pdf.py agent_Analysis_20240101_120000 decision_report.pdf")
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
