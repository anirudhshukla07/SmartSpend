from fastapi import APIRouter, Depends, Query, HTTPException, Request
from fastapi.responses import StreamingResponse, FileResponse
from sqlalchemy.orm import Session
from datetime import date, datetime
from typing import Optional
import csv
import io
import json
import tempfile
import os
from calendar import monthrange

from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

from app.database import get_db
from app.auth import get_current_user
from app.models import User, Expense
from app.services.budget_service import BudgetService
from app.services.health_score_service import HealthScoreService
from app.middleware.rate_limit import limiter

router = APIRouter(prefix="/export", tags=["export"])


@router.get("/expenses")
@limiter.limit("10/minute")  # Limit export requests to prevent abuse
async def export_expenses_csv(
    request: Request,
    start_date: Optional[date] = Query(None, description="Start date for filtering (YYYY-MM-DD)"),
    end_date: Optional[date] = Query(None, description="End date for filtering (YYYY-MM-DD)"),
    category: Optional[str] = Query(None, description="Category filter"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Export expenses to CSV format with optional filtering.
    
    Validates: Requirements 20.1, 20.2, 20.3
    
    - Generates CSV with all expense fields
    - Supports date range filtering
    - Supports category filtering
    - Returns as downloadable CSV file
    """
    # Build query
    query = db.query(Expense).filter(Expense.user_id == current_user.id)
    
    # Apply filters
    if start_date:
        query = query.filter(Expense.expense_date >= start_date)
    if end_date:
        query = query.filter(Expense.expense_date <= end_date)
    if category:
        query = query.filter(Expense.category == category)
    
    # Order by date
    query = query.order_by(Expense.expense_date.desc())
    
    # Fetch expenses
    expenses = query.all()
    
    # Create CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow([
        'Date',
        'Merchant',
        'Amount',
        'Category',
        'Payment Mode',
        'Tax',
        'Subtotal',
        'Items',
        'Time of Day',
        'Confidence Score'
    ])
    
    # Write data rows
    for expense in expenses:
        # Parse items_json if present
        items_str = ""
        if expense.items_json:
            try:
                items = json.loads(expense.items_json)
                if isinstance(items, list):
                    items_str = "; ".join([
                        f"{item.get('name', 'Unknown')} (${item.get('price', 0)})"
                        for item in items
                    ])
                else:
                    items_str = str(items)
            except (json.JSONDecodeError, AttributeError):
                items_str = expense.items_json
        
        writer.writerow([
            expense.expense_date.strftime('%Y-%m-%d') if expense.expense_date else '',
            expense.merchant or '',
            float(expense.amount) if expense.amount else 0.0,
            expense.category or '',
            expense.payment_mode or '',
            float(expense.tax_amount) if expense.tax_amount else 0.0,
            float(expense.subtotal) if expense.subtotal else 0.0,
            items_str,
            expense.time_of_day.strftime('%H:%M:%S') if expense.time_of_day else '',
            float(expense.confidence_score) if expense.confidence_score else ''
        ])
    
    # Prepare response
    output.seek(0)
    
    # Generate filename with date range if applicable
    filename = "expenses"
    if start_date and end_date:
        filename += f"_{start_date}_{end_date}"
    elif start_date:
        filename += f"_from_{start_date}"
    elif end_date:
        filename += f"_until_{end_date}"
    if category:
        filename += f"_{category}"
    filename += ".csv"
    
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        }
    )


@router.get("/monthly-report")
@limiter.limit("5/minute")  # Stricter limit for PDF generation (resource-intensive)
async def generate_monthly_report(
    request: Request,
    year: Optional[int] = Query(None, description="Year for the report (defaults to current year)"),
    month: Optional[int] = Query(None, description="Month for the report (1-12, defaults to current month)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Generate a monthly summary report in PDF format.
    
    Validates: Requirements 20.4, 20.5, 20.6, 20.7
    
    - Generates monthly summary report
    - Includes budget performance
    - Includes financial health score trends
    - Returns as downloadable PDF
    """
    # Default to current month/year if not provided
    today = date.today()
    report_year = year if year else today.year
    report_month = month if month else today.month
    
    # Validate month
    if report_month < 1 or report_month > 12:
        raise HTTPException(status_code=400, detail="Month must be between 1 and 12")
    
    # Calculate date range for the month
    first_day = date(report_year, report_month, 1)
    last_day_num = monthrange(report_year, report_month)[1]
    last_day = date(report_year, report_month, last_day_num)
    
    # Create temporary file for PDF
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
    temp_filename = temp_file.name
    temp_file.close()
    
    try:
        # Create PDF document
        doc = SimpleDocTemplate(temp_filename, pagesize=letter)
        story = []
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1a56db'),
            spaceAfter=30,
            alignment=TA_CENTER
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#1a56db'),
            spaceAfter=12,
            spaceBefore=12
        )
        
        # Title
        month_name = first_day.strftime('%B %Y')
        title = Paragraph(f"Monthly Financial Report - {month_name}", title_style)
        story.append(title)
        story.append(Spacer(1, 0.2 * inch))
        
        # User info
        user_info = Paragraph(f"<b>Report for:</b> {current_user.name or current_user.email}", styles['Normal'])
        story.append(user_info)
        story.append(Paragraph(f"<b>Generated on:</b> {today.strftime('%B %d, %Y')}", styles['Normal']))
        story.append(Spacer(1, 0.3 * inch))
        
        # === SPENDING SUMMARY ===
        story.append(Paragraph("Spending Summary", heading_style))
        
        # Get expenses for the month
        expenses = db.query(Expense).filter(
            Expense.user_id == current_user.id,
            Expense.expense_date >= first_day,
            Expense.expense_date <= last_day
        ).all()
        
        total_spending = sum(float(exp.amount or 0) for exp in expenses)
        expense_count = len(expenses)
        avg_expense = total_spending / expense_count if expense_count > 0 else 0
        
        # Spending summary table
        spending_data = [
            ['Metric', 'Value'],
            ['Total Spending', f'${total_spending:,.2f}'],
            ['Number of Expenses', str(expense_count)],
            ['Average Expense', f'${avg_expense:,.2f}']
        ]
        
        spending_table = Table(spending_data, colWidths=[3*inch, 2*inch])
        spending_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a56db')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(spending_table)
        story.append(Spacer(1, 0.3 * inch))
        
        # === CATEGORY BREAKDOWN ===
        story.append(Paragraph("Spending by Category", heading_style))
        
        # Calculate category totals
        category_totals = {}
        for exp in expenses:
            cat = exp.category or 'Uncategorized'
            category_totals[cat] = category_totals.get(cat, 0) + float(exp.amount or 0)
        
        if category_totals:
            category_data = [['Category', 'Amount', 'Percentage']]
            for cat, amount in sorted(category_totals.items(), key=lambda x: x[1], reverse=True):
                percentage = (amount / total_spending * 100) if total_spending > 0 else 0
                category_data.append([cat, f'${amount:,.2f}', f'{percentage:.1f}%'])
            
            category_table = Table(category_data, colWidths=[2*inch, 1.5*inch, 1.5*inch])
            category_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a56db')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(category_table)
        else:
            story.append(Paragraph("No expenses recorded for this month.", styles['Normal']))
        
        story.append(Spacer(1, 0.3 * inch))
        
        # === BUDGET PERFORMANCE ===
        story.append(Paragraph("Budget Performance", heading_style))
        
        budget_service = BudgetService(db)
        budgets = budget_service.get_all_budgets_with_metrics(current_user.id)
        
        if budgets:
            budget_data = [['Category', 'Limit', 'Used', 'Remaining', 'Status']]
            
            for budget in budgets:
                limit = float(budget['monthly_limit'])
                used = float(budget['used_amount'])
                remaining = float(budget['remaining_amount'])
                percentage = budget['percentage_used']
                
                # Determine status
                if percentage > 100:
                    status = 'EXCEEDED'
                    status_color = colors.red
                elif percentage > 80:
                    status = 'WARNING'
                    status_color = colors.orange
                else:
                    status = 'ON TRACK'
                    status_color = colors.green
                
                budget_data.append([
                    budget['category'],
                    f'${limit:,.2f}',
                    f'${used:,.2f}',
                    f'${remaining:,.2f}',
                    f'{status} ({percentage:.1f}%)'
                ])
            
            budget_table = Table(budget_data, colWidths=[1.5*inch, 1.2*inch, 1.2*inch, 1.2*inch, 1.4*inch])
            budget_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a56db')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 11),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(budget_table)
            
            # Budget alerts
            alerts = budget_service.get_all_budget_alerts(current_user.id)
            if alerts:
                story.append(Spacer(1, 0.2 * inch))
                story.append(Paragraph("<b>Budget Alerts:</b>", styles['Normal']))
                for alert in alerts:
                    alert_text = f"• {alert['message']}"
                    story.append(Paragraph(alert_text, styles['Normal']))
        else:
            story.append(Paragraph("No budgets defined for this period.", styles['Normal']))
        
        story.append(Spacer(1, 0.3 * inch))
        
        # === FINANCIAL HEALTH SCORE ===
        story.append(Paragraph("Financial Health Score", heading_style))
        
        health_service = HealthScoreService(db)
        
        # Get current score
        current_score = health_service.get_latest_score(current_user.id)
        
        if current_score:
            score_value = current_score['total_score']
            
            # Determine score status
            if score_value >= 80:
                score_status = "Excellent"
                score_color = colors.green
            elif score_value >= 60:
                score_status = "Good"
                score_color = colors.blue
            elif score_value >= 40:
                score_status = "Fair"
                score_color = colors.orange
            else:
                score_status = "Needs Improvement"
                score_color = colors.red
            
            score_text = f"<b>Current Score:</b> {score_value:.1f}/100 ({score_status})"
            story.append(Paragraph(score_text, styles['Normal']))
            story.append(Spacer(1, 0.2 * inch))
            
            # Score breakdown
            breakdown_data = [
                ['Component', 'Score', 'Max'],
                ['Budget Adherence', f"{current_score['budget_adherence_score']:.1f}", '25'],
                ['Category Balance', f"{current_score['category_balance_score']:.1f}", '20'],
                ['Spending Stability', f"{current_score['spending_stability_score']:.1f}", '20'],
                ['Savings Potential', f"{current_score['savings_potential_score']:.1f}", '20'],
                ['Anomaly Control', f"{current_score['anomaly_control_score']:.1f}", '15']
            ]
            
            breakdown_table = Table(breakdown_data, colWidths=[3*inch, 1*inch, 1*inch])
            breakdown_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a56db')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(breakdown_table)
            story.append(Spacer(1, 0.2 * inch))
            
            # Score trends
            trends = health_service.get_score_trends(current_user.id)
            
            if trends['monthly_trend']:
                story.append(Paragraph("<b>Score Trend:</b>", styles['Normal']))
                
                trend_direction = trends['monthly_direction']
                if trend_direction == 'up':
                    trend_text = "Your financial health score is improving! 📈"
                elif trend_direction == 'down':
                    trend_text = "Your financial health score is declining. Consider reviewing your spending habits. 📉"
                else:
                    trend_text = "Your financial health score is stable. 📊"
                
                story.append(Paragraph(trend_text, styles['Normal']))
                
                # Show recent scores
                story.append(Spacer(1, 0.1 * inch))
                recent_scores = trends['monthly_trend'][-5:]  # Last 5 scores
                trend_data = [['Date', 'Score']]
                for score_entry in recent_scores:
                    trend_data.append([score_entry['date'], f"{score_entry['total_score']:.1f}"])
                
                trend_table = Table(trend_data, colWidths=[2*inch, 1.5*inch])
                trend_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a56db')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 12),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                
                story.append(trend_table)
        else:
            story.append(Paragraph("No health score data available yet.", styles['Normal']))
        
        story.append(Spacer(1, 0.3 * inch))
        
        # === FOOTER ===
        story.append(Spacer(1, 0.5 * inch))
        footer_text = "This report was automatically generated by SmartSpend AI Financial Coach."
        story.append(Paragraph(footer_text, styles['Italic']))
        
        # Build PDF
        doc.build(story)
        
        # Generate filename
        filename = f"financial_report_{report_year}_{report_month:02d}.pdf"
        
        # Return PDF file
        return FileResponse(
            temp_filename,
            media_type="application/pdf",
            filename=filename,
            headers={
                "Content-Disposition": f"attachment; filename={filename}"
            }
        )
    
    except Exception as e:
        # Clean up temp file on error
        if os.path.exists(temp_filename):
            os.unlink(temp_filename)
        raise HTTPException(status_code=500, detail=f"Error generating PDF report: {str(e)}")
