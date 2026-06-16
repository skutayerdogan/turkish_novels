"""PDF/TXT -> duz metin. Once metin katmani, gerekirse OCR (varsa)."""
import os
import subprocess


def read_text(path):
    if path.lower().endswith(".txt"):
        with open(path, encoding="utf-8") as f:
            return f.read()
    if path.lower().endswith(".pdf"):
        return _pdf_to_text(path)
    raise ValueError("Desteklenmeyen dosya: %s" % path)


def _pdf_to_text(path):
    # 1) pdftotext (poppler) varsa en temizi
    try:
        out = path + ".txt"
        subprocess.run(["pdftotext", "-enc", "UTF-8", "-nopgbrk", path, out],
                       check=True, capture_output=True)
        with open(out, encoding="utf-8") as f:
            t = f.read()
        os.remove(out)
        if len(t.strip()) > 500:
            return t
    except Exception:
        pass
    # 2) pypdf / PyPDF2
    try:
        try:
            from pypdf import PdfReader
        except Exception:
            from PyPDF2 import PdfReader
        t = ""
        for p in PdfReader(path).pages:
            t += (p.extract_text() or "") + "\n"
        if len(t.strip()) > 500:
            return t
    except Exception:
        pass
    # 3) OCR (taranmis PDF) — easyocr varsa
    try:
        import fitz
        import easyocr
        reader = easyocr.Reader(["tr"], gpu=False)
        doc = fitz.open(path)
        out = []
        for i in range(len(doc)):
            pix = doc.load_page(i).get_pixmap(dpi=300)
            img = "_ocr_tmp.png"
            pix.save(img)
            out.append("\n".join(reader.readtext(img, detail=0, paragraph=True)))
            os.remove(img)
        return "\n\n".join(out)
    except Exception as e:
        raise RuntimeError("PDF metne cevrilemedi: %s" % e)
