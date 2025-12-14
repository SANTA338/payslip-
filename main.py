import os
import smtplib
import pandas as pd
from datetime import datetime
from io import BytesIO
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

app = FastAPI()

# --- SMART LOGO FINDER ---
def get_logo_path():
    # Looks for logo.png, logo.jpg, etc.
    possible_names = ["logo.png", "logo.png.jpg", "logo.jpg", "logo.jpeg"]
    for name in possible_names:
        if os.path.exists(name): return name
    return None

# --- 1. PDF GENERATOR (Big Box Layout) ---
def generate_payslip_pdf(data: dict) -> BytesIO:
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=20, leftMargin=20, topMargin=20, bottomMargin=18)
    elements = []
    styles = getSampleStyleSheet()
    
    # -- Header (Logo Left, Text Center) --
    logo_path = get_logo_path()
    if logo_path:
        logo = Image(logo_path, width=1.8*inch, height=0.7*inch)
        logo.hAlign = 'LEFT'
    else:
        logo = Paragraph("<b>[LOGO]</b>", styles['Normal'])

    company_text = Paragraph(
        '''<para align=center>
        <font size=16><b>APEX SEEKERS EDTECH PRIVATE LIMITED</b></font><br/>
        <font size=10>Guna Complex, New No.443 & 445, Old No 304 & 305,<br/>
        1st Floor, Anna Salai, Teynampet, Chennai - 600 018.</font><br/><br/>
        <font size=12><b>PAYSLIP FOR THE MONTH OF %s</b></font>
        </para>''' % datetime.now().strftime('%B %Y').upper(),
        styles['BodyText']
    )

    header_data = [[logo, company_text]]
    t_header = Table(header_data, colWidths=[2.2*inch, 5*inch])
    t_header.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ALIGN', (1,0), (1,0), 'CENTER'),
    ]))
    elements.append(t_header)
    elements.append(Spacer(1, 20))

    # -- Employee Details --
    def val(key): return str(data.get(key, '-')).strip()

    emp_data = [
        ["EMP Id", val('EMP_ID'), "Name", val('NAME')],
        ["Designation", val('DESIGNATION'), "Department", val('DEPARTMENT')],
        ["Date of Joining", val('DOJ (Date of Joining)'), "Location", val('LOCATION')],
        ["UAN No", val('UAN'), "PAN No", val('PAN')],
        ["ESIC No", val('ESIC'), "Bank A/C No", val('BANK_AC_NO')],
        ["Paid Days", val('PAID_DAYS'), "LOP Days", val('LOP_DAYS')],
        ["Leave Taken", val('LEAVE_TAKEN'), "Bal Leave", val('BAL_LEAVE')]
    ]

    t_emp = Table(emp_data, colWidths=[1.3*inch, 2.2*inch, 1.3*inch, 2.5*inch])
    t_emp.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, colors.black),
        ('FONTNAME', (0,0), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,0), (-1,-1), 9),
        ('BACKGROUND', (0,0), (0,-1), colors.whitesmoke),
        ('BACKGROUND', (2,0), (2,-1), colors.whitesmoke),
        ('FONTNAME', (0,0), (0,-1), 'Helvetica-Bold'),
        ('FONTNAME', (2,0), (2,-1), 'Helvetica-Bold'),
        ('PADDING', (0,0), (-1,-1), 5),
    ]))
    elements.append(t_emp)
    elements.append(Spacer(1, 20))

    # -- The BIG BOX (Salary Details + Totals) --
    # 1. Headers
    salary_header = [["EARNINGS", "FIXED", "EARNED", "DEDUCTIONS", "AMOUNT"]]
    
    # 2. Main Data (Earnings/Deductions)
    salary_body = [
        ["BASIC", val('BASIC_FIXED'), val('BASIC_EARNED'), "PF AMOUNT", val('PF_AMOUNT')],
        ["HRA", val('HRA_FIXED'), val('HRA_EARNED'), "ESIC", val('ESIC_DED')],
        ["CONVEYANCE", val('CONVEYANCE_FIXED'), val('CONVEYANCE_EARNED'), "PROF TAX", val('PROF_TAX')],
        ["MEDICAL", val('MEDICAL_FIXED'), val('MEDICAL_EARNED'), "OTHER DED", val('OTHER_DED')],
        ["LTA", val('LTA_FIXED'), val('LTA_EARNED'), "", ""],
        ["SPECIAL", val('SPECIAL_FIXED'), val('SPECIAL_EARNED'), "", ""],
        ["", "", "", "", ""] # Spacer inside box
    ]

    # 3. Totals Row (The Bottom Division)
    total_row = [
        "GROSS TOTAL", val('GROSS_TOTAL'), val('GROSS_TOTAL'), "TOTAL DED", val('DEDUCTION_TOTAL')
    ]

    # Combine into one big table
    full_table_data = salary_header + salary_body + [total_row]

    t_big_box = Table(full_table_data, colWidths=[2*inch, 1*inch, 1*inch, 2*inch, 1.3*inch])
    
    t_big_box.setStyle(TableStyle([
        # Outer Border
        ('BOX', (0,0), (-1,-1), 1, colors.black),
        # Inner Grid (Thin)
        ('GRID', (0,0), (-1,-2), 0.5, colors.grey),
        
        # Header Style
        ('BACKGROUND', (0,0), (-1,0), colors.lightgrey),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('ALIGN', (0,0), (0,-1), 'LEFT'), # Left align labels
        
        # Totals Row Style (Bottom Division)
        ('LINEABOVE', (0,-1), (-1,-1), 1, colors.black), # Separation Line
        ('BACKGROUND', (0,-1), (-1,-1), colors.whitesmoke), # Light gray bg for totals
        ('FONTNAME', (0,-1), (-1,-1), 'Helvetica-Bold'),
    ]))
    
    elements.append(t_big_box)
    elements.append(Spacer(1, 20))

    # -- Net Pay & Footer --
    elements.append(Paragraph(f"<b><font size=12>NET PAY: Rs. {val('NET_PAY')}</font></b>", styles['Normal']))
    elements.append(Paragraph(f"<font size=10>(In Words: {val('NET_PAY_IN_WORDS')})</font>", styles['Normal']))
    elements.append(Spacer(1, 40))

    footer_data = [["For Apex Seekers Edtech Pvt Ltd", "Employee Signature"]]
    t_footer = Table(footer_data, colWidths=[3.5*inch, 3.5*inch])
    t_footer.setStyle(TableStyle([
        ('ALIGN', (0,0), (0,0), 'LEFT'),
        ('ALIGN', (1,0), (1,0), 'RIGHT'),
        ('FONTNAME', (0,0), (-1,-1), 'Helvetica-Bold'),
    ]))
    elements.append(t_footer)

    doc.build(elements)
    buffer.seek(0)
    return buffer

