# annotate_boxes.py
# pip install pymupdf
import sys
import fitz  # PyMuPDF

def draw_green_boxes(input_pdf, output_pdf, targets=("YES",), case_insensitive=True, border_width=1.5):
    doc = fitz.open(input_pdf)
    normalized_targets = {t.casefold() if case_insensitive else t for t in targets}

    for page in doc:
        # words: [x0, y0, x1, y1, "text", block_no, line_no, word_no]
        words = page.get_text("words") or []
        for x0, y0, x1, y1, text, *_ in words:
            key = text.casefold() if case_insensitive else text
            if key in normalized_targets:
                rect = fitz.Rect(x0, y0, x1, y1)
                # Draw vector rectangle on page content (visible everywhere)
                page.draw_rect(rect, color=(0, 0.8, 0), width=border_width, overlay=True)
                # Or, as an annotation (uncomment if you prefer annotations):
                # annot = page.add_rect_annot(rect)
                # annot.set_colors(stroke=(0, 0.8, 0))
                # annot.set_border(width=border_width)
                # annot.update()

    doc.save(output_pdf, deflate=True)

def plumber_to_fitz_rect(page, x0, y0, x1, y1):
    """Convert pdfplumber coordinates to PyMuPDF coordinates"""
    page_height = page.rect.height
    return fitz.Rect(x0, page_height - y1, x1, page_height - y0)

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python annotate_boxes.py input.pdf output.pdf [TARGET1 TARGET2 ...]")
        sys.exit(1)
    input_pdf, output_pdf, *targets = sys.argv[1:]
    targets = targets or ["YES"]
    draw_green_boxes(input_pdf, output_pdf, targets=tuple(targets))