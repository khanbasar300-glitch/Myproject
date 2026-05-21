#!/usr/bin/env python3
"""Pure-Python PDF generator (stdlib only).

Reads a Markdown file and writes a paginated PDF using the standard PDF
14 fonts (Helvetica family). No external dependencies.

Features:
  * Cover page with title block.
  * Inline **bold** and *italic* rendered with the matching font face.
  * Colored, ruled headings (H1/H2/H3) with a slate-blue accent.
  * Bulleted and numbered lists.
  * Block quotes set in italic with a colored side bar.
  * Page footer with page number / total.
"""
from __future__ import annotations

import re
import sys
import zlib
from pathlib import Path

# ---------------------------------------------------------------------------
# Page geometry & color palette
# ---------------------------------------------------------------------------

PAGE_W, PAGE_H = 595, 842                # A4 portrait, points
MARGIN_L, MARGIN_R = 64, 64
MARGIN_T, MARGIN_B = 80, 70
USABLE_W = PAGE_W - MARGIN_L - MARGIN_R

# Colors (RGB 0-1)
INK        = (0.12, 0.12, 0.14)
MUTED      = (0.36, 0.40, 0.46)
ACCENT     = (0.10, 0.22, 0.40)          # deep slate blue
ACCENT_LT  = (0.32, 0.50, 0.70)
RULE       = (0.78, 0.80, 0.84)
QUOTE_BAR  = (0.55, 0.65, 0.78)



# ---------------------------------------------------------------------------
# Standard 14 font widths (1/1000 em), extracted from Adobe's AFM files.
# Helvetica-Oblique uses the same widths as Helvetica;
# Helvetica-BoldOblique uses the same widths as Helvetica-Bold.
# ---------------------------------------------------------------------------

HELV = {
    ' ':278,'!':278,'"':355,'#':556,'$':556,'%':889,'&':667,"'":191,
    '(':333,')':333,'*':389,'+':584,',':278,'-':333,'.':278,'/':278,
    '0':556,'1':556,'2':556,'3':556,'4':556,'5':556,'6':556,'7':556,
    '8':556,'9':556,':':278,';':278,'<':584,'=':584,'>':584,'?':556,
    '@':1015,'A':667,'B':667,'C':722,'D':722,'E':667,'F':611,'G':778,
    'H':722,'I':278,'J':500,'K':667,'L':556,'M':833,'N':722,'O':778,
    'P':667,'Q':778,'R':722,'S':667,'T':611,'U':722,'V':667,'W':944,
    'X':667,'Y':667,'Z':611,'[':278,'\\':278,']':278,'^':469,'_':556,
    '`':333,'a':556,'b':556,'c':500,'d':556,'e':556,'f':278,'g':556,
    'h':556,'i':222,'j':222,'k':500,'l':222,'m':833,'n':556,'o':556,
    'p':556,'q':556,'r':333,'s':500,'t':278,'u':556,'v':500,'w':722,
    'x':500,'y':500,'z':500,'{':334,'|':260,'}':334,'~':584,
}

HELV_B = {
    ' ':278,'!':333,'"':474,'#':556,'$':556,'%':889,'&':722,"'":238,
    '(':333,')':333,'*':389,'+':584,',':278,'-':333,'.':278,'/':278,
    '0':556,'1':556,'2':556,'3':556,'4':556,'5':556,'6':556,'7':556,
    '8':556,'9':556,':':333,';':333,'<':584,'=':584,'>':584,'?':611,
    '@':975,'A':722,'B':722,'C':722,'D':722,'E':667,'F':611,'G':778,
    'H':722,'I':278,'J':556,'K':722,'L':611,'M':833,'N':722,'O':778,
    'P':667,'Q':778,'R':722,'S':667,'T':611,'U':722,'V':667,'W':944,
    'X':667,'Y':667,'Z':611,'[':333,'\\':278,']':333,'^':584,'_':556,
    '`':333,'a':556,'b':611,'c':556,'d':611,'e':556,'f':333,'g':611,
    'h':611,'i':278,'j':278,'k':556,'l':278,'m':889,'n':611,'o':611,
    'p':611,'q':611,'r':389,'s':556,'t':333,'u':611,'v':556,'w':778,
    'x':556,'y':556,'z':500,'{':389,'|':280,'}':389,'~':584,
}

