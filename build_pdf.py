#!/usr/bin/env python3
"""Pure-Python PDF generator (stdlib only).

Reads a Markdown file and writes a paginated PDF using the standard PDF
14 fonts (Helvetica family). No external dependencies.
"""
import re
import sys
import zlib
from pathlib import Path

# A4 page in points (1/72 inch)
PAGE_W, PAGE_H = 595, 842
MARGIN_L, MARGIN_R, MARGIN_T, MARGIN_B = 56, 56, 64, 56
USABLE_W = PAGE_W - MARGIN_L - MARGIN_R

# Helvetica glyph widths (1/1000 em). Subset is enough for ASCII + common punct.
# Based on Adobe Font Metrics for Helvetica.
HELV_W = {
    ' ': 278, '!': 278, '"': 355, '#': 556, '$': 556, '%': 889, '&': 667,
    "'": 191, '(': 333, ')': 333, '*': 389, '+': 584, ',': 278, '-': 333,
    '.': 278, '/': 278, '0': 556, '1': 556, '2': 556, '3': 556, '4': 556,
    '5': 556, '6': 556, '7': 556, '8': 556, '9': 556, ':': 278, ';': 278,
    '<': 584, '=': 584, '>': 584, '?': 556, '@': 1015,
    'A': 667, 'B': 667, 'C': 722, 'D': 722, 'E': 667, 'F': 611, 'G': 778,
    'H': 722, 'I': 278, 'J': 500, 'K': 667, 'L': 556, 'M': 833, 'N': 722,
    'O': 778, 'P': 667, 'Q': 778, 'R': 722, 'S': 667, 'T': 611, 'U': 722,
    'V': 667, 'W': 944, 'X': 667, 'Y': 667, 'Z': 611,
    '[': 278, '\\': 278, ']': 278, '^': 469, '_': 556, '`': 333,
    'a': 556, 'b': 556, 'c': 500, 'd': 556, 'e': 556, 'f': 278, 'g': 556,
    'h': 556, 'i': 222, 'j': 222, 'k': 500, 'l': 222, 'm': 833, 'n': 556,
    'o': 556, 'p': 556, 'q': 556, 'r': 333, 's': 500, 't': 278, 'u': 556,
    'v': 500, 'w': 722, 'x': 500, 'y': 500, 'z': 500,
    '{': 334, '|': 260, '}': 334, '~': 584,
}
HELV_DEFAULT = 556  # fallback for unknown chars


def text_width(s, size):
    return sum(HELV_W.get(c, HELV_DEFAULT) for c in s) * size / 1000.0


def wrap_line(text, max_w, size):
    """Greedy word wrap. Returns list of lines."""
    words = text.split(' ')
    lines, cur = [], ''
    for w in words:
        candidate = w if not cur else cur + ' ' + w
        if text_width(candidate, size) <= max_w:
            cur = candidate
        else:
            if cur:
                lines.append(cur)
            # Word longer than line width: hard-break by chars
            if text_width(w, size) > max_w:
                buf = ''
                for ch in w:
                    if text_width(buf + ch, size) <= max_w:
                        buf += ch
                    else:
                        lines.append(buf)
                        buf = ch
                cur = buf
            else:
                cur = w
    if cur:
        lines.append(cur)
    return lines


def pdf_escape(s):
    """Escape string for PDF literal string."""
    return (s.replace('\\', '\\\\')
             .replace('(', '\\(')
             .replace(')', '\\)'))


