"""
Generate publication thumbnail images from PDF front pages.
Renders page 1, crops to top third, saves as compressed JPEG.
Matches publications in publications.html to PDFs via title fuzzy matching.
"""

import os
import re
import json
import fitz  # PyMuPDF
from pathlib import Path
from difflib import SequenceMatcher

# Paths
SITE_DIR = Path(__file__).parent
PROJECT_DIR = SITE_DIR.parent
PDF_BASE = PROJECT_DIR / "paper-sorter" / "input" / "PDF"
THUMB_DIR = SITE_DIR / "img" / "pub-thumbs"
PUB_HTML = SITE_DIR / "publications.html"
METADATA_FILE = PROJECT_DIR / "paper-sorter" / "logs" / "extracted_metadata.json"

# Settings
DPI = 150
JPEG_QUALITY = 75
THUMB_WIDTH = 400  # Max width for thumbnails


def extract_pub_titles_from_html(html_path):
    """Extract publication titles and their data-pmid from publications.html."""
    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()

    pubs = []
    # Find each pub-item block
    items = re.findall(
        r'<div\s+class="pub-item"[^>]*>(.*?)</div>\s*(?=<div\s+class="pub-item"|</div>\s*</div>)',
        html,
        re.DOTALL,
    )

    # Alternative: find all pub-title elements
    for match in re.finditer(
        r'<div\s+class="pub-item"[^>]*?(?:data-pmid="(\d+)")?[^>]*>.*?<div\s+class="pub-title">(.*?)</div>',
        html,
        re.DOTALL,
    ):
        pmid = match.group(1) or ""
        title = re.sub(r"<[^>]+>", "", match.group(2)).strip()
        if title:
            pubs.append({"pmid": pmid, "title": title})

    return pubs


def get_pdf_paths():
    """Get all PDF file paths from the paper-sorter input directory."""
    pdfs = []
    if PDF_BASE.exists():
        for folder in PDF_BASE.iterdir():
            if folder.is_dir():
                for pdf_file in folder.glob("*.pdf"):
                    pdfs.append(pdf_file)
    return pdfs


def extract_title_from_pdf(pdf_path):
    """Extract title text from first page of PDF."""
    try:
        doc = fitz.open(str(pdf_path))
        page = doc[0]
        text = page.get_text()
        doc.close()
        # Take first few lines as title proxy
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        return " ".join(lines[:5])
    except Exception:
        return ""


def fuzzy_match(title1, title2):
    """Calculate similarity ratio between two titles."""
    # Normalize
    t1 = re.sub(r"[^a-z0-9\s]", "", title1.lower()).strip()
    t2 = re.sub(r"[^a-z0-9\s]", "", title2.lower()).strip()

    # Check if one contains key words of the other
    words1 = set(t1.split())
    words2 = set(t2.split())

    # Remove common short words
    stopwords = {"the", "a", "an", "of", "in", "and", "for", "to", "with", "by", "on", "is", "are", "was", "from", "that", "this"}
    words1 -= stopwords
    words2 -= stopwords

    if not words1 or not words2:
        return 0

    # Word overlap
    overlap = len(words1 & words2)
    smaller = min(len(words1), len(words2))
    word_score = overlap / smaller if smaller > 0 else 0

    # Sequence matcher on normalized strings
    seq_score = SequenceMatcher(None, t1, t2).ratio()

    return max(word_score, seq_score)


def render_top_third(pdf_path, output_path):
    """Render top third of first page as JPEG thumbnail."""
    try:
        doc = fitz.open(str(pdf_path))
        page = doc[0]

        # Get page dimensions
        rect = page.rect
        # Crop to top third
        clip = fitz.Rect(rect.x0, rect.y0, rect.x1, rect.y0 + rect.height / 3)

        # Render with clipping
        pix = page.get_pixmap(dpi=DPI, clip=clip)

        # Scale down if too wide
        if pix.width > THUMB_WIDTH:
            scale = THUMB_WIDTH / pix.width
            new_w = THUMB_WIDTH
            new_h = int(pix.height * scale)
            # Re-render at appropriate DPI
            adjusted_dpi = int(DPI * scale)
            pix = page.get_pixmap(dpi=adjusted_dpi, clip=clip)

        doc.close()

        # Save as JPEG
        pix.save(str(output_path))  # PyMuPDF detects format from extension
        return True
    except Exception as e:
        print(f"  Error rendering {pdf_path.name}: {e}")
        return False


def main():
    # Create output directory
    THUMB_DIR.mkdir(parents=True, exist_ok=True)

    # Get publications from HTML
    print("Extracting publication titles from HTML...")
    pubs = extract_pub_titles_from_html(PUB_HTML)
    print(f"  Found {len(pubs)} publications")

    # Get all PDFs
    print("Scanning PDF directory...")
    pdf_paths = get_pdf_paths()
    print(f"  Found {len(pdf_paths)} PDFs")

    # Build PDF title index (extract from filename primarily)
    print("Building PDF index...")
    pdf_index = []
    for pdf_path in pdf_paths:
        # Extract info from filename: Author-Year-Title.pdf
        fname = pdf_path.stem
        parts = fname.split("-", 2)
        file_title = parts[2] if len(parts) > 2 else fname
        file_title = file_title.replace("-", " ").replace("_", " ")
        pdf_index.append({
            "path": pdf_path,
            "file_title": file_title,
            "folder_id": pdf_path.parent.name,
        })

    # Also load extracted metadata for better title matching
    pdf_text_titles = {}
    if METADATA_FILE.exists():
        with open(METADATA_FILE, "r", encoding="utf-8") as f:
            metadata = json.load(f)
        for entry in metadata:
            folder_id = entry.get("id", "")
            title = entry.get("title", "")
            if folder_id and title:
                pdf_text_titles[folder_id] = title

    # Match each publication to a PDF
    print("Matching publications to PDFs...")
    matched = 0
    skipped = 0
    failed = 0

    for pub in pubs:
        pub_title = pub["title"]
        pmid = pub["pmid"]

        # Generate output filename
        safe_title = re.sub(r"[^a-z0-9]", "_", pub_title[:60].lower()).strip("_")
        if pmid:
            out_name = f"{pmid}.jpg"
        else:
            out_name = f"{safe_title[:50]}.jpg"

        out_path = THUMB_DIR / out_name

        # Skip if already generated
        if out_path.exists():
            skipped += 1
            continue

        # Find best matching PDF
        best_score = 0
        best_pdf = None

        for pdf_info in pdf_index:
            # Match against filename-derived title
            score = fuzzy_match(pub_title, pdf_info["file_title"])

            # Also try metadata title
            folder_id = pdf_info["folder_id"]
            if folder_id in pdf_text_titles:
                meta_score = fuzzy_match(pub_title, pdf_text_titles[folder_id])
                score = max(score, meta_score)

            if score > best_score:
                best_score = score
                best_pdf = pdf_info["path"]

        if best_score >= 0.45 and best_pdf:
            success = render_top_third(best_pdf, out_path)
            if success:
                matched += 1
                print(f"  [{matched}] {pub_title[:60]}... -> {best_pdf.name} (score: {best_score:.2f})")
            else:
                failed += 1
        else:
            failed += 1
            if best_score > 0.25:
                print(f"  LOW MATCH ({best_score:.2f}): {pub_title[:50]}...")

    print(f"\nDone! Matched: {matched}, Skipped (existing): {skipped}, Unmatched: {failed}")
    print(f"Thumbnails saved to: {THUMB_DIR}")


if __name__ == "__main__":
    main()