WIDTHS = {
    'Helvetica':            HELV,
    'Helvetica-Oblique':    HELV,
    'Helvetica-Bold':       HELV_B,
    'Helvetica-BoldOblique': HELV_B,
}


def text_width(font, s, size):
    table = WIDTHS[font]
    return sum(table.get(c, 556) for c in s) * size / 1000.0




# ---------------------------------------------------------------------------
# Inline markdown: **bold**, *italic*, ***bold-italic***, `code`
# ---------------------------------------------------------------------------

UNICODE_FALLBACK = {
    '\u2014': '--', '\u2013': '-',
    '\u2018': "'", '\u2019': "'",
    '\u201c': '"', '\u201d': '"',
    '\u2026': '...', '\u00a0': ' ',
    '\u2011': '-', '\u2192': '->',
    '\u2022': '\u2022',  # bullet kept; encoded into WinAnsi later
}


def normalize_text(s):
    for k, v in UNICODE_FALLBACK.items():
        s = s.replace(k, v)
    # Drop any other non-ASCII characters (apart from the bullet handled below).
    out = []
    for c in s:
        if c == '\u2022' or ord(c) < 128:
            out.append(c)
        else:
            out.append('?')
    return ''.join(out)


def style_to_font(bold, italic):
    if bold and italic:
        return 'Helvetica-BoldOblique'
    if bold:
        return 'Helvetica-Bold'
    if italic:
        return 'Helvetica-Oblique'
    return 'Helvetica'


def parse_inline(text):
    """Split a paragraph string into a list of (font, text) runs."""
    text = normalize_text(text)
    runs = []
    bold = italic = False
    buf = []
    i = 0
    n = len(text)

    def flush():
        if buf:
            runs.append((style_to_font(bold, italic), ''.join(buf)))
            buf.clear()

    while i < n:
        c = text[i]
        if c == '\\' and i + 1 < n:           # escaped character
            buf.append(text[i + 1])
            i += 2
            continue
        if text.startswith('***', i):
            flush(); bold = not bold; italic = not italic; i += 3
            continue
        if text.startswith('**', i):
            flush(); bold = not bold; i += 2
            continue
        if c == '*':
            flush(); italic = not italic; i += 1
            continue
        if c == '`':
            j = text.find('`', i + 1)
            if j != -1:
                flush()
                runs.append(('Helvetica', text[i + 1:j]))
                i = j + 1
                continue
        buf.append(c)
        i += 1
    flush()
    return runs or [('Helvetica', '')]




# ---------------------------------------------------------------------------
# Markdown block parser
# ---------------------------------------------------------------------------

def parse_markdown(md_text):
    """Yield (kind, payload) blocks.

    Kinds: h1, h2, h3, p, li, ol, blockquote, hr, blank.
    Payload is raw text (with markdown emphasis still embedded), or for
    list items a (indent_chars, text) tuple.
    """
    lines = md_text.splitlines()
    para = []

    def flush_para():
        if para:
            yield ('p', ' '.join(para))
            para.clear()

    i = 0
    while i < len(lines):
        ln = lines[i].rstrip()
        s = ln.strip()
        if not s:
            yield from flush_para()
            yield ('blank', '')
            i += 1
            continue
        if ln.startswith('### '):
            yield from flush_para(); yield ('h3', ln[4:].strip()); i += 1; continue
        if ln.startswith('## '):
            yield from flush_para(); yield ('h2', ln[3:].strip()); i += 1; continue
        if ln.startswith('# '):
            yield from flush_para(); yield ('h1', ln[2:].strip()); i += 1; continue
        if re.match(r'^\s*-{3,}\s*$', ln):
            yield from flush_para(); yield ('hr', ''); i += 1; continue
        if ln.startswith('> '):
            yield from flush_para(); yield ('blockquote', ln[2:].strip()); i += 1; continue
        m = re.match(r'^(\s*)([-*+])\s+(.*)$', ln)
        if m:
            yield from flush_para()
            yield ('li', (len(m.group(1)), m.group(3).strip()))
            i += 1
            continue
        m = re.match(r'^(\s*)(\d+)\.\s+(.*)$', ln)
        if m:
            yield from flush_para()
            yield ('ol', (len(m.group(1)), m.group(2), m.group(3).strip()))
            i += 1
            continue
        para.append(s)
        i += 1
    yield from flush_para()




# ---------------------------------------------------------------------------
# Run-aware word wrapping
# ---------------------------------------------------------------------------

