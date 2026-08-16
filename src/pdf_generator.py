import io
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

class PDFGenerator:
    """
    Generates professional, branded PDF documents for maintenance work orders
    using the ReportLab standard library, strictly adhering to the specified keys.
    """
    def build_pdf_report(self, order_data: dict, scada_data: dict = None, ai_recommendations: str = None) -> bytes:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=54,
            leftMargin=54,
            topMargin=54,
            bottomMargin=54
        )
        
        styles = getSampleStyleSheet()
        
        # Define Custom Color Palette (Slate Steel & Concrete Theme)
        primary_color = colors.HexColor("#2C3539")   # Slate Steel
        secondary_color = colors.HexColor("#8C7D70") # Muted Bronze / Earth
        body_color = colors.HexColor("#60686B")      # Muted Charcoal
        bg_light = colors.HexColor("#F6F5F2")        # Light Concrete Background
        border_color = colors.HexColor("#E5E3DF")    # Light Border Grey
        
        # Custom Typography Styles
        title_style = ParagraphStyle(
            name='TitleStyle',
            fontName='Helvetica-Bold',
            fontSize=22,
            leading=26,
            textColor=primary_color,
            spaceAfter=4
        )
        subtitle_style = ParagraphStyle(
            name='SubtitleStyle',
            fontName='Helvetica',
            fontSize=10,
            leading=12,
            textColor=secondary_color,
            spaceAfter=15
        )
        section_heading = ParagraphStyle(
            name='SectionHeading',
            fontName='Helvetica-Bold',
            fontSize=12,
            leading=14,
            textColor=primary_color,
            spaceBefore=12,
            spaceAfter=6,
            keepWithNext=True
        )
        label_style = ParagraphStyle(
            name='LabelStyle',
            fontName='Helvetica-Bold',
            fontSize=9.5,
            leading=12,
            textColor=primary_color
        )
        value_style = ParagraphStyle(
            name='ValueStyle',
            fontName='Helvetica',
            fontSize=9.5,
            leading=12,
            textColor=body_color
        )
        body_text_style = ParagraphStyle(
            name='BodyTextStyle',
            fontName='Helvetica',
            fontSize=9.5,
            leading=14,
            textColor=body_color
        )
        ai_recommendation_style = ParagraphStyle(
            name='AIRecommendationStyle',
            fontName='Helvetica-Oblique',
            fontSize=9.0,
            leading=13,
            textColor=primary_color
        )
        footer_style = ParagraphStyle(
            name='FooterStyle',
            fontName='Helvetica-Bold',
            fontSize=8,
            leading=10,
            textColor=secondary_color,
            alignment=TA_CENTER
        )
        
        story = []
        
        # 1. Branding Header
        story.append(Paragraph("FactoryLens", title_style))
        story.append(Paragraph("INDUSTRIAL ANALYTICS PLATFORM &nbsp;|&nbsp; ASSET DISPATCH CONTROL", subtitle_style))
        story.append(HRFlowable(width="100%", thickness=2, color=primary_color, spaceBefore=0, spaceAfter=15))
        
        # 2. Main Title (Work Order Banner)
        order_id = order_data.get('id', 'N/A')
        created_at = order_data.get('created_at', 'N/A')
        story.append(Paragraph(f"MAINTENANCE WORK ORDER &mdash; #{order_id}", section_heading))
        story.append(Paragraph(f"<b>Issued Date & Time:</b> {created_at}", body_text_style))
        story.append(Spacer(1, 10))
        
        # 3. Compile Asset and Telemetry details (SCADA Sync)
        product_id = order_data.get('product_id', 'N/A')
        machine_id = 'N/A'
        machine_type = 'N/A'
        quality_class = 'N/A'
        health_status = 'N/A'
        health_score = 'N/A'
        risk_level = 'N/A'
        risk_score = 'N/A'
        failure_type = order_data.get('issue_type', 'N/A')
        
        if scada_data:
            machine_id = str(scada_data.get('udi', scada_data.get('UDI', 'N/A')))
            quality_class = scada_data.get('type', scada_data.get('Type', 'N/A'))
            machine_type = scada_data.get('type_desc', 'N/A')
            risk_score = f"{scada_data.get('risk_score', 0.0):.1f}%"
            health_score_val = scada_data.get('health_score', 100.0)
            health_score = f"{health_score_val:.1f}%"
            
            # Determine health status label
            if health_score_val >= 90.0:
                health_status = "OPTIMAL"
            elif health_score_val >= 70.0:
                health_status = "GOOD"
            elif health_score_val >= 50.0:
                health_status = "MONITOR"
            else:
                health_status = "CRITICAL"
                
            # Determine risk level label
            if scada_data.get('risk_score', 0.0) >= 50.0 or scada_data.get('failure', 0) == 1:
                risk_level = "HIGH RISK"
            elif scada_data.get('risk_score', 0.0) >= 20.0:
                risk_level = "MEDIUM RISK"
            else:
                risk_level = "LOW RISK"
        else:
            # Fallback parses from description
            desc = order_data.get('description', '')
            if 'Health:' in desc:
                try:
                    health_score = desc.split('Health:')[1].split('%')[0].strip() + "%"
                except Exception:
                    pass
            if 'Risk:' in desc:
                try:
                    risk_level = desc.split('Risk:')[1].split(')')[0].strip()
                except Exception:
                    pass
            if 'Status:' in desc:
                try:
                    health_status = desc.split('Status:')[1].split('(')[0].strip().upper()
                except Exception:
                    pass

        # Parse Recommended Action Procedure
        rec_action = "Standard preventative inspection. Calibrate speed encoders, clean spindle housing, and check thermal couplings."
        if "Tool Wear" in failure_type or "TWF" in failure_type:
            rec_action = "🔴 CRITICAL TOOL WEAR: Spindle bit replacement is mandatory. Disassemble spindle head, verify bearing concentricity, clear carbon deposits, and insert a new diamond-carbide cutter."
        elif "Heat Dissipation" in failure_type or "HDF" in failure_type:
            rec_action = "🔴 THERMAL GRADIENT FAILURE: Spindle heat transfer rates have failed. Check coolant flow pressures, purge lines, clean heat sink fins, and verify ventilation fans are drawing correctly."
        elif "Power" in failure_type or "PWF" in failure_type:
            rec_action = "🔴 ELECTRICAL POWER VARIANCE: Volumetric motor loading fault. Measure load currents, calibrate torque-current conversion curves, and inspect wire harness leads."
        elif "Overstrain" in failure_type or "OSF" in failure_type:
            rec_action = "🔴 STRUCTURAL OVERSTRAIN: Axis feeds exceeded torque specifications. Calibrate slide guides, clean lead screws, verify feed rate limits, and check carriage alignment."

        # Details Layout Grid (Table structure) - EXACT labels requested
        details_data = [
            [Paragraph("Work Order Telemetry Sheet", section_heading), ""],
            [Paragraph("Work Order ID", label_style), Paragraph(str(order_id), value_style)],
            [Paragraph("Product ID", label_style), Paragraph(product_id, value_style)],
            [Paragraph("Machine ID", label_style), Paragraph(machine_id, value_style)],
            [Paragraph("Machine Type", label_style), Paragraph(machine_type, value_style)],
            [Paragraph("Machine Quality Class", label_style), Paragraph(quality_class, value_style)],
            [Paragraph("Current Machine Status", label_style), Paragraph(f"{health_status} ({health_score})", value_style)],
            [Paragraph("Failure Type (if available)", label_style), Paragraph(failure_type if failure_type else 'N/A', value_style)],
            [Paragraph("Priority", label_style), Paragraph(order_data.get('priority', 'N/A'), value_style)],
            [Paragraph("Date & Time", label_style), Paragraph(created_at, value_style)],
        ]
        
        details_table = Table(details_data, colWidths=[200, 304])
        details_table.setStyle(TableStyle([
            ('SPAN', (0, 0), (1, 0)),
            ('BOTTOMPADDING', (0, 0), (1, 0), 4),
            ('TOPPADDING', (0, 0), (1, 0), 10),
            ('LINEBELOW', (0, 0), (1, 0), 1, primary_color),
            ('BACKGROUND', (0, 1), (1, -1), bg_light),
            ('GRID', (0, 1), (-1, -1), 0.5, border_color),
            ('TOPPADDING', (0, 1), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
            ('LEFTPADDING', (0, 1), (-1, -1), 10),
            ('RIGHTPADDING', (0, 1), (-1, -1), 10),
        ]))
        story.append(details_table)
        story.append(Spacer(1, 15))
        
        # 4. Problem Description & Directives
        desc_text = order_data.get('description', 'N/A')
        # Filter out prefill status headers from description for cleaner display
        if "Logged from Machine Explorer." in desc_text:
            try:
                # keep clean directives
                desc_text = desc_text.split("Diagnostics indicate")[1].strip() if "Diagnostics indicate" in desc_text else desc_text
                desc_text = desc_text.split("AI Diagnostic Recommendations:")[0].strip() if "AI Diagnostic Recommendations:" in desc_text else desc_text
            except Exception:
                pass
            
        story.append(Paragraph("Job Description", section_heading))
        story.append(HRFlowable(width="100%", thickness=1, color=primary_color, spaceBefore=0, spaceAfter=8))
        story.append(Paragraph(desc_text, body_text_style))
        story.append(Spacer(1, 12))
        
        story.append(Paragraph("Recommended Maintenance", section_heading))
        story.append(HRFlowable(width="100%", thickness=1, color=primary_color, spaceBefore=0, spaceAfter=8))
        story.append(Paragraph(rec_action, body_text_style))
        story.append(Spacer(1, 15))
        
        # 5. AI Recommendations Block (if available)
        if ai_recommendations:
            ai_elements = [
                Paragraph("AI Recommendation (if available)", section_heading),
                HRFlowable(width="100%", thickness=1, color=secondary_color, spaceBefore=0, spaceAfter=8),
                Spacer(1, 4),
            ]
            
            # Formatting AI markdown bullets into ReportLab paragraphs
            ai_lines = ai_recommendations.replace("###", "").replace("##", "").split("\n")
            for line in ai_lines:
                line_clean = line.strip().replace("**", "").replace("*", "")
                if line_clean:
                    if line.strip().startswith("-") or line.strip().startswith("*"):
                        ai_elements.append(Paragraph(f"&bull; {line_clean[1:].strip()}", ai_recommendation_style))
                    else:
                        ai_elements.append(Paragraph(line_clean, ai_recommendation_style))
                    ai_elements.append(Spacer(1, 4))
            
            # Wrap AI details in a nice block
            story.append(KeepTogether(ai_elements))
            story.append(Spacer(1, 20))
            
        # 6. Footer Branding Signature
        story.append(HRFlowable(width="100%", thickness=0.5, color=secondary_color, spaceBefore=15, spaceAfter=10))
        story.append(Paragraph("Generated By: FactoryLens AI Maintenance System &nbsp;|&nbsp; SCADA Server Dispatch Sync: NOMINAL", footer_style))
        
        doc.build(story)
        pdf_bytes = buffer.getvalue()
        buffer.close()
        return pdf_bytes
