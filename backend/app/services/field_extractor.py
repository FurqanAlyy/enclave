import re
from datetime import datetime
from functools import lru_cache

PATTERNS = {
 'email': r'\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b',
 'phone': r'(?<!\w)(?:\+\d{1,3}[ .-]?)?(?:\(\d{3}\)|\d{3})[ .-]\d{3}[ .-]\d{4}\b',
 'date': r'\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})\b',
 'invoice_number': r'(?im)invoice\s*(?:number|no\.?|#|:)\s*[:#]?\s*([A-Z0-9][A-Z0-9/-]*)',
 'reference_number': r'(?im)(?:reference|ref)\s*(?:number|no\.?|#|:)?\s*[:#]?\s*([A-Z0-9][A-Z0-9/-]*)',
 'amount': r'(?i)(?:USD|EUR|GBP|PKR|\$|€|£)\s*\d[\d,]*(?:\.\d{1,2})?',
 'invoice_total': r'(?im)^\s*(?:grand total|total due|amount due|invoice total|total)\s*:?\s*((?:USD|EUR|GBP|PKR|\$|€|£)\s*\d[\d,]*(?:\.\d{1,2})?)',
 'address': r'(?im)^\s*address\s*:\s*(.{5,200})$',
}
@lru_cache
def nlp():
    import spacy
    return spacy.load('en_core_web_sm')

def normalize(kind, value):
    if kind in {'amount','invoice_total'}:
        m = re.search(r'\d[\d,]*(?:\.\d+)?', value)
        if not m: raise ValueError('Include a numeric amount')
        return float(m.group().replace(',', ''))
    if kind == 'date':
        for fmt in ('%Y-%m-%d', '%m/%d/%Y'):
            try: return datetime.strptime(value, fmt).date().isoformat()
            except ValueError: pass
        raise ValueError('Use YYYY-MM-DD or MM/DD/YYYY')
    return value.strip().casefold()

def currency(value):
    upper=value.upper()
    return next((code for symbol,code in [('USD','USD'),('EUR','EUR'),('GBP','GBP'),('PKR','PKR'),('$','USD'),('€','EUR'),('£','GBP')] if symbol in upper), None)

def extract_fields(text, page, use_spacy=True):
    fields=[]; seen=set()
    def add(kind, value, start, end, confidence):
        if (kind, value) in seen: return
        try: normalized=normalize(kind,value)
        except ValueError: return
        seen.add((kind,value))
        field={'kind':kind,'value':value,'normalized':normalized,'page':page,
               'supporting_text':text[max(0,start-60):end+60], 'confidence':confidence, 'corrected':False}
        if kind in {'amount','invoice_total'}: field['currency']=currency(value)
        fields.append(field)
    for kind, pattern in PATTERNS.items():
        for match in re.finditer(pattern,text):
            add(kind, match.group(1) if match.lastindex else match.group(), match.start(),match.end(),.85 if kind!='address' else .6)
    if use_spacy:
        # Bound each spaCy call, retaining original offsets.
        for offset in range(0,len(text),50000):
            for ent in nlp()(text[offset:offset+50000]).ents:
                kind={'PERSON':'person','ORG':'organization'}.get(ent.label_)
                if kind: add(kind,ent.text,offset+ent.start_char,offset+ent.end_char,.65)
    return fields
