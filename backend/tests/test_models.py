"""Optional installed-model checks; these never download assets during tests."""
import shutil
from pathlib import Path
import pytest

@pytest.mark.models
def test_real_ocr_on_fictional_receipt():
    if not shutil.which('tesseract'):pytest.skip('Tesseract executable not installed')
    from app.services.ocr import extract_image
    sample=Path(__file__).resolve().parents[2]/'sample_documents/scanned_receipt.png'
    text=extract_image(sample.read_bytes())
    assert 'RECEIPT' in text.upper() and '50.00' in text

@pytest.mark.models
def test_real_spacy_names():
    pytest.importorskip('spacy',reason='spaCy not installed')
    pytest.importorskip('en_core_web_sm',reason='spaCy English model not installed')
    from app.services.field_extractor import extract_fields
    fields=extract_fields('Barack Obama worked in Washington.',1)
    assert any(f['kind']=='person' and 'Obama' in f['value'] for f in fields)