def runs_to_tokens(runs):
    """Flatten runs to a list of (font, word) tokens (no spaces)."""
    tokens = []
    for font, text in runs:
        for w in text.split(' '):
            if w:
                tokens.append((font, w))
            else:
                tokens.append((font, ''))   # preserve consecutive spaces as empty
    return [t for t in tokens if t[1] != '']


def wrap_runs(runs, max_w, size, override_font=None):
    """Greedy word-wrap; returns list of lines, each a list of (font, word)."""
    tokens = runs_to_tokens(runs)
    if override_font:
        tokens = [(override_font, w) for _f, w in tokens]
    lines, cur, cur_w = [], [], 0.0
    space_w = lambda f: text_width(f, ' ', size)
    for font, word in tokens:
        ww = text_width(font, word, size)
        if cur:
            new_w = cur_w + space_w(cur[-1][0]) + ww
        else:
            new_w = ww
        if new_w <= max_w or not cur:
            cur.append((font, word))
            cur_w = new_w
        else:
            lines.append(cur)
            cur, cur_w = [(font, word)], ww
    if cur:
        lines.append(cur)
    return lines


def line_to_ops(line, x_start, y, size, color):
    ops = []
    x = x_start
    space_w = lambda f: text_width(f, ' ', size)
    for i, (font, word) in enumerate(line):
        if i > 0:
            x += space_w(line[i - 1][0])
        ops.append({
            'op': 'text', 'font': font, 'size': size,
            'x': x, 'y': y, 'text': word, 'color': color,
        })
        x += text_width(font, word, size)
    return ops




# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------

# Per-block style: font (for plain), size, leading, space_before, space_after, indent
STYLE = {
    'h1':         ('Helvetica-Bold',     20, 26, 24, 14, 0),
    'h2':         ('Helvetica-Bold',     15, 22, 18, 8,  0),
    'h3':         ('Helvetica-Bold',     12, 18, 12, 4,  0),
    'p':          ('Helvetica',          11, 16, 0,  6,  0),
    'li':         ('Helvetica',          11, 16, 0,  3,  18),
    'ol':         ('Helvetica',          11, 16, 0,  3,  22),
    'blockquote': ('Helvetica-Oblique',  11, 16, 6, 10, 22),
    'hr':         (None,                  0, 14, 8, 8,  0),
    'blank':      (None,                  0, 8,  0, 0,  0),
}


