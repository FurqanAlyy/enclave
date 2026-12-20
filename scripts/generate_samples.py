"""Create fictional demo assets. Requires only Pillow; PDF writer is intentionally small.
Run: backend/.venv/bin/python scripts/generate_samples.py
"""
from pathlib import Path
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]/'sample_documents'
ROOT.mkdir(exist_ok=True)

def pdf(path, pages):
    objects=[b'<< /Type /Catalog /Pages 2 0 R >>',b'',b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
    kids=[]
    for lines in pages:
        page_id=len(objects)+1;content_id=page_id+1;kids.append(f'{page_id} 0 R')
        objects.append(f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >>'.encode())
        commands=['0.09 0.18 0.30 rg','BT /F1 20 Tf 54 730 Td']
        for i,line in enumerate(lines):
            escaped=line.replace('\\','\\\\').replace('(','\\(').replace(')','\\)')
            if i:commands.append('0 -28 Td /F1 11 Tf')
            commands.append(f'({escaped}) Tj')
        commands.append('ET');content='\n'.join(commands).encode('ascii')
        objects.append(f'<< /Length {len(content)} >>\nstream\n'.encode()+content+b'\nendstream')
    objects[1]=f'<< /Type /Pages /Kids [{" ".join(kids)}] /Count {len(kids)} >>'.encode()
    output=bytearray(b'%PDF-1.4\n');offsets=[0]
    for i,obj in enumerate(objects,1):
        offsets.append(len(output));output.extend(f'{i} 0 obj\n'.encode()+obj+b'\nendobj\n')
    xref=len(output);output.extend(f'xref\n0 {len(objects)+1}\n0000000000 65535 f \n'.encode())
    for offset in offsets[1:]:output.extend(f'{offset:010d} 00000 n \n'.encode())
    output.extend(f'trailer << /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF'.encode())
    path.write_bytes(output)

invoice=['INVOICE','FICTIONAL DEMO DATA - NOT A REAL TRANSACTION','Invoice #: INV-2026-1042','Date: 2026-12-01','Northstar Studio LLC','Bill to: Harbor Research Ltd','Address: 14 Demo Lane, Example City','Email: billing@northstar.example','Phone: +1 202-555-0142','Reference: PO-7781','','Document digitization services     USD 1,000.00','Archive setup                     USD 250.00','Total: USD 1,250.00','','Payment terms: Net 30 days. Payment due on 2026-12-31.','Thank you for working with Northstar Studio.']
resume=['RESUME / CURRICULUM VITAE','FICTIONAL DEMO DATA','Maya Bennett','Email: maya.bennett@example.test','Phone: +1 202-555-0188','Address: 25 Sample Avenue, Example City','','PROFESSIONAL EXPERIENCE','Data Analyst at Northstar Studio LLC, 2023-2026','Built document quality dashboards and automated data checks.','','SKILLS','Python, SQL, document processing, data visualization','','EDUCATION','Bachelor of Science, Example University, 2023']
contract=['SERVICE AGREEMENT','FICTIONAL DEMO DATA - NOT LEGAL ADVICE','Reference: CTR-2026-018','Effective date: 2026-11-15','','Parties: Northstar Studio LLC and Harbor Research Ltd.','The parties hereby agree to the following contract terms.','','Scope: Digitize and organize 500 archived research documents.','Delivery: Within 30 days of receiving the original documents.','Fees: USD 2,400.00 payable within 15 days of delivery.','','Confidentiality: Client documents must remain confidential.','Termination: Either party may terminate with 14 days notice.','Return of materials: Originals must be returned on termination.']
pdf(ROOT/'invoice_northstar.pdf',[invoice]);pdf(ROOT/'resume_maya_bennett.pdf',[resume]);pdf(ROOT/'contract_harbor.pdf',[contract])
image=Image.new('RGB',(1500,1900),'white');draw=ImageDraw.Draw(image)
try:font=ImageFont.truetype('DejaVuSans.ttf',32)
except OSError:font=ImageFont.load_default(size=32)
scan=['RECEIPT','FICTIONAL DEMO DATA','Example Office Supplies','Date: 2026-12-03','Reference: RCP-0092','','Printer paper: USD 32.00','Folders: USD 18.00','Total: USD 50.00','Paid: USD 50.00','Cashier: Alex Sample','','Thank you for your purchase.']
for i,line in enumerate(scan):draw.text((100,100+i*75),line,fill='#21364d',font=font)
image.save(ROOT/'scanned_receipt.png');image.save(ROOT/'scanned_receipt.jpg',quality=90)
image.save(ROOT/'scanned_receipt.pdf','PDF',resolution=150)
# Create a mixed PDF using an image XObject alongside a native text page.
buf=BytesIO();image.save(buf,format='JPEG',quality=90);jpeg=buf.getvalue()
# A second, textless image page is attached with PyMuPDF when installed.
try:
    import fitz
    document=fitz.open(ROOT/'invoice_northstar.pdf');page=document.new_page(width=612,height=792)
    page.insert_image(page.rect,stream=jpeg);document.save(ROOT/'mixed_invoice_receipt.pdf');document.close()
except ImportError:
    # pypdf is optional for sample generation in environments without PyMuPDF.
    try:
        from pypdf import PdfWriter
        writer=PdfWriter();writer.append(ROOT/'invoice_northstar.pdf');writer.append(ROOT/'scanned_receipt.pdf')
        writer.write(ROOT/'mixed_invoice_receipt.pdf')
    except ImportError:print('Install PyMuPDF to generate the mixed-page sample.')
print('Generated fictional sample documents in',ROOT)