def strip_md(text):
    """Strip basic markdown emphasis from inline text."""
    # Remove **bold**, __bold__
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'__(.+?)__', r'\1', text)
    # Remove *italic*, _italic_
    text = re.sub(r'(?<!\*)\*([^*\n]+?)\*(?!\*)', r'\1', text)
    text = re.sub(r'(?<!_)_([^_\n]+?)_(?!_)', r'\1', text)
    # Remove `code`
    text = re.sub(r'`([^`]+?)`', r'\1', text)
    # Replace common unicode chars not in Helvetica's WinAnsi
    replacements = {
        '\u2014': '--',  # em dash
        '\u2013': '-',   # en dash
        '\u2018': "'", '\u2019': "'",
        '\u201c': '"', '\u201d': '"',
        '\u2026': '...',
        '\u00a0': ' ',
        '\u2011': '-',
        '\u2192': '->',
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    # Replace any remaining non-ASCII with '?'
    text = ''.join(c if ord(c) < 128 else '?' for c in text)
    return text



# ---------------------------------------------------------------------------
# Markdown -> "blocks" of typed lines
# ---------------------------------------------------------------------------

def parse_markdown(md_text):
    """Yield (kind, text) blocks. Kinds: h1, h2, h3, blockquote, hr, li, p, blank."""
    lines = md_text.splitlines()
    para = []

    def flush_para():
        if para:
            yield ('p', ' '.join(para))
            para.clear()

    i = 0
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln.strip():
            yield from flush_para()
            yield ('blank', '')
            i += 1
            continue
        if ln.startswith('### '):
            yield from flush_para()
            yield ('h3', ln[4:].strip())
            i += 1
            continue
        if ln.startswith('## '):
            yield from flush_para()
            yield ('h2', ln[3:].strip())
            i += 1
            continue
        if ln.startswith('# '):
            yield from flush_para()
            yield ('h1', ln[2:].strip())
            i += 1
            continue
        if ln.startswith('---'):
            yield from flush_para()
            yield ('hr', '')
            i += 1
            continue
        if ln.startswith('> '):
            yield from flush_para()
            yield ('blockquote', ln[2:].strip())
            i += 1
            continue
        m = re.match(r'^(\s*)[-*]\s+(.*)$', ln)
        if m:
            yield from flush_para()
            indent = len(m.group(1))
            yield ('li', (indent, m.group(2).strip()))
            i += 1
            continue
        m = re.match(r'^\s*\d+\.\s+(.*)$', ln)
        if m:
            yield from flush_para()
            yield ('li', (0, m.group(1).strip()))
            i += 1
            continue
        para.append(ln.strip())
        i += 1
    yield from flush_para()


# ---------------------------------------------------------------------------
# Layout: turn blocks into a list of "draw ops" then paginate.
# ---------------------------------------------------------------------------

# Style: (font_name, font_size, leading, space_before, space_after, indent)
STYLE = {
    'h1':         ('Helvetica-Bold', 22, 28, 18, 12, 0),
    'h2':         ('Helvetica-Bold', 16, 22, 16, 8,  0),
    'h3':         ('Helvetica-Bold', 13, 18, 12, 6,  0),
    'p':          ('Helvetica',      11, 15, 0,  6,  0),
    'li':         ('Helvetica',      11, 15, 0,  3,  16),
    'blockquote': ('Helvetica-Oblique', 11, 15, 4, 8, 16),
    'hr':         (None, 0, 12, 6, 6, 0),
    'blank':      (None, 0, 6,  0, 0, 0),
}


def layout(blocks):
    """Convert blocks into draw operations: list of dicts with kind+coords."""
    ops_pages = [[]]  # each page is list of ops
    cur_y = PAGE_H - MARGIN_T
    page_idx = 0

    def newpage():
        nonlocal cur_y, page_idx
        ops_pages.append([])
        page_idx += 1
        cur_y = PAGE_H - MARGIN_T

    for kind, payload in blocks:
        st = STYLE[kind]
        font, size, leading, sb, sa, indent = st

        # apply space_before
        cur_y -= sb
        if cur_y - leading < MARGIN_B:
            newpage()

        if kind == 'hr':
            ops_pages[page_idx].append({'op': 'hr', 'y': cur_y - 4})
            cur_y -= leading
            cur_y -= sa
            continue
        if kind == 'blank':
            cur_y -= leading
            continue
        if kind == 'li':
            li_indent, li_text = payload
            text = strip_md(li_text)
            bullet_x = MARGIN_L + (li_indent // 2) * 12
            text_x = bullet_x + 12
            avail = USABLE_W - (text_x - MARGIN_L)
            lines = wrap_line(text, avail, size)
            # bullet on first line
            for j, line in enumerate(lines):
                if cur_y - leading < MARGIN_B:
                    newpage()
                if j == 0:
                    ops_pages[page_idx].append({
                        'op': 'text', 'font': font, 'size': size,
                        'x': bullet_x, 'y': cur_y - size, 'text': '\u2022'
                    })
                ops_pages[page_idx].append({
                    'op': 'text', 'font': font, 'size': size,
                    'x': text_x, 'y': cur_y - size, 'text': line
                })
                cur_y -= leading
            cur_y -= sa
            continue

        text = strip_md(payload)
        avail = USABLE_W - indent
        lines = wrap_line(text, avail, size)
        for line in lines:
            if cur_y - leading < MARGIN_B:
                newpage()
            ops_pages[page_idx].append({
                'op': 'text', 'font': font, 'size': size,
                'x': MARGIN_L + indent, 'y': cur_y - size, 'text': line
            })
            cur_y -= leading
        cur_y -= sa

    return ops_pages



# ---------------------------------------------------------------------------
# Build the PDF byte stream
# ---------------------------------------------------------------------------

def build_content_stream(ops):
    parts = []
    cur_font = None
    cur_size = 0
    parts.append(b'BT\n')
    for op in ops:
        if op['op'] == 'text':
            if op['font'] != cur_font or op['size'] != cur_size:
                parts.append(f"/{font_alias(op['font'])} {op['size']} Tf\n".encode('ascii'))
                cur_font = op['font']
                cur_size = op['size']
            parts.append(f"1 0 0 1 {op['x']:.2f} {op['y']:.2f} Tm\n".encode('ascii'))
            parts.append(b'(' + pdf_escape(op['text']).encode('latin-1', 'replace') + b') Tj\n')
    parts.append(b'ET\n')

    # Horizontal rules drawn after text
    rule_ops = [op for op in ops if op['op'] == 'hr']
    if rule_ops:
        parts.append(b'0.7 0.7 0.7 RG\n0.5 w\n')
        for op in rule_ops:
            parts.append(
                f"{MARGIN_L} {op['y']:.2f} m {PAGE_W - MARGIN_R} {op['y']:.2f} l S\n".encode('ascii')
            )
    return b''.join(parts)


def font_alias(name):
    return {'Helvetica': 'F1', 'Helvetica-Bold': 'F2', 'Helvetica-Oblique': 'F3'}[name]


def build_pdf(pages_ops, out_path):
    """Assemble PDF objects with proper xref."""
    objects = []  # list of bytes; index 0 unused (object numbers start at 1)
    objects.append(None)  # placeholder for obj 0

    def add_obj(body):
        objects.append(body)
        return len(objects) - 1

    # Reserve object numbers in fixed order so we can reference cleanly
    # 1: Catalog, 2: Pages, 3..: Page nodes, then content streams, then fonts
    n_pages = len(pages_ops)

    # Font objects
    f1 = add_obj(b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>')
    f2 = add_obj(b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>')
    f3 = add_obj(b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Oblique /Encoding /WinAnsiEncoding >>')

    resources = (f"<< /Font << /F1 {f1} 0 R /F2 {f2} 0 R /F3 {f3} 0 R >> "
                 f"/ProcSet [/PDF /Text] >>").encode('ascii')

    # Page content streams
    page_content_ids = []
    page_obj_ids = []
    pages_obj_id = add_obj(None)  # reserve

    for ops in pages_ops:
        cs = build_content_stream(ops)
        cs_compressed = zlib.compress(cs)
        body = (f"<< /Length {len(cs_compressed)} /Filter /FlateDecode >>\n"
                f"stream\n").encode('ascii') + cs_compressed + b"\nendstream"
        cid = add_obj(body)
        page_content_ids.append(cid)

    for i, cid in enumerate(page_content_ids):
        body = (f"<< /Type /Page /Parent {pages_obj_id} 0 R "
                f"/MediaBox [0 0 {PAGE_W} {PAGE_H}] "
                f"/Resources " ).encode('ascii') + resources + (
                f" /Contents {cid} 0 R >>").encode('ascii')
        pid = add_obj(body)
        page_obj_ids.append(pid)

    # Fill in pages obj
    kids = ' '.join(f"{p} 0 R" for p in page_obj_ids)
    objects[pages_obj_id] = (
        f"<< /Type /Pages /Count {n_pages} /Kids [{kids}] >>"
    ).encode('ascii')

    catalog_id = add_obj(
        f"<< /Type /Catalog /Pages {pages_obj_id} 0 R >>".encode('ascii')
    )

    # Write file with xref
    out = bytearray()
    out += b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n'
    offsets = [0] * len(objects)
    for i in range(1, len(objects)):
        offsets[i] = len(out)
        out += f"{i} 0 obj\n".encode('ascii')
        out += objects[i]
        out += b'\nendobj\n'
    xref_offset = len(out)
    out += f"xref\n0 {len(objects)}\n".encode('ascii')
    out += b'0000000000 65535 f \n'
    for i in range(1, len(objects)):
        out += f"{offsets[i]:010d} 00000 n \n".encode('ascii')
    out += (f"trailer\n<< /Size {len(objects)} /Root {catalog_id} 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n").encode('ascii')

    Path(out_path).write_bytes(bytes(out))
    return out_path


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else 'neonatal_respiratory_diseases.md'
    dst = sys.argv[2] if len(sys.argv) > 2 else 'neonatal_respiratory_diseases.pdf'
    md = Path(src).read_text(encoding='utf-8')
    blocks = list(parse_markdown(md))
    pages_ops = layout(blocks)
    build_pdf(pages_ops, dst)
    print(f"Wrote {dst} ({len(pages_ops)} pages)")


if __name__ == '__main__':
    main()