def layout(blocks):
    """Convert block stream to per-page draw-op lists."""
    pages = [[]]
    cur_y = PAGE_H - MARGIN_T
    pi = 0

    def newpage():
        nonlocal pi, cur_y
        pages.append([])
        pi += 1
        cur_y = PAGE_H - MARGIN_T

    for kind, payload in blocks:
        font, size, leading, sb, sa, indent = STYLE[kind]

        # space_before
        cur_y -= sb

        if kind == 'blank':
            cur_y -= leading
            continue

        if kind == 'hr':
            if cur_y - leading < MARGIN_B:
                newpage()
            pages[pi].append({'op': 'rule', 'y': cur_y - 4,
                              'x1': MARGIN_L + 80, 'x2': PAGE_W - MARGIN_R - 80,
                              'color': RULE, 'width': 0.6})
            cur_y -= leading + sa
            continue

        if kind in ('h1', 'h2', 'h3'):
            color = ACCENT if kind == 'h1' else (ACCENT_LT if kind == 'h2' else ACCENT)
            runs = parse_inline(payload)
            lines = wrap_runs(runs, USABLE_W, size, override_font='Helvetica-Bold')
            for li_idx, line in enumerate(lines):
                if cur_y - leading < MARGIN_B:
                    newpage()
                pages[pi].extend(line_to_ops(line, MARGIN_L, cur_y - size, size, color))
                cur_y -= leading
            # Decorative rule under H1
            if kind == 'h1':
                pages[pi].append({'op': 'rule', 'y': cur_y - 4,
                                  'x1': MARGIN_L, 'x2': MARGIN_L + 110,
                                  'color': ACCENT_LT, 'width': 1.2})
                cur_y -= 8
            cur_y -= sa
            continue

        if kind == 'blockquote':
            runs = parse_inline(payload)
            avail = USABLE_W - indent
            lines = wrap_runs(runs, avail, size, override_font='Helvetica-Oblique')
            top_y = cur_y
            for line in lines:
                if cur_y - leading < MARGIN_B:
                    # close bar segment for previous chunk
                    pages[pi].append({'op': 'rule', 'y_top': top_y, 'y_bot': cur_y + 4,
                                      'vert_bar': True, 'x': MARGIN_L + 6,
                                      'color': QUOTE_BAR, 'width': 2.5})
                    newpage()
                    top_y = cur_y
                pages[pi].extend(line_to_ops(line, MARGIN_L + indent, cur_y - size, size, MUTED))
                cur_y -= leading
            pages[pi].append({'op': 'rule', 'y_top': top_y, 'y_bot': cur_y + 4,
                              'vert_bar': True, 'x': MARGIN_L + 6,
                              'color': QUOTE_BAR, 'width': 2.5})
            cur_y -= sa
            continue

        if kind in ('li', 'ol'):
            if kind == 'li':
                bullet = '\u2022'
                _, content = payload[0], payload[1]
                indent_chars = payload[0]
            else:
                indent_chars, num, content = payload
                bullet = f"{num}."
            runs = parse_inline(content)
            depth = indent_chars // 2
            bx = MARGIN_L + depth * 14
            tx = bx + 16
            avail = USABLE_W - (tx - MARGIN_L)
            lines = wrap_runs(runs, avail, size)
            for j, line in enumerate(lines):
                if cur_y - leading < MARGIN_B:
                    newpage()
                if j == 0:
                    pages[pi].append({'op': 'text', 'font': 'Helvetica',
                                      'size': size, 'x': bx, 'y': cur_y - size,
                                      'text': bullet, 'color': ACCENT})
                pages[pi].extend(line_to_ops(line, tx, cur_y - size, size, INK))
                cur_y -= leading
            cur_y -= sa
            continue

        # plain paragraph
        runs = parse_inline(payload)
        avail = USABLE_W - indent
        lines = wrap_runs(runs, avail, size)
        for line in lines:
            if cur_y - leading < MARGIN_B:
                newpage()
            pages[pi].extend(line_to_ops(line, MARGIN_L + indent, cur_y - size, size, INK))
            cur_y -= leading
        cur_y -= sa

    return pages




# ---------------------------------------------------------------------------
# Cover page + page chrome (header band, footer)
# ---------------------------------------------------------------------------

def cover_page(title, subtitle, note, source_note):
    ops = []
    # Top accent band
    ops.append({'op': 'rect_fill', 'x': 0, 'y': PAGE_H - 110,
                'w': PAGE_W, 'h': 110, 'color': ACCENT})
    ops.append({'op': 'rect_fill', 'x': 0, 'y': PAGE_H - 116,
                'w': PAGE_W, 'h': 6, 'color': ACCENT_LT})

    # Bottom accent band
    ops.append({'op': 'rect_fill', 'x': 0, 'y': 56,
                'w': PAGE_W, 'h': 4, 'color': ACCENT})
    ops.append({'op': 'rect_fill', 'x': 0, 'y': 50,
                'w': PAGE_W, 'h': 2, 'color': ACCENT_LT})

    # Title
    title_size = 28
    tw = text_width('Helvetica-Bold', title, title_size)
    ops.append({'op': 'text', 'font': 'Helvetica-Bold', 'size': title_size,
                'x': (PAGE_W - tw) / 2, 'y': PAGE_H / 2 + 80,
                'text': title, 'color': ACCENT})

    # Decorative rule
    ops.append({'op': 'rule', 'y': PAGE_H / 2 + 56,
                'x1': PAGE_W / 2 - 60, 'x2': PAGE_W / 2 + 60,
                'color': ACCENT_LT, 'width': 1.5})

    # Subtitle
    sub_size = 14
    sw = text_width('Helvetica-Oblique', subtitle, sub_size)
    ops.append({'op': 'text', 'font': 'Helvetica-Oblique', 'size': sub_size,
                'x': (PAGE_W - sw) / 2, 'y': PAGE_H / 2 + 28,
                'text': subtitle, 'color': MUTED})

    # Note
    note_size = 11
    nw = text_width('Helvetica', note, note_size)
    ops.append({'op': 'text', 'font': 'Helvetica', 'size': note_size,
                'x': (PAGE_W - nw) / 2, 'y': PAGE_H / 2 - 4,
                'text': note, 'color': INK})

    # Source line near bottom
    src_size = 10
    pw = text_width('Helvetica-Oblique', source_note, src_size)
    ops.append({'op': 'text', 'font': 'Helvetica-Oblique', 'size': src_size,
                'x': (PAGE_W - pw) / 2, 'y': 80,
                'text': source_note, 'color': MUTED})

    return ops


