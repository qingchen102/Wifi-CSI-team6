# -*- coding: utf-8 -*-
"""把项目里的 Markdown 报告转成 Word（.docx）。

只覆盖本项目实际用到的语法：# 标题、表格、```代码块```、- 列表、1. 列表、**加粗**、`行内代码`、---分隔线。
用法: python md2docx.py 输入.md 输出.docx "文档标题"
"""
import os
import re
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Cm

BODY_FONT = '宋体'
HEAD_FONT = '黑体'
CODE_FONT = 'Consolas'


def set_run_font(run, name, size=None, bold=None, color=None):
    run.font.name = name
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn('w:rFonts'))
    if rfonts is None:
        rfonts = OxmlElement('w:rFonts')
        rpr.append(rfonts)
    rfonts.set(qn('w:eastAsia'), name)
    rfonts.set(qn('w:ascii'), name)
    rfonts.set(qn('w:hAnsi'), name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color


def shade(paragraph, hexcolor):
    pPr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hexcolor)
    pPr.append(shd)


INLINE = re.compile(r'(\*\*.+?\*\*|`[^`]+`)')


def add_rich(paragraph, text, size=10.5, font=BODY_FONT):
    for seg in INLINE.split(text):
        if not seg:
            continue
        if seg.startswith('**') and seg.endswith('**'):
            r = paragraph.add_run(seg[2:-2])
            set_run_font(r, font, size, bold=True)
        elif seg.startswith('`') and seg.endswith('`'):
            r = paragraph.add_run(seg[1:-1])
            set_run_font(r, CODE_FONT, size - 0.5)
            r.font.color.rgb = RGBColor(0xC7, 0x25, 0x4E)
        else:
            r = paragraph.add_run(seg)
            set_run_font(r, font, size)


def add_table(doc, rows):
    ncol = len(rows[0])
    t = doc.add_table(rows=0, cols=ncol)
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        cells = t.add_row().cells
        for j, cell in enumerate(row[:ncol]):
            cells[j].text = ''
            p = cells[j].paragraphs[0]
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            add_rich(p, cell.strip(), size=9)
            if i == 0:
                for r in p.runs:
                    r.font.bold = True
    # 表头跨页重复
    trPr = t.rows[0]._tr.get_or_add_trPr()
    tblHeader = OxmlElement('w:tblHeader')
    tblHeader.set(qn('w:val'), 'true')
    trPr.append(tblHeader)
    doc.add_paragraph()


def convert(md_path, docx_path, title=None):
    with open(md_path, 'r', encoding='utf-8') as f:
        lines = f.read().split('\n')

    doc = Document()
    sec = doc.sections[0]
    sec.left_margin = sec.right_margin = Cm(2.4)
    sec.top_margin = sec.bottom_margin = Cm(2.2)

    style = doc.styles['Normal']
    style.font.name = BODY_FONT
    style.font.size = Pt(10.5)
    style.element.rPr.rFonts.set(qn('w:eastAsia'), BODY_FONT)

    i = 0
    n = len(lines)
    first_h1 = True
    while i < n:
        line = lines[i]
        s = line.strip()

        if s.startswith('```'):
            i += 1
            block = []
            while i < n and not lines[i].strip().startswith('```'):
                block.append(lines[i])
                i += 1
            i += 1
            for b in block:
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.0
                r = p.add_run(b if b else ' ')
                set_run_font(r, CODE_FONT, 8.5)
                shade(p, 'F5F5F5')
            doc.add_paragraph()
            continue

        if s.strip() in ('<<PAGEBREAK>>', '<!-- pagebreak -->'):
            doc.add_page_break()
            i += 1
            continue

        m_img = re.match(r'^!\[(.*?)\]\((.+?)\)$', s)
        if m_img:
            alt, rel = m_img.group(1), m_img.group(2)
            img = rel if os.path.isabs(rel) else os.path.join(os.path.dirname(os.path.abspath(md_path)), rel)
            if os.path.exists(img):
                pic = doc.add_paragraph()
                pic.alignment = WD_ALIGN_PARAGRAPH.CENTER
                pic.paragraph_format.space_before = Pt(8)
                pic.paragraph_format.space_after = Pt(2)
                pic.add_run().add_picture(img, width=Cm(15.4))
                if alt:
                    cap = doc.add_paragraph()
                    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    cap.paragraph_format.space_after = Pt(10)
                    add_rich(cap, alt, size=9, font=BODY_FONT)
            i += 1
            continue

        if s.startswith('|') and i + 1 < n and re.match(r'^\|[\s:\-\|]+\|$', lines[i + 1].strip()):
            rows = []
            header = [c for c in s.strip('|').split('|')]
            rows.append(header)
            i += 2
            while i < n and lines[i].strip().startswith('|'):
                rows.append([c for c in lines[i].strip().strip('|').split('|')])
                i += 1
            add_table(doc, rows)
            continue

        if s.startswith('#### '):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            add_rich(p, s[5:], size=10.5, font=HEAD_FONT)
            for r in p.runs:
                r.font.bold = True
        elif s.startswith('### '):
            p = doc.add_heading(level=2)
            p.paragraph_format.space_before = Pt(12)
            add_rich(p, s[4:], size=12, font=HEAD_FONT)
        elif s.startswith('## '):
            p = doc.add_heading(level=1)
            p.paragraph_format.space_before = Pt(16)
            add_rich(p, s[3:], size=14, font=HEAD_FONT)
        elif s.startswith('# '):
            p = doc.add_heading(level=0)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_rich(p, s[2:], size=18, font=HEAD_FONT)
            if first_h1:
                first_h1 = False
                if title:
                    q = doc.add_paragraph()
                    q.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    add_rich(q, title, size=10, font=BODY_FONT)
        elif s.startswith('> '):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.6)
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(6)
            add_rich(p, s[2:], size=9.5)
            for r in p.runs:
                r.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
        elif s == '---':
            pass
        elif s.startswith('- '):
            p = doc.add_paragraph(style='List Bullet')
            p.paragraph_format.space_after = Pt(2)
            add_rich(p, s[2:])
        elif re.match(r'^\d+\.\s', s):
            m_num = re.match(r'^(\d+)\.\s+(.*)$', s)
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.8)
            p.paragraph_format.first_line_indent = Cm(-0.8)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.35
            add_rich(p, m_num.group(1) + '. ' + m_num.group(2))
        elif s == '':
            pass
        else:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.35
            nxt = next((x.strip() for x in lines[i + 1:] if x.strip()), '')
            if nxt.startswith('!['):
                p.paragraph_format.keep_with_next = True
            add_rich(p, s)
        i += 1

    doc.save(docx_path)
    print('written %s' % docx_path)


if __name__ == '__main__':
    convert(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
