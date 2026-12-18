"""Gera favicons, ícones do app e a imagem de compartilhamento (og-image).

Uso: python tools/icons.py   (precisa de pymupdf; usa as fontes Segoe UI do Windows)
"""
import struct
import sys
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import ROOT, logo_svg  # noqa: E402

BG = '#F2F5EF'


def svg_png(svg, size):
    doc = pymupdf.open(stream=svg.encode(), filetype='svg')
    page = doc[0]
    zoom = size / page.rect.width
    return page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=True).tobytes('png')


def save(name, data):
    (ROOT / name).write_bytes(data)


save('favicon-32.png', svg_png(logo_svg(32), 32))
save('apple-touch-icon.png', svg_png(logo_svg(180, BG, .12), 180))
save('icon-192.png', svg_png(logo_svg(192, BG, .12), 192))
save('icon-512.png', svg_png(logo_svg(512, BG, .12), 512))
save('icon-maskable-512.png', svg_png(logo_svg(512, BG, .26), 512))

imgs = [(s, svg_png(logo_svg(s), s)) for s in (16, 32, 48)]
hdr = struct.pack('<HHH', 0, 1, len(imgs))
offset = 6 + 16 * len(imgs)
entries, blobs = b'', b''
for s, png in imgs:
    entries += struct.pack('<BBBBHHII', s, s, 0, 0, 1, 32, len(png), offset + len(blobs))
    blobs += png
save('favicon.ico', hdr + entries + blobs)

# og-image 1200x630
W, H = 1200, 630
doc = pymupdf.open()
page = doc.new_page(width=W, height=H)
page.draw_rect(page.rect, color=None, fill=(0.949, 0.961, 0.937))
page.draw_rect(pymupdf.Rect(40, 40, W - 40, H - 40), color=None, fill=(1, 1, 1), radius=0.07)
heavy = 'C:/Windows/Fonts/seguibl.ttf'
bold = 'C:/Windows/Fonts/segoeuib.ttf'
page.insert_font(fontname='hv', fontfile=heavy)
page.insert_font(fontname='bd', fontfile=bold)
fh = pymupdf.Font(fontfile=heavy)
ink = (0.063, 0.129, 0.247)
green = (0.0, 0.518, 0.239)
yellow = (1.0, 0.824, 0.122)
fs = 70
y = 238
for texto, destaque in [('Tudo que o Brasil', False), ('já foi campeão', True), ('mundial', True)]:
    if destaque:
        wl = fh.text_length(texto, fs)
        page.draw_rect(pymupdf.Rect(104, y + 4, 96 + wl, y + 18), color=None, fill=yellow, radius=0.5)
    page.insert_text((100, y), texto, fontname='hv', fontfile=heavy, fontsize=fs, color=green if destaque else ink)
    y += 84
page.insert_text((100, y + 26), 'Todos os títulos mundiais do Brasil, com fontes', fontname='bd', fontfile=bold,
                 fontsize=28, color=(0.37, 0.42, 0.51))
page.insert_text((100, 120), 'Brasil no Topo do Mundo', fontname='hv', fontfile=heavy, fontsize=32, color=ink)
logo = pymupdf.open(stream=logo_svg(400).encode(), filetype='svg')
logo_pdf = pymupdf.open('pdf', logo.convert_to_pdf())
page.show_pdf_page(pymupdf.Rect(800, 150, 1120, 470), logo_pdf, 0)
save('og-image.png', page.get_pixmap(matrix=pymupdf.Matrix(1, 1), alpha=False).tobytes('png'))
print('ícones e og-image gerados em', ROOT)