def add_page_chrome(pages, doc_title, has_cover):
    """Add a thin header rule + footer (page X of N) to every body page."""
    n = len(pages)
    for idx, page_ops in enumerate(pages):
        if has_cover and idx == 0:
            continue
        # Header: short title left, thin rule
        page_ops.append({
            'op': 'text', 'font': 'Helvetica', 'size': 9,
            'x': MARGIN_L, 'y': PAGE_H - 50,
            'text': doc_title, 'color': MUTED,
        })
        page_ops.append({'op': 'rule', 'y': PAGE_H - 56,
                         'x1': MARGIN_L, 'x2': PAGE_W - MARGIN_R,
                         'color': RULE, 'width': 0.4})
        # Footer: page number right
        page_no = idx + (0 if not has_cover else 0)  # cover counts as page 1
        label = f"{page_no + 1} / {n}"
        lw = text_width('Helvetica', label, 9)
        page_ops.append({
            'op': 'text', 'font': 'Helvetica', 'size': 9,
            'x': PAGE_W - MARGIN_R - lw, 'y': 44,
            'text': label, 'color': MUTED,
        })
        page_ops.append({'op': 'rule', 'y': 56,
                         'x1': MARGIN_L, 'x2': PAGE_W - MARGIN_R,
                         'color': RULE, 'width': 0.4})




# ---------------------------------------------------------------------------
# Render content stream
# ---------------------------------------------------------------------------

FONT_ALIAS = {
    'Helvetica':            'F1',
    'Helvetica-Bold':       'F2',
    'Helvetica-Oblique':    'F3',
    'Helvetica-BoldOblique': 'F4',
}


def pdf_str_escape(s):
    return s.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')


def encode_winansi(s):
    """Encode to WinAnsiEncoding with bullet support."""
    out = bytearray()
    for c in s:
        if c == '\u2022':
            out.append(0x95)  # WinAnsi bullet
        elif ord(c) < 128:
            out.append(ord(c))
        elif ord(c) < 256:
            out.append(ord(c))
        else:
            out.append(ord('?'))
    return bytes(out)


def build_content_stream(ops):
    parts = []
    cur_color = None
    cur_stroke = None

    # Filled shapes first (so text renders on top)
    for op in ops:
        if op['op'] == 'rect_fill':
            r, g, b = op['color']
            parts.append(f"{r:.3f} {g:.3f} {b:.3f} rg\n".encode('ascii'))
            parts.append(f"{op['x']} {op['y']} {op['w']} {op['h']} re f\n".encode('ascii'))
            cur_color = None  # force reset for text

    # Stroked rules
    for op in ops:
        if op['op'] == 'rule':
            r, g, b = op['color']
            parts.append(f"{r:.3f} {g:.3f} {b:.3f} RG\n".encode('ascii'))
            parts.append(f"{op['width']} w\n".encode('ascii'))
            if op.get('vert_bar'):
                parts.append(
                    f"{op['x']} {op['y_top']} m {op['x']} {op['y_bot']} l S\n".encode('ascii'))
            else:
                parts.append(
                    f"{op['x1']} {op['y']} m {op['x2']} {op['y']} l S\n".encode('ascii'))

    # Text last, in one BT/ET
    parts.append(b'BT\n')
    cur_font = None
    cur_size = None
    cur_color = None
    for op in ops:
        if op['op'] != 'text':
            continue
        if (op['font'], op['size']) != (cur_font, cur_size):
            parts.append(f"/{FONT_ALIAS[op['font']]} {op['size']} Tf\n".encode('ascii'))
            cur_font, cur_size = op['font'], op['size']
        if op['color'] != cur_color:
            r, g, b = op['color']
            parts.append(f"{r:.3f} {g:.3f} {b:.3f} rg\n".encode('ascii'))
            cur_color = op['color']
        parts.append(f"1 0 0 1 {op['x']:.2f} {op['y']:.2f} Tm\n".encode('ascii'))
        encoded = encode_winansi(op['text'])
        parts.append(b'(')
        parts.append(pdf_str_escape(encoded.decode('latin-1')).encode('latin-1'))
        parts.append(b') Tj\n')
    parts.append(b'ET\n')
    return b''.join(parts)




