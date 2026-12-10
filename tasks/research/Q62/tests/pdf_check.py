"""Parse and render actual PDF pages; visual/scientific quality remains a rubric."""
import hashlib
from pathlib import Path
import fitz

_CACHE={}

def inspect_pdf(path):
    path=Path(path)
    try:
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        if digest in _CACHE:return _CACHE[digest]
        with fitz.open(path) as document:
            if not document.is_pdf or document.needs_pass or document.page_count<1:
                raise ValueError('Not an accessible PDF with at least one page')
            pages=[]
            for index in range(document.page_count):
                page=document.load_page(index)
                if page.rect.width<=0 or page.rect.height<=0:raise ValueError('Invalid page dimensions')
                # Bound raster work per page without imposing a layout or page-count rule.
                zoom=min(1,720/max(page.rect.width,page.rect.height))
                pixmap=page.get_pixmap(matrix=fitz.Matrix(zoom,zoom),alpha=False)
                if not pixmap.width or not pixmap.height:raise ValueError('Empty render')
                pages.append({'page':index+1,'width':pixmap.width,'height':pixmap.height,
                              'render_sha256':hashlib.sha256(pixmap.samples).hexdigest(),
                              'extractable_text_characters':len(page.get_text())})
            result=(True,{'page_count':document.page_count,'pages':pages,
                          'scope':'All pages parsed and rendered; no claim of semantic agreement or visual quality.'})
    except Exception as ex:result=(False,type(ex).__name__+': '+str(ex))
    if 'digest' in locals():_CACHE[digest]=result
    return result