# --- 2. EMAIL SENDER (Secure & Auto-Clean) ---
def send_email_secure(sender_email, sender_password, receiver_email, pdf_buffer, emp_name):
    # Auto-Clean Spaces
    clean_sender = sender_email.strip()
    clean_password = sender_password.strip().replace(" ", "")
    clean_receiver = receiver_email.strip()

    try:
        msg = MIMEMultipart()
        msg['From'] = clean_sender
        msg['To'] = clean_receiver
        msg['Subject'] = f"Payslip - {datetime.now().strftime('%B %Y')}"

        body = f"Dear {emp_name},\n\nPlease find attached your payslip for this month.\n\nRegards,\nHR Team"
        msg.attach(MIMEText(body, 'plain'))

        # Attach PDF (Correct MIME Type)
        part = MIMEBase('application', 'pdf')
        part.set_payload(pdf_buffer.read())
        encoders.encode_base64(part)
        part.add_header('Content-Disposition', f"attachment; filename=Payslip_{emp_name}.pdf")
        msg.attach(part)

        # Connect & Send
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(clean_sender, clean_password)
        server.sendmail(clean_sender, clean_receiver, msg.as_string())
        server.quit()
        return True, "Sent"

    except smtplib.SMTPAuthenticationError:
        return False, "Auth Error: Google rejected password."
    except Exception as e:
        return False, str(e)

# --- 3. API ENDPOINT ---
@app.post("/process-payslips/")
async def process_payslips(
    file: UploadFile = File(...),
    sender_email: str = Form(...),
    sender_password: str = Form(...)
):
    # Read File
    try:
        if file.filename.endswith('.csv'):
            df = pd.read_csv(file.file)
        else:
            df = pd.read_excel(file.file)
        df.columns = df.columns.str.strip().str.replace('\n', ' ')
    except Exception as e:
        return JSONResponse(status_code=400, content={"error": f"File Error: {str(e)}"})

    results = []

    for _, row in df.iterrows():
        row_data = row.to_dict()
        receiver = row_data.get('EMAIL')
        name = row_data.get('NAME', 'Employee')

        # Skip if no email
        if not receiver or str(receiver) == 'nan':
            results.append({"name": name, "status": "Skipped (No Email)"})
            continue

        # Generate PDF
        try:
            pdf_bytes = generate_payslip_pdf(row_data)
        except Exception as e:
            results.append({"name": name, "status": "PDF Error", "details": str(e)})
            continue

        # Send Email
        success, msg = send_email_secure(sender_email, sender_password, receiver, pdf_bytes, name)
        
        results.append({
            "name": name,
            "email": receiver,
            "status": "Success" if success else "Failed",
            "details": msg
        })

    return {"total_processed": len(df), "results": results}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)