# ---------------------------------------------------------------------------
# PDF object assembler
# ---------------------------------------------------------------------------

def build_pdf(pages_ops, out_path, doc_title='Document'):
    objects = [None]  # 1-indexed

    def add(body):
        objects.append(body)
        return len(objects) - 1

    f1 = add(b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica '
             b'/Encoding /WinAnsiEncoding >>')
    f2 = add(b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold '
             b'/Encoding /WinAnsiEncoding >>')
    f3 = add(b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Oblique '
             b'/Encoding /WinAnsiEncoding >>')
    f4 = add(b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-BoldOblique '
             b'/Encoding /WinAnsiEncoding >>')

    resources = (
        f"<< /Font << /F1 {f1} 0 R /F2 {f2} 0 R /F3 {f3} 0 R /F4 {f4} 0 R >> "
        f"/ProcSet [/PDF /Text] >>"
    ).encode('ascii')

    pages_id = add(None)  # placeholder

    page_obj_ids = []
    for ops in pages_ops:
        cs = build_content_stream(ops)
        cs_z = zlib.compress(cs)
        body = (
            f"<< /Length {len(cs_z)} /Filter /FlateDecode >>\nstream\n"
        ).encode('ascii') + cs_z + b"\nendstream"
        cid = add(body)
        page_body = (
            f"<< /Type /Page /Parent {pages_id} 0 R "
            f"/MediaBox [0 0 {PAGE_W} {PAGE_H}] /Resources "
        ).encode('ascii') + resources + (
            f" /Contents {cid} 0 R >>"
        ).encode('ascii')
        page_obj_ids.append(add(page_body))

    kids = ' '.join(f"{p} 0 R" for p in page_obj_ids)
    objects[pages_id] = (
        f"<< /Type /Pages /Count {len(page_obj_ids)} /Kids [{kids}] >>"
    ).encode('ascii')

    # PDF document info
    safe_title = normalize_text(doc_title)
    info = (
        f"<< /Title ({pdf_str_escape(safe_title)}) "
        f"/Producer (build_pdf.py / Kiro) "
        f"/Creator (build_pdf.py) >>"
    ).encode('latin-1')
    info_id = add(info)

    catalog_id = add(
        f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode('ascii')
    )

    out = bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n')
    offsets = [0] * len(objects)
    for i in range(1, len(objects)):
        offsets[i] = len(out)
        out += f"{i} 0 obj\n".encode('ascii') + objects[i] + b'\nendobj\n'
    xref = len(out)
    out += f"xref\n0 {len(objects)}\n".encode('ascii')
    out += b'0000000000 65535 f \n'
    for i in range(1, len(objects)):
        out += f"{offsets[i]:010d} 00000 n \n".encode('ascii')
    out += (
        f"trailer\n<< /Size {len(objects)} /Root {catalog_id} 0 R "
        f"/Info {info_id} 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    ).encode('ascii')

    Path(out_path).write_bytes(bytes(out))
    return out_path




# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    src = sys.argv[1] if len(sys.argv) > 1 else 'neonatal_respiratory_diseases.md'
    dst = sys.argv[2] if len(sys.argv) > 2 else 'neonatal_respiratory_diseases.pdf'
    md = Path(src).read_text(encoding='utf-8')

    # Drop the first H1 from body content if it's used only as document title.
    # We treat the leading "# Title" as the document/cover title.
    lines = md.splitlines()
    title = "Document"
    body_md = md
    for j, ln in enumerate(lines):
        if ln.startswith('# '):
            title = ln[2:].strip()
            # Strip emphasis from title
            title = re.sub(r'[*_`]+', '', title)
            # Remove this single line
            body_md = "\n".join(lines[:j] + lines[j + 1:])
            break

    blocks = list(parse_markdown(body_md))
    pages = layout(blocks)

    cover = cover_page(
        title=normalize_text(title),
        subtitle="Word-for-word translation of a Persian medical lecture",
        note="Organized by subtopic",
        source_note="Translated from audio transcription",
    )
    all_pages = [cover] + pages

    add_page_chrome(all_pages, doc_title=title, has_cover=True)
    build_pdf(all_pages, dst, doc_title=title)
    print(f"Wrote {dst} ({len(all_pages)} pages)")


if __name__ == '__main__':
    main()
