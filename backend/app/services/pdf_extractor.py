from app.services.ocr import extract_image

def extract_pages(data, mime):
    if mime != 'application/pdf':
        yield {'page': 1, 'text': extract_image(data), 'method': 'ocr'}
        return
    import fitz
    with fitz.open(stream=data, filetype='pdf') as pdf:
        if pdf.needs_pass: raise ValueError('Password-protected PDFs are not supported')
        for index, page in enumerate(pdf):
            text = page.get_text('text').strip()
            method = 'digital'
            if len(''.join(text.split())) < 40:
                # Limit raster dimensions to avoid excessive memory for oversized pages.
                scale = min(2.5, 4000 / max(page.rect.width, page.rect.height))
                text = extract_image(page.get_pixmap(matrix=fitz.Matrix(scale, scale)).tobytes('png'))
                method = 'ocr'
            yield {'page': index + 1, 'text': text, 'method': method}
