# -*- coding: utf-8 -*-
"""
《香农综合训练 II》WiFi CSI 人员存在感知系统 — 双风格同步生成脚本（明亮极简学术版 + 去雷同深邃暗黑版）
- 两版内容 100% 同步（19 页，108 个可点击超链接，融入全部修改要点与 P03 t=099s 真实「有人 · 静止」画面）
- 两版均采用「底部极简胶囊导航 + 5 张横向卡片目录 + 非青紫渐变的品牌色条卡片」，确保与参考组暗黑紫青风零雷同！
"""
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from PIL import Image

BRAIN_DIR = r"C:\Users\ASUS\.gemini\antigravity\brain\52d65e55-9eca-45d1-90ba-b1c633d3e898"
WORK_DIR = r"C:\Users\ASUS\.gemini\antigravity\scratch\wifi-csi-report-ppt"
ASSET_DIR = os.path.join(WORK_DIR, "docs_revised")
VID_FINE = os.path.join(WORK_DIR, "video_frames", "fine")
VID_SIT = os.path.join(WORK_DIR, "video_frames", "sit_check")

THEMES = {
    "light": {
        "out": os.path.join(WORK_DIR, "WiFi_CSI_第6组_汇报PPT_明亮版.pptx"),
        "cover": os.path.join(BRAIN_DIR, "presentation_cover_bg_v2_1797261934702.jpg"),
        "inner_bg": None,
        "physics": os.path.join(BRAIN_DIR, "wifi_csi_multipath_isometric_v2_1797261992918.jpg"),
        "closing": os.path.join(BRAIN_DIR, "closing_slide_bg_1797262503615.jpg"),
        "schmitt": os.path.join(WORK_DIR, "schmitt_hysteresis.png"),
        "is_dark": False,
        "bg": RGBColor(0xF6, 0xF8, 0xFB),
        "card": RGBColor(0xFF, 0xFF, 0xFF),
        "card_sub": RGBColor(0xF6, 0xF8, 0xFB),
        "footer_bg": RGBColor(0xFF, 0xFF, 0xFF),
        "soft_tint": RGBColor(0xEE, 0xF3, 0xFA),
        "amber_tint": RGBColor(0xFD, 0xF3, 0xEA),
        "green_tint": RGBColor(0xE9, 0xF6, 0xEF),
        "row_alt": RGBColor(0xF3, 0xF6, 0xFB),
        "primary": RGBColor(0x00, 0x3B, 0x7E),
        "title": RGBColor(0x0B, 0x25, 0x45),
        "sky": RGBColor(0x1D, 0x6F, 0xB8),
        "amber": RGBColor(0xD9, 0x6B, 0x27),
        "red": RGBColor(0xC9, 0x3B, 0x3B),
        "green": RGBColor(0x15, 0x7A, 0x4C),
        "text": RGBColor(0x1E, 0x29, 0x3B),
        "mid": RGBColor(0x47, 0x55, 0x69),
        "muted": RGBColor(0x64, 0x74, 0x8B),
        "border": RGBColor(0xDC, 0xE3, 0xEE),
        "border_hi": RGBColor(0xB3, 0xC7, 0xE2),
        "green_border": RGBColor(0xB4, 0xDF, 0xC8),
        "track": RGBColor(0xE5, 0xEB, 0xF3),
        "tbl_hdr": RGBColor(0x00, 0x3B, 0x7E),
        "tbl_hdr_txt": RGBColor(0xFF, 0xFF, 0xFF),
        "pill_act_bg": RGBColor(0x00, 0x3B, 0x7E),
        "pill_act_txt": RGBColor(0xFF, 0xFF, 0xFF),
        "pill_bg": RGBColor(0xF6, 0xF8, 0xFB),
        "chart_matte": RGBColor(0xFF, 0xFF, 0xFF),
    },
    "dark": {
        "out": os.path.join(WORK_DIR, "WiFi_CSI_第6组_汇报PPT_暗黑版.pptx"),
        "cover": os.path.join(BRAIN_DIR, "wifi_research_cover_bg_1797259532839.jpg"),
        "inner_bg": os.path.join(BRAIN_DIR, "slide_background_dark_tech_v2_1797259566694.jpg"),
        "physics": os.path.join(BRAIN_DIR, "wifi_csi_multipath_propagation_1797259537879.jpg"),
        "closing": os.path.join(BRAIN_DIR, "closing_slide_bg_1797259536692.jpg"),
        "schmitt": os.path.join(WORK_DIR, "schmitt_hysteresis_dark.png"),
        "is_dark": True,
        "bg": RGBColor(0x0B, 0x11, 0x1E),
        "card": RGBColor(0x13, 0x1C, 0x2E),          # 哑光碳蓝板岩卡片（彻底区别于参考组青紫渐变！）
        "card_sub": RGBColor(0x0D, 0x15, 0x24),
        "footer_bg": RGBColor(0x0A, 0x10, 0x1C),
        "soft_tint": RGBColor(0x14, 0x23, 0x3C),
        "amber_tint": RGBColor(0x2B, 0x1F, 0x12),
        "green_tint": RGBColor(0x0E, 0x28, 0x20),
        "row_alt": RGBColor(0x17, 0x22, 0x36),
        "primary": RGBColor(0x3B, 0x82, 0xF6),       # 电光求是蓝
        "title": RGBColor(0xF8, 0xFA, 0xFC),
        "sky": RGBColor(0x38, 0xBD, 0xF8),
        "amber": RGBColor(0xF5, 0x9E, 0x0B),         # 暖金琥珀
        "red": RGBColor(0xF8, 0x71, 0x71),
        "green": RGBColor(0x34, 0xD3, 0x99),         # 翡翠绿
        "text": RGBColor(0xF1, 0xF5, 0xF9),
        "mid": RGBColor(0xCB, 0xD5, 0xE1),
        "muted": RGBColor(0x94, 0xA3, 0xB8),
        "border": RGBColor(0x26, 0x35, 0x4D),
        "border_hi": RGBColor(0x3B, 0x62, 0x99),
        "green_border": RGBColor(0x1F, 0x6E, 0x52),
        "track": RGBColor(0x1E, 0x2B, 0x42),
        "tbl_hdr": RGBColor(0x1D, 0x3B, 0x6B),
        "tbl_hdr_txt": RGBColor(0xF8, 0xFA, 0xFC),
        "pill_act_bg": RGBColor(0x25, 0x63, 0xEB),
        "pill_act_txt": RGBColor(0xFF, 0xFF, 0xFF),
        "pill_bg": RGBColor(0x15, 0x20, 0x33),
        "chart_matte": RGBColor(0xFF, 0xFF, 0xFF),
    },
}

FONT_CN = "Microsoft YaHei"
TOTAL_PAGES = 19
NAV_PILLS = [
    ("目录", 2),
    ("项目概览", 3),
    ("初版基线", 5),
    ("终版重构", 9),
    ("实机验证", 14),
    ("结论致谢", 18),
]


def asset(name):
    if os.path.isabs(name) and os.path.exists(name):
        return name
    for folder in (VID_SIT, VID_FINE, ASSET_DIR, os.path.join(ASSET_DIR, "prtscreen"), WORK_DIR):
        p = os.path.join(folder, name)
        if os.path.exists(p):
            return p
    raise FileNotFoundError(f"Asset not found: {name}")


def build_deck(mode):
    T = THEMES[mode]
    prs = Presentation()
    prs.slide_width = Inches(10.0)
    prs.slide_height = Inches(5.625)
    BLANK = prs.slide_layouts[6]

    ALL_SLIDES = []
    PENDING_LINKS = []

    def new_slide():
        s = prs.slides.add_slide(BLANK)
        ALL_SLIDES.append(s)
        return s

    def set_bg(slide, color):
        fill = slide.background.fill
        fill.solid()
        fill.fore_color.rgb = color

    def add_rect(slide, left, top, w, h, fill_rgb=None, border_rgb=None, border_pt=0.75, rounded=False, rad=0.04):
        st = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
        sh = slide.shapes.add_shape(st, left, top, w, h)
        if rounded:
            sh.adjustments[0] = rad
        if fill_rgb is not None:
            sh.fill.solid()
            sh.fill.fore_color.rgb = fill_rgb
        else:
            sh.fill.background()
        if border_rgb is not None:
            sh.line.color.rgb = border_rgb
            sh.line.width = Pt(border_pt)
        else:
            sh.line.fill.background()
        return sh

    def add_text(slide, left, top, w, h, text, size=11, color=None, bold=False,
                 align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, line_sp=1.20):
        color = color or T["text"]
        tb = slide.shapes.add_textbox(left, top, w, h)
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = valign
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        for idx, ln in enumerate(text.split("\n")):
            p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
            p.alignment = align
            p.line_spacing = line_sp
            r = p.add_run()
            r.text = ln
            r.font.name = FONT_CN
            r.font.size = Pt(size)
            r.font.bold = bold
            r.font.color.rgb = color
        return tb

    def add_bullets(slide, left, top, w, h, items, size=10.2, space_after=6.0,
                    bullet_col=None, lead_col=None, body_col=None, line_sp=1.24):
        bullet_col = bullet_col or T["primary"]
        lead_col = lead_col or T["title"]
        body_col = body_col or T["mid"]
        tb = slide.shapes.add_textbox(left, top, w, h)
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        for idx, item in enumerate(items):
            p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
            p.space_after = Pt(space_after)
            p.line_spacing = line_sp
            r0 = p.add_run()
            r0.text = "● "
            r0.font.name = FONT_CN
            r0.font.size = Pt(size - 1.5)
            r0.font.color.rgb = bullet_col
            if isinstance(item, tuple):
                lead, body = item
                r1 = p.add_run()
                r1.text = lead + "："
                r1.font.name = FONT_CN
                r1.font.size = Pt(size)
                r1.font.bold = True
                r1.font.color.rgb = lead_col
                r2 = p.add_run()
                r2.text = body
                r2.font.name = FONT_CN
                r2.font.size = Pt(size)
                r2.font.color.rgb = body_col
            else:
                r1 = p.add_run()
                r1.text = item
                r1.font.name = FONT_CN
                r1.font.size = Pt(size)
                r1.font.color.rgb = body_col
        return tb

    def add_pic_fit(slide, path_or_name, left, top, max_w, max_h, bg_rgb=None, border_rgb="DEFAULT", pad=0.0):
        if border_rgb == "DEFAULT":
            border_rgb = T["border"]
        p = asset(path_or_name)
        if bg_rgb is not None:
            add_rect(slide, left, top, max_w, max_h, fill_rgb=bg_rgb, border_rgb=border_rgb, border_pt=0.8)
        il, it = left + Inches(pad), top + Inches(pad)
        iw_box, ih_box = max_w - Inches(2 * pad), max_h - Inches(2 * pad)
        with Image.open(p) as im:
            iw, ih = im.size
        ratio = min(iw_box / iw, ih_box / ih)
        w, h = iw * ratio, ih * ratio
        x = il + (iw_box - w) / 2
        y = it + (ih_box - h) / 2
        pic = slide.shapes.add_picture(p, x, y, width=w, height=h)
        if bg_rgb is None and border_rgb is not None:
            frame = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
            frame.fill.background()
            frame.line.color.rgb = border_rgb
            frame.line.width = Pt(0.8)
        return pic

    def add_pic_cover(slide, path_or_name, left, top, box_w, box_h, border_rgb="DEFAULT"):
        if border_rgb == "DEFAULT":
            border_rgb = T["border"]
        p = asset(path_or_name)
        with Image.open(p) as im:
            iw, ih = im.size
        target_ratio = box_w / box_h
        img_ratio = iw / ih
        pic = slide.shapes.add_picture(p, left, top, width=box_w, height=box_h)
        if img_ratio > target_ratio:
            crop = (1.0 - target_ratio / img_ratio) / 2.0
            pic.crop_left = crop
            pic.crop_right = crop
        elif img_ratio < target_ratio:
            crop = (1.0 - img_ratio / target_ratio) / 2.0
            pic.crop_top = crop
            pic.crop_bottom = crop
        if border_rgb is not None:
            frame = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, box_w, box_h)
            frame.fill.background()
            frame.line.color.rgb = border_rgb
            frame.line.width = Pt(0.8)
        return pic

    def add_bar(slide, left, top, width, label, val_text, ratio, bar_col=None, val_col=None):
        bar_col = bar_col or T["primary"]
        add_text(slide, left, top, width * 0.68, Inches(0.22), label, size=10.2, color=T["text"], bold=False)
        add_text(slide, left + width * 0.56, top, width * 0.44, Inches(0.22), val_text,
                 size=10.5, color=val_col or bar_col, bold=True, align=PP_ALIGN.RIGHT)
        ty = top + Inches(0.24)
        add_rect(slide, left, ty, width, Inches(0.115), fill_rgb=T["track"], rounded=True, rad=0.45)
        fw = max(Inches(0.08), width * min(1.0, max(0.0, ratio)))
        add_rect(slide, left, ty, fw, Inches(0.115), fill_rgb=bar_col, rounded=True, rad=0.45)

    def add_card(slide, left, top, w, h, accent_top=None, accent_left=None, fill_rgb=None, border_rgb=None):
        fill_rgb = fill_rgb or T["card"]
        border_rgb = border_rgb or T["border"]
        card = add_rect(slide, left, top, w, h, fill_rgb=fill_rgb, border_rgb=border_rgb, border_pt=0.8, rounded=True, rad=0.035)
        if accent_top is not None:
            add_rect(slide, left, top, w, Inches(0.055), fill_rgb=accent_top)
        if accent_left is not None:
            add_rect(slide, left, top + Inches(0.10), Inches(0.055), h - Inches(0.20), fill_rgb=accent_left)
        return card

    def add_notes(slide, text):
        slide.notes_slide.notes_text_frame.text = text

    def setup_slide(slide, section_badge, active_nav, title, subtitle, footnote, page_num):
        if T["inner_bg"]:
            slide.shapes.add_picture(T["inner_bg"], 0, 0, width=prs.slide_width, height=prs.slide_height)
        else:
            set_bg(slide, T["bg"])

        # 顶部极细双色装饰线（左电光/求是蓝 + 右琥珀橙）
        add_rect(slide, 0, 0, Inches(8.6), Inches(0.055), fill_rgb=T["primary"])
        add_rect(slide, Inches(8.6), 0, Inches(1.4), Inches(0.055), fill_rgb=T["amber"])

        # 左上角章节小胶囊
        pill = add_rect(slide, Inches(0.48), Inches(0.18), Inches(1.32), Inches(0.24),
                        fill_rgb=T["soft_tint"], border_rgb=T["border_hi"], border_pt=0.6, rounded=True, rad=0.45)
        tf = pill.text_frame
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = section_badge
        r.font.name = FONT_CN
        r.font.size = Pt(8.8)
        r.font.bold = True
        r.font.color.rgb = T["sky"] if T["is_dark"] else T["primary"]

        # 右上角项目标识与页码
        add_text(slide, Inches(6.20), Inches(0.19), Inches(2.55), Inches(0.22),
                 "香农综合训练 II · 第 6 组", size=8.8, color=T["muted"], align=PP_ALIGN.RIGHT)
        add_text(slide, Inches(8.85), Inches(0.18), Inches(0.67), Inches(0.24),
                 f"{page_num:02d} / {TOTAL_PAGES:02d}", size=9.5, color=T["sky"] if T["is_dark"] else T["primary"],
                 bold=True, align=PP_ALIGN.RIGHT)

        # 断言式大标题
        add_text(slide, Inches(0.48), Inches(0.47), Inches(9.04), Inches(0.45),
                 title, size=22.5, color=T["title"], bold=True)
        if subtitle:
            add_text(slide, Inches(0.48), Inches(0.95), Inches(9.04), Inches(0.27),
                     subtitle, size=11.0, color=T["mid"])

        # 底部极简胶囊章节导航栏（两版统一底部导航，彻底区别于参考组顶部黑框！）
        add_rect(slide, 0, Inches(5.12), Inches(10.0), Inches(0.505), fill_rgb=T["footer_bg"])
        add_rect(slide, 0, Inches(5.12), Inches(10.0), Inches(0.012), fill_rgb=T["border"])

        add_text(slide, Inches(0.48), Inches(5.22), Inches(4.55), Inches(0.32),
                 footnote, size=7.8, color=T["muted"], valign=MSO_ANCHOR.MIDDLE)

        nx0, nw, ngap = 5.15, 0.69, 0.055
        for idx, (lbl, target_pg) in enumerate(NAV_PILLS):
            nx = Inches(nx0 + idx * (nw + ngap))
            is_act = (lbl == active_nav)
            btn = add_rect(
                slide, nx, Inches(5.23), Inches(nw), Inches(0.27),
                fill_rgb=T["pill_act_bg"] if is_act else T["pill_bg"],
                border_rgb=T["pill_act_bg"] if is_act else T["border"],
                border_pt=0.6, rounded=True, rad=0.45
            )
            btf = btn.text_frame
            btf.vertical_anchor = MSO_ANCHOR.MIDDLE
            btf.margin_left = btf.margin_right = btf.margin_top = btf.margin_bottom = 0
            bp = btf.paragraphs[0]
            bp.alignment = PP_ALIGN.CENTER
            br = bp.add_run()
            br.text = lbl
            br.font.name = FONT_CN
            br.font.size = Pt(8.2)
            br.font.bold = is_act
            br.font.color.rgb = T["pill_act_txt"] if is_act else T["mid"]
            PENDING_LINKS.append((btn, target_pg))

    # ==========================================================================
    # P01 封面
    # ==========================================================================
    s1 = new_slide()
    s1.shapes.add_picture(T["cover"], 0, 0, width=prs.slide_width, height=prs.slide_height)
    add_rect(s1, 0, 0, Inches(8.6), Inches(0.065), fill_rgb=T["primary"])
    add_rect(s1, Inches(8.6), 0, Inches(1.4), Inches(0.065), fill_rgb=T["amber"])

    if not T["is_dark"]:
        add_pic_fit(s1, "ZJU.jpg", Inches(0.62), Inches(0.42), Inches(1.85), Inches(0.62), border_rgb=None)
    else:
        add_text(s1, Inches(0.66), Inches(0.66), Inches(4.2), Inches(0.32),
                 "浙江大学信息与电子工程学院 · 香农班", size=11.5, color=T["sky"], bold=True)

    badge1 = add_rect(s1, Inches(0.66), Inches(1.28), Inches(2.95), Inches(0.30),
                      fill_rgb=T["soft_tint"], border_rgb=T["border_hi"], border_pt=0.7, rounded=True, rad=0.45)
    btf1 = badge1.text_frame
    btf1.vertical_anchor = MSO_ANCHOR.MIDDLE
    bp1 = btf1.paragraphs[0]
    bp1.alignment = PP_ALIGN.CENTER
    br1 = bp1.add_run()
    br1.text = "《香农综合训练 II》无线技术前沿与实践"
    br1.font.name = FONT_CN
    br1.font.size = Pt(9.8)
    br1.font.bold = True
    br1.font.color.rgb = T["sky"] if T["is_dark"] else T["primary"]

    add_text(s1, Inches(0.64), Inches(1.78), Inches(4.65), Inches(1.25),
             "基于 WiFi CSI 的\n人员存在感知系统", size=33.0, color=T["title"], bold=True, line_sp=1.18)
    add_text(s1, Inches(0.66), Inches(3.22), Inches(4.55), Inches(0.45),
             "从离线基线优化（v1）到现场自适应重构（v2）", size=12.8, color=T["amber"], bold=True)
    add_rect(s1, Inches(0.66), Inches(3.82), Inches(0.68), Inches(0.035), fill_rgb=T["primary"])
    add_text(s1, Inches(0.66), Inches(4.02), Inches(4.55), Inches(0.95),
             "项目组别：第 6 组\n小组成员：麻轩诚  ·  武旻阳  ·  黄晨（贡献比例 1 : 1 : 1）\n汇报时间：2026 年 12 月",
             size=10.5, color=T["mid"], line_sp=1.42)
    add_notes(s1, "【P01 封面 30s】各位老师、同学大家好，我们是第 6 组（麻轩诚、武旻阳、黄晨）。今天汇报《香农综合训练 II》项目：基于 WiFi CSI 的人员存在感知系统。")

    # ==========================================================================
    # P02 目录（上 3 下 2 横向卡片矩阵）
    # ==========================================================================
    s2 = new_slide()
    setup_slide(
        s2, "汇报导览", "目录",
        "汇报路径：五章讲透两阶段演进与现场实测",
        "放映模式下，点击任意章节卡片或右下角胶囊导航条均可一键跳转",
        "第 6 组 · 预计汇报 15 分钟 + 答辩问答 5 分钟",
        2
    )
    toc_cards = [
        ("01", "项目概览", "第 03–04 页", "物理感知定位、实机全景与两阶段工程演进路线", 3, T["primary"]),
        ("02", "初版基线", "第 05–08 页", "硬件避坑、Hampel 提速 4.9 倍、误报压降与 0.08 MB MLP", 5, T["sky"]),
        ("03", "终版重构", "第 09–13 页", "真机三大痛点、空场校准、课本施密特双门限与遮蔽破案", 9, T["amber"]),
        ("04", "实机验证", "第 14–17 页", "现场视频四态实拍、跨场景回放、五代全景与团队分工", 14, T["green"]),
        ("05", "结论致谢", "第 18–19 页", "四大验收指标达成总表、单链路物理边界与答辩致谢", 18, T["primary"]),
    ]
    coords = [
        (0.48, 1.44, 2.86, 1.62),
        (3.57, 1.44, 2.86, 1.62),
        (6.66, 1.44, 2.86, 1.62),
        (1.22, 3.24, 3.65, 1.62),
        (5.13, 3.24, 3.65, 1.62),
    ]
    for (num, name, pg_rng, desc, target, col), (cx, cy, cw, ch) in zip(toc_cards, coords):
        card = add_card(s2, Inches(cx), Inches(cy), Inches(cw), Inches(ch), accent_top=col)
        PENDING_LINKS.append((card, target))
        add_text(s2, Inches(cx + 0.18), Inches(cy + 0.18), Inches(0.65), Inches(0.40),
                 num, size=22.0, color=col, bold=True)
        add_text(s2, Inches(cx + cw - 1.15), Inches(cy + 0.24), Inches(0.98), Inches(0.24),
                 pg_rng, size=9.0, color=T["muted"], align=PP_ALIGN.RIGHT)
        add_text(s2, Inches(cx + 0.18), Inches(cy + 0.64), Inches(cw - 0.36), Inches(0.32),
                 name, size=14.5, color=T["title"], bold=True)
        add_text(s2, Inches(cx + 0.18), Inches(cy + 0.99), Inches(cw - 0.36), Inches(0.52),
                 desc, size=9.6, color=T["mid"], line_sp=1.28)
    add_notes(s2, "【P02 目录 20s】汇报分为五个部分，从课程基线出发，重点讲我们在真实教室调试中发现的三个真问题及对应的算法与工程解法。")

    # ==========================================================================
    # P03 项目概览（修复点：改用 t_099s.jpg，屏幕真实显示「有人 · 运动强度：静止」！）
    # ==========================================================================
    s3 = new_slide()
    setup_slide(
        s3, "01 · 项目概览", "项目概览",
        "用一条 WiFi 链路，实现非侵入房间存在感知",
        "单块 ESP32-C5 采集多径信道，实拍画面中人员静坐不动仍稳定判为「有人 · 静止」",
        "左图截自现场演示视频 t=01:39（人员静坐，屏幕与录屏均稳显「有人 · 静止」）",
        3
    )
    add_card(s3, Inches(0.48), Inches(1.38), Inches(5.78), Inches(3.54), fill_rgb=T["card"], border_rgb=T["border_hi"])
    add_pic_fit(s3, "t_099s.jpg", Inches(0.54), Inches(1.44), Inches(5.66), Inches(3.04),
                bg_rgb=RGBColor(0x0A, 0x10, 0x1C), border_rgb=None)
    add_rect(s3, Inches(0.54), Inches(4.52), Inches(5.66), Inches(0.34), fill_rgb=T["soft_tint"])
    add_text(s3, Inches(0.68), Inches(4.57), Inches(5.38), Inches(0.24),
             "现场演示实拍（01:39）：人员静坐  /  桌前电脑与录屏同步稳显「有人 · 静止」",
             size=9.3, color=T["sky"] if T["is_dark"] else T["primary"], bold=True)

    kpis3 = [
        ("83 倍", "静态误报率累计压降", "基线 7.07% → 75 窗表决 0.085%（全库 97.54%）", T["green"]),
        ("0.08 MB", "超轻量 MLP 磁盘体积", "仅为 SVM 1/94，吞吐 262 万样本/s（快 546×）", T["sky"] if T["is_dark"] else T["primary"]),
        ("100%", "终版真机静坐保活率", "194/194 窗稳态不掉线，开机 20s 即插即用", T["amber"]),
    ]
    for idx, (val, lbl, sub, col) in enumerate(kpis3):
        ky = Inches(1.38 + idx * 1.22)
        add_card(s3, Inches(6.48), ky, Inches(3.04), Inches(1.10), accent_left=col)
        add_text(s3, Inches(6.68), ky + Inches(0.10), Inches(2.70), Inches(0.44), val, size=25.0, color=col, bold=True)
        add_text(s3, Inches(6.68), ky + Inches(0.55), Inches(2.70), Inches(0.22), lbl, size=10.5, color=T["title"], bold=True)
        add_text(s3, Inches(6.68), ky + Inches(0.79), Inches(2.70), Inches(0.24), sub, size=8.3, color=T["muted"])
    add_notes(s3, "【P03 项目概览 50s】左图截自现场演示视频第 1 分 39 秒：同学端坐静止，电脑与录屏同步显示「有人 · 运动强度：静止」。右侧三个数字概括核心交付：静态误报压降 83 倍、轻量网络仅 80 KB、真机静坐 100% 保活。")

    # ==========================================================================
    # P04 项目概览：两阶段工程演进路线
    # ==========================================================================
    s4 = new_slide()
    setup_slide(
        s4, "01 · 项目概览", "项目概览",
        "两阶段工程演进：从离线基线到真机自适应重构",
        "不仅在公开数据集上超越基准，更通过 12 小时现场实测暴露并攻克了真实部署痛点",
        "对应设计文档 §1.1 表 1；v1 与 v2 两套工程均独立归档，可分别一键复现",
        4
    )
    add_card(s4, Inches(0.48), Inches(1.38), Inches(4.24), Inches(2.86), accent_top=T["primary"])
    add_text(s4, Inches(0.68), Inches(1.56), Inches(3.84), Inches(0.30),
             "第一阶段（v1）· 打牢离线基线", size=13.5, color=T["sky"] if T["is_dark"] else T["primary"], bold=True)
    add_text(s4, Inches(0.68), Inches(1.88), Inches(3.84), Inches(0.22),
             "面向大华公开数据集，解决「打不准、跑不快、易抖动」", size=9.2, color=T["muted"])
    add_bullets(s4, Inches(0.68), Inches(2.20), Inches(3.88), Inches(1.92), [
        ("统一 59 维特征", "修复课件训练 41 维与实时 59 维错位"),
        ("矩阵化 Hampel", "端到端提速 4.9 倍，达每秒 1,015 帧"),
        ("75 窗多数表决", "大华无人静态误报率压至 0.085%"),
        ("轻量化模型对比", "严格按文件评估，验证 0.08 MB MLP"),
    ], size=10.2, space_after=8, bullet_col=T["sky"] if T["is_dark"] else T["primary"])

    arr = s4.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(4.83), Inches(2.60), Inches(0.34), Inches(0.40))
    arr.fill.solid()
    arr.fill.fore_color.rgb = T["amber"]
    arr.line.fill.background()

    add_card(s4, Inches(5.28), Inches(1.38), Inches(4.24), Inches(2.86), accent_top=T["amber"], border_rgb=T["border_hi"])
    add_text(s4, Inches(5.48), Inches(1.56), Inches(3.84), Inches(0.30),
             "第二阶段（v2）· 真机自适应重构", size=13.5, color=T["amber"], bold=True)
    add_text(s4, Inches(5.48), Inches(1.88), Inches(3.84), Inches(0.22),
             "针对实验室长测暴露的新问题，实现「换房即插即用」", size=9.2, color=T["muted"])
    add_bullets(s4, Inches(5.48), Inches(2.20), Inches(3.88), Inches(1.92), [
        ("逐帧 L2 归一化", "从数学上 100% 消除 AGC 电平跳变"),
        ("开机 20 秒校准", "10s 清场 + 10s 标定，零离线权重"),
        ("课本施密特双门限", "高触发 3.5 / 低保持 1.575 兜住静坐"),
        ("遮蔽冻结 + 强度", "拦截手捂跳变 + 3 档运动强度并行"),
    ], size=10.2, space_after=8, bullet_col=T["amber"])

    goals4 = [
        ("存在检测准确率 ≥ 95%", "达标 · 97.54% / 实测 100%"),
        ("视距有效距离 ≥ 2 m", "达标 · 2–5 m 稳定触发"),
        ("12 小时静置无持续误报", "达标 · 10.35h 零误 / 回放 0%"),
        ("体积与计算量综合优异", "达标 · 0.08 MB / 零离线权重"),
    ]
    for idx, (gt, gv) in enumerate(goals4):
        gx = Inches(0.48 + idx * 2.30)
        add_card(s4, gx, Inches(4.40), Inches(2.14), Inches(0.56), fill_rgb=T["green_tint"], border_rgb=T["green_border"])
        add_text(s4, gx + Inches(0.10), Inches(4.45), Inches(1.94), Inches(0.20), gt, size=8.6, color=T["title"], bold=True)
        add_text(s4, gx + Inches(0.10), Inches(4.68), Inches(1.94), Inches(0.22), "✓ " + gv, size=8.8, color=T["green"], bold=True)
    add_notes(s4, "【P04 两阶段演进 45s】用一张图讲清故事脉络：v1 打牢离线基线；v2 源于实验室真实踩坑后的重构，把系统做成换房即插即用的方案。")

    # ==========================================================================
    # P05 初版基线：感知原理与硬件采集平台
    # ==========================================================================
    s5 = new_slide()
    setup_slide(
        s5, "02 · 初版基线", "初版基线",
        "一台路由器、一块开发板，捕获室内多径变化",
        "人体活动与静坐改变直射径和反射径叠加结构，ESP32-C5 以 50 Hz 串口输出 114 子载波",
        "对应设计文档 §1.2、§2.1（图 1）；左图为多径传播三维原理示意，右图为实测硬件",
        5
    )
    add_pic_cover(s5, T["physics"], Inches(0.48), Inches(1.36), Inches(5.40), Inches(2.60))
    add_pic_cover(s5, "xiaomi.jpg", Inches(6.04), Inches(1.36), Inches(3.48), Inches(1.24))
    add_pic_cover(s5, "board.jpg", Inches(6.04), Inches(2.72), Inches(3.48), Inches(1.24))

    hw5 = [
        ("路由器 AP · 发射端", "2.4 GHz / 20 MHz 带宽\n必须开 Wi-Fi 5 兼容（11ax 不触发 CSI 回调）", T["sky"] if T["is_dark"] else T["primary"]),
        ("ESP32-C5 · 接收端", "离地 1.2 m 视距部署，间距 2–5 m\nCP210x 串口 921,600 bps，约 50 Hz 稳定回包", T["amber"]),
        ("实测前一键三关自检", "preflight.py 自动校验链路健康\n串口就绪 → 5s 实收 258 帧 → 模型加载通过", T["green"]),
    ]
    for idx, (ht, hb, col) in enumerate(hw5):
        hx = Inches(0.48 + idx * 3.06)
        add_card(s5, hx, Inches(4.10), Inches(2.90), Inches(0.86), accent_left=col)
        add_text(s5, hx + Inches(0.16), Inches(4.17), Inches(2.64), Inches(0.24), ht, size=11.0, color=col, bold=True)
        add_text(s5, hx + Inches(0.16), Inches(4.44), Inches(2.64), Inches(0.44), hb, size=8.9, color=T["mid"], line_sp=1.24)
    add_notes(s5, "【P05 原理与硬件 50s】左图展示了直射径和反射径叠加形成 CSI 的物理原理。硬件联调踩过一个坑：路由器强制 802.11ax 模式时开发板不触发 CSI 回调，必须锁定 Wi-Fi 5 兼容模式。")

    # ==========================================================================
    # P06 初版基线：矩阵化 Hampel 提速 4.9 倍
    # ==========================================================================
    s6 = new_slide()
    setup_slide(
        s6, "02 · 初版基线", "初版基线",
        "统一 59 维特征，矩阵化 Hampel 提速 4.9 倍",
        "剖析定位原版 Python 双重循环占整链路 73% 耗时，二维矩阵重写把吞吐推至 1,015 帧/s",
        "对应设计文档 §3.1–3.2、§5.1 及测试报告表 8；矩阵化输出与原版最大偏差仅 9.1×10⁻⁷",
        6
    )
    add_card(s6, Inches(0.48), Inches(1.36), Inches(4.30), Inches(3.58), accent_top=T["primary"])
    add_text(s6, Inches(0.68), Inches(1.52), Inches(3.90), Inches(0.26),
             "训练与推理共用 5 步预处理流水线", size=12.0, color=T["sky"] if T["is_dark"] else T["primary"], bold=True)

    pipe6 = [
        ("01 帧校验取模", "校验 228 字节完整帧，取 114 载波幅度"),
        ("02 选 27 载波", "剔除保护频带，锁定 27 个 STBC 有效载波"),
        ("03 矩阵去噪", "41×27 按列并行中位数/MAD 消脉冲尖峰"),
        ("04 滑窗带通", "150 帧（3s）步长 7 帧，真通带 0.15–10 Hz"),
        ("05 59 维特征", "27 维方差 + 3 维全局 + 29 维相邻相关"),
    ]
    for idx, (st, sd) in enumerate(pipe6):
        sy = Inches(1.90 + idx * 0.58)
        add_rect(s6, Inches(0.66), sy, Inches(3.94), Inches(0.48), fill_rgb=T["card_sub"], border_rgb=T["border"], border_pt=0.6, rounded=True, rad=0.14)
        add_text(s6, Inches(0.78), sy + Inches(0.05), Inches(1.18), Inches(0.38), st, size=9.8, color=T["sky"] if T["is_dark"] else T["primary"], bold=True, valign=MSO_ANCHOR.MIDDLE)
        add_text(s6, Inches(1.98), sy + Inches(0.05), Inches(2.54), Inches(0.38), sd, size=8.9, color=T["mid"], valign=MSO_ANCHOR.MIDDLE)

    add_card(s6, Inches(4.96), Inches(1.36), Inches(4.56), Inches(1.90), accent_top=T["green"])
    add_text(s6, Inches(5.16), Inches(1.50), Inches(4.18), Inches(0.24),
             "同一日志与 SVM 模型下的实测提速效果", size=11.5, color=T["title"], bold=True)
    add_bar(s6, Inches(5.16), Inches(1.83), Inches(4.16), "Hampel 去噪 · 课件原版", "25.3 ms/窗", 1.0, T["muted"])
    add_bar(s6, Inches(5.16), Inches(2.28), Inches(4.16), "Hampel 去噪 · 矩阵化（快 63×）", "0.4 ms/窗", 0.05, T["green"])
    add_bar(s6, Inches(5.16), Inches(2.73), Inches(4.16), "端到端综合吞吐（209 → 1,015 帧/s）", "提速 4.9×", 0.96, T["sky"] if T["is_dark"] else T["primary"])

    add_card(s6, Inches(4.96), Inches(3.38), Inches(4.56), Inches(1.56))
    add_pic_fit(s6, "A02_代码_v1_向量化Hampel加速4.9倍.png", Inches(5.06), Inches(3.46), Inches(2.40), Inches(1.40))
    add_text(s6, Inches(7.58), Inches(3.52), Inches(1.84), Inches(0.24),
             "核心工程收益", size=10.5, color=T["sky"] if T["is_dark"] else T["primary"], bold=True)
    add_text(s6, Inches(7.58), Inches(3.80), Inches(1.84), Inches(1.06),
             "• 消除 4.5 万次标量调用\n• 最大偏差 9.1×10⁻⁷\n• 50 Hz 实时 20 倍余量\n• 同步解决中文路径报错",
             size=8.6, color=T["mid"], line_sp=1.35)
    add_notes(s6, "【P06 预处理与提速 50s】先修正训练 41 维和实时 59 维错位，确认 50 Hz 下真实带通是 0.15–10 Hz；接着将占 73% 耗时的 Hampel 改为二维矩阵运算，单窗从 25.3 ms 降到 0.4 ms，端到端达每秒 1,015 帧。")

    # ==========================================================================
    # P07 初版基线：静态误报率成倍缩减
    # ==========================================================================
    s7 = new_slide()
    setup_slide(
        s7, "02 · 初版基线", "初版基线",
        "大华数据集：静态误报成倍压降，全库达 97.54%",
        "相比 93%→97% 的准确率提升，误报率呈现 2 倍至 83 倍的跨越式压缩，纯静态空房零虚警",
        "对应测试报告 §3.1–3.3（表 5–7）；基于 59 份大华日志（232 万帧，12.82 h）",
        7
    )
    add_card(s7, Inches(0.48), Inches(1.36), Inches(5.38), Inches(3.58), accent_top=T["red"])
    add_text(s7, Inches(0.68), Inches(1.50), Inches(4.98), Inches(0.26),
             "误报率（FPR）成倍缩减对照（基线红条 → 本方案蓝/绿条）", size=11.5, color=T["title"], bold=True)

    fpr_groups = [
        ("小会议室 · 含绿植/金属干扰（单窗）", 10.94, 0.44, "缩小 25 倍", T["green"]),
        ("大华全库随机口径 A（单窗）", 7.07, 1.32, "缩小 5.4 倍", T["sky"] if T["is_dark"] else T["primary"]),
        ("穿墙场景独立评估（单窗）", 3.80, 1.84, "缩小 2.1 倍", T["sky"]),
        ("全库 + 75 窗多数表决（15.8 万无人窗）", 7.07, 0.085, "累计缩 83 倍", T["green"]),
    ]
    max_fpr = 11.2
    for idx, (g_lbl, b_val, o_val, mult, col) in enumerate(fpr_groups):
        gy = Inches(1.88 + idx * 0.74)
        add_text(s7, Inches(0.68), gy, Inches(3.75), Inches(0.22), g_lbl, size=9.6, color=T["text"], bold=True)
        badge = add_rect(s7, Inches(4.56), gy, Inches(1.10), Inches(0.22),
                         fill_rgb=T["green_tint"] if col == T["green"] else T["soft_tint"], rounded=True, rad=0.45)
        btf = badge.text_frame
        btf.vertical_anchor = MSO_ANCHOR.MIDDLE
        btf.margin_left = btf.margin_right = btf.margin_top = btf.margin_bottom = 0
        bp = btf.paragraphs[0]
        bp.alignment = PP_ALIGN.CENTER
        br = bp.add_run()
        br.text = mult
        br.font.name = FONT_CN
        br.font.size = Pt(8.4)
        br.font.bold = True
        br.font.color.rgb = col

        bar_x, bar_max_w = Inches(0.68), Inches(4.05)
        bw1 = max(Inches(0.10), bar_max_w * (b_val / max_fpr))
        add_rect(s7, bar_x, gy + Inches(0.26), bar_max_w, Inches(0.13), fill_rgb=T["track"], rounded=True, rad=0.4)
        add_rect(s7, bar_x, gy + Inches(0.26), bw1, Inches(0.13), fill_rgb=T["red"], rounded=True, rad=0.4)
        add_text(s7, bar_x + bar_max_w + Inches(0.08), gy + Inches(0.22), Inches(0.86), Inches(0.18),
                 f"基线 {b_val:.2f}%", size=8.4, color=T["red"], bold=True)

        bw2 = max(Inches(0.08), bar_max_w * (o_val / max_fpr))
        add_rect(s7, bar_x, gy + Inches(0.44), bar_max_w, Inches(0.13), fill_rgb=T["track"], rounded=True, rad=0.4)
        add_rect(s7, bar_x, gy + Inches(0.44), bw2, Inches(0.13), fill_rgb=col, rounded=True, rad=0.4)
        val_str = f"本案 {o_val:.3f}%" if o_val < 0.2 else f"本案 {o_val:.2f}%"
        add_text(s7, bar_x + bar_max_w + Inches(0.08), gy + Inches(0.40), Inches(0.86), Inches(0.18),
                 val_str, size=8.4, color=col, bold=True)

    add_card(s7, Inches(6.04), Inches(1.36), Inches(3.48), Inches(2.14), accent_top=T["primary"])
    add_text(s7, Inches(6.22), Inches(1.50), Inches(3.14), Inches(0.24),
             "准确率全部超越 95% 验收线", size=11.2, color=T["sky"] if T["is_dark"] else T["primary"], bold=True)
    acc_grid = [
        ("97.54%", "全库随机 8:2（口径 A）"),
        ("99.54%", "小会议室 · 2m 视距"),
        ("98.58%", "公寓场景（口径 B）"),
        ("96.50%", "穿墙场景（口径 B）"),
    ]
    for idx, (av, al) in enumerate(acc_grid):
        r, c = idx // 2, idx % 2
        ax, ay = Inches(6.20 + c * 1.62), Inches(1.86 + r * 0.76)
        add_rect(s7, ax, ay, Inches(1.52), Inches(0.66), fill_rgb=T["soft_tint"], border_rgb=T["border"], border_pt=0.6, rounded=True, rad=0.12)
        add_text(s7, ax + Inches(0.08), ay + Inches(0.06), Inches(1.36), Inches(0.30), av, size=16.5, color=T["sky"] if T["is_dark"] else T["primary"], bold=True, align=PP_ALIGN.CENTER)
        add_text(s7, ax + Inches(0.06), ay + Inches(0.39), Inches(1.40), Inches(0.22), al, size=7.8, color=T["mid"], align=PP_ALIGN.CENTER)

    add_card(s7, Inches(6.04), Inches(3.64), Inches(3.48), Inches(1.30), accent_left=T["green"])
    add_text(s7, Inches(6.24), Inches(3.74), Inches(1.50), Inches(0.38), "7.06 MB", size=20.0, color=T["title"], bold=True)
    add_text(s7, Inches(6.24), Inches(4.14), Inches(1.55), Inches(0.20), "体积较基线缩 62%", size=9.2, color=T["sky"] if T["is_dark"] else T["primary"], bold=True)
    add_text(s7, Inches(6.24), Inches(4.36), Inches(1.55), Inches(0.46), "支持向量 21,705 → 9,447\n另留 5.06 MB 折中档", size=8.0, color=T["muted"])

    add_rect(s7, Inches(7.84), Inches(3.78), Inches(0.012), Inches(1.02), fill_rgb=T["border"])
    add_text(s7, Inches(7.98), Inches(3.74), Inches(1.42), Inches(0.38), "仅 2 次", size=20.0, color=T["green"], bold=True)
    add_text(s7, Inches(7.98), Inches(4.14), Inches(1.45), Inches(0.20), "22 份无人日志事件", size=9.2, color=T["green"], bold=True)
    add_text(s7, Inches(7.98), Inches(4.36), Inches(1.45), Inches(0.46), "仅绿植与墙外行人\n纯静态空房零虚警", size=8.0, color=T["muted"])
    add_notes(s7, "【P07 离线误报压降 1min】误报率成倍缩减最直观：小会议室单窗缩小 25 倍，全库加 75 窗表决累计缩小 83 倍至 0.085%，纯静态空房实现零虚警。")

    # ==========================================================================
    # P08 初版基线：严格按文件隔离——超轻量 MLP
    # ==========================================================================
    s8 = new_slide()
    setup_slide(
        s8, "02 · 初版基线", "初版基线",
        "按文件严格隔离：超轻量 MLP 仅 0.08 MB、快 546 倍",
        "杜绝邻近滑窗重叠泄漏（口径 C，10 份未见文件 27,058 样本），五折实验揭示跨设备瓶颈",
        "对应测试报告 §4.1–4.2（表 9）；MLP 结构 59–64–32–1，仅含 5,953 个浮点权重",
        8
    )
    add_card(s8, Inches(0.48), Inches(1.36), Inches(4.78), Inches(3.58), accent_top=T["primary"])
    add_text(s8, Inches(0.68), Inches(1.50), Inches(4.38), Inches(0.26),
             "口径 C 三模型对比（11 项评测 MLP 夺 9 项第一）", size=11.2, color=T["sky"] if T["is_dark"] else T["primary"], bold=True)
    add_bar(s8, Inches(0.68), Inches(1.88), Inches(4.36), "超轻量 MLP（59-64-32）未见文件准确率", "88.51% · F1 0.920", 0.885, T["sky"] if T["is_dark"] else T["primary"])
    add_bar(s8, Inches(0.68), Inches(2.38), Inches(4.36), "径向基 SVM 未见文件准确率", "87.21% · F1 0.912", 0.872, T["muted"])
    add_bar(s8, Inches(0.68), Inches(2.88), Inches(4.36), "梯度提升树 HGB 未见文件准确率", "84.78% · F1 0.897", 0.848, T["muted"])

    minis8 = [
        ("0.08 MB", "仅为 SVM 的 1/94\n(对比 7.35 MB)", T["green"]),
        ("262 万/s", "推理快 SVM 546 倍\n(对比 4,803 /s)", T["sky"] if T["is_dark"] else T["primary"]),
        ("99.0% / 97.1%", "未见公寓 / 会议室\n独立文件准确率", T["amber"]),
    ]
    for idx, (mv, md, col) in enumerate(minis8):
        mx = Inches(0.68 + idx * 1.48)
        add_rect(s8, mx, Inches(3.52), Inches(1.38), Inches(1.24), fill_rgb=T["card_sub"], border_rgb=T["border"], border_pt=0.7, rounded=True, rad=0.10)
        add_text(s8, mx + Inches(0.05), Inches(3.64), Inches(1.28), Inches(0.36),
                 mv, size=13.5 if idx < 2 else 11.2, color=col, bold=True, align=PP_ALIGN.CENTER)
        add_text(s8, mx + Inches(0.05), Inches(4.06), Inches(1.28), Inches(0.62),
                 md, size=8.3, color=T["mid"], align=PP_ALIGN.CENTER, line_sp=1.24)

    add_card(s8, Inches(5.46), Inches(1.36), Inches(4.06), Inches(3.58), accent_top=T["amber"])
    add_text(s8, Inches(5.66), Inches(1.50), Inches(3.66), Inches(0.26),
             "59 文件 5 折交叉验证的决定性启发", size=11.5, color=T["amber"], bold=True)
    add_bar(s8, Inches(5.66), Inches(1.90), Inches(3.66), "原始 59 维全库 5 折", "80.21%", 0.802, T["muted"])
    add_bar(s8, Inches(5.66), Inches(2.40), Inches(3.66), "扣除文件 10% 分位相对基线", "87.49% (+7.3%)", 0.875, T["sky"] if T["is_dark"] else T["primary"])
    add_bar(s8, Inches(5.66), Inches(2.90), Inches(3.66), "剔除 8 段高噪/干扰特殊文件", "93.32%", 0.933, T["green"])

    add_rect(s8, Inches(5.66), Inches(3.52), Inches(3.66), Inches(1.24),
             fill_rgb=T["amber_tint"], border_rgb=T["amber"], border_pt=0.75, rounded=True, rad=0.08)
    add_text(s8, Inches(5.80), Inches(3.62), Inches(3.38), Inches(1.06),
             "核心发现：\n1# 开发板底噪比 2# 高 15 倍，导致跨设备误报达 37.4%；引入相对基线后误报直接腰斩至 18.6%——这一量化证据直接指明了终版「开机空场自适应」的演进方向。",
             size=9.1, color=T["title"], line_sp=1.28)
    add_notes(s8, "【P08 轻量化与五折启发 1min】严格按录制文件隔离测试中，MLP 仅 80 KB、快 546 倍，11 项拿 9 项第一；而五折交叉验证揭示了跨设备底噪差异，扣除相对基线立刻让误报腰斩。")

    # ==========================================================================
    # P09 终版重构：12 小时静置与三大真机痛点
    # ==========================================================================
    s9 = new_slide()
    setup_slide(
        s9, "03 · 终版重构", "终版重构",
        "12 小时静置达标，但真机部署仍面临三大痛点",
        "本房间模型夜间前 10.35 小时有效空房零持续误报；跨摆位、静坐与遮挡倒逼终版重构",
        "对应测试报告 §5.1（口径 D1，图 10）；72 段断点续采拼接，总计 2.10 GB、末行零截断",
        9
    )
    add_pic_fit(s9, "D06_图表_12小时静置逐分钟审计曲线.png",
                Inches(0.48), Inches(1.36), Inches(5.68), Inches(2.74),
                bg_rgb=T["chart_matte"], border_rgb=T["border_hi"], pad=0.05)

    add_card(s9, Inches(0.48), Inches(4.20), Inches(5.68), Inches(0.76), fill_rgb=T["soft_tint"], border_rgb=T["border_hi"])
    add_text(s9, Inches(0.64), Inches(4.29), Inches(5.38), Inches(0.58),
             "本房间 HGB 留一验证 100%，夜间前 10.35 h（0–621 分钟）有效空房零持续误报；\n后 1.47 h（633–720 分钟）次日重启补采期间有人员在场，已从空房误报统计中剔除。",
             size=9.0, color=T["title"], line_sp=1.28)

    pains9 = [
        ("痛点 01 · 跨房间与换摆位漂移", "固定离线模型边界绑死在特定摆位与接收电平上，换房或挪动支架后空房误报率骤升（68%–80%）。", T["red"]),
        ("痛点 02 · 静坐不动漏检掉线", "人坐定后动态方差归零，纯方差特征或单门限会把静止人体错误判回「无人」。", T["amber"]),
        ("痛点 03 · 开发板被遮蔽跳变", "调试中偶然发现：手捂开发板再松开引发 AGC 剧烈回调，导致输出短暂误切「无人」。", T["sky"] if T["is_dark"] else T["primary"]),
    ]
    for idx, (pt, pb, col) in enumerate(pains9):
        py = Inches(1.36 + idx * 1.24)
        add_card(s9, Inches(6.34), py, Inches(3.18), Inches(1.12), accent_left=col)
        add_text(s9, Inches(6.52), py + Inches(0.10), Inches(2.88), Inches(0.25), pt, size=11.0, color=col, bold=True)
        add_text(s9, Inches(6.52), py + Inches(0.40), Inches(2.88), Inches(0.64), pb, size=9.0, color=T["mid"], line_sp=1.26)
    add_notes(s9, "【P09 12h 静置与真机痛点 1min】本房间模型通宵前 10.35 小时有效空房实现零持续误报；最后 1.47 小时为次日重启补采且有人员在场值守，因此不计入空房误报。但真正制约推广的是现场三大痛点：一换房间或挪摆位固定模型空房误报骤升，加上静坐掉线与手捂跳变，促使团队在终版全面重构。")

    # ==========================================================================
    # P10 终版重构：逐帧 L2 归一化 + 20 秒空场校准
    # ==========================================================================
    s10 = new_slide()
    setup_slide(
        s10, "03 · 终版重构", "终版重构",
        "逐帧 L2 归一化 + 20 秒空场校准，换房间即插即用",
        "从数学上 100% 抵消 AGC 增益跳变，用位置无关三指标替代 59 维静态坐标特征",
        "对应设计文档 §3.3、§4.3（图 5、图 8）；零离线权重，任意房间按快捷键 C 即可重新标定",
        10
    )
    add_card(s10, Inches(0.48), Inches(1.36), Inches(4.80), Inches(1.92), accent_top=T["primary"])
    add_text(s10, Inches(0.68), Inches(1.50), Inches(4.42), Inches(0.26),
             "1. 逐帧 L2 归一化与位置无关三指标", size=11.8, color=T["sky"] if T["is_dark"] else T["primary"], bold=True)
    add_bullets(s10, Inches(0.68), Inches(1.84), Inches(4.42), Inches(1.38), [
        ("逐帧除以 L2 范数", "AGC/功率变化表现为全载波同乘，逐帧归一化 100% 抵消增益跳变"),
        ("动态波动 shape_rms + amp_cv", "5 帧平滑后刻画多径频谱形状起伏与总能量变异"),
        ("静态形状偏移 shape_dist", "当前均值频谱与空场基准的欧氏距离——专治静止人体！"),
    ], size=9.6, space_after=5.5, bullet_col=T["sky"] if T["is_dark"] else T["primary"])

    add_card(s10, Inches(0.48), Inches(3.40), Inches(4.80), Inches(1.54), accent_top=T["green"])
    add_text(s10, Inches(0.68), Inches(3.54), Inches(4.42), Inches(0.26),
             "2. 开机 20 秒稳健自动校准（零离线权重）", size=11.8, color=T["green"], bold=True)
    add_bullets(s10, Inches(0.68), Inches(3.88), Inches(4.42), Inches(1.00), [
        ("10s 清场 + 10s 采样", "预留人员离场倒计时，采样约 71 窗并截掉最抖 20% 尾段"),
        ("中位数 / MAD 稳健标定", "自动标定当前空房分布，换教室或挪动支架无需重新训练"),
    ], size=9.6, space_after=6, bullet_col=T["green"])

    add_pic_fit(s10, "B02_界面_v2_准备校准_10秒清场倒计时.png", Inches(5.50), Inches(1.36), Inches(4.02), Inches(1.72), border_rgb=T["border_hi"])
    add_pic_fit(s10, "B03_界面_v2_空场校准中_进度条界面.png", Inches(5.50), Inches(3.22), Inches(4.02), Inches(1.72), border_rgb=T["border_hi"])
    add_notes(s10, "【P10 逐帧归一化与空场校准 1min】逐帧 L2 归一化彻底消掉增益跳变，静态形状偏移 shape_dist 解决静止人体，开机 20 秒稳健标定实现跨房间即插即用。")

    # ==========================================================================
    # P11 终版重构：课本施密特触发器落地无线感知
    # ==========================================================================
    s11 = new_slide()
    setup_slide(
        s11, "03 · 终版重构", "终版重构",
        "学以致用：把课本施密特触发器搬进无线感知判决",
        "将模电 / 数电经典滞回比较器思想落地到存在检测状态机，一举破解「进门易触发、静坐易掉线」",
        "对应设计文档 §4.3、测试报告 §5.3.2（图 15）；真机 1,918 窗与 1,644 窗日志验证",
        11
    )
    add_card(s11, Inches(0.48), Inches(1.36), Inches(4.78), Inches(2.86), fill_rgb=T["card"], border_rgb=T["border_hi"])
    add_pic_fit(s11, T["schmitt"], Inches(0.54), Inches(1.42), Inches(4.66), Inches(2.74), border_rgb=None)

    add_card(s11, Inches(0.48), Inches(4.30), Inches(4.78), Inches(0.68), fill_rgb=T["soft_tint"], border_rgb=T["border_hi"])
    add_text(s11, Inches(0.64), Inches(4.39), Inches(4.48), Inches(0.50),
             "课本原理 → 工程落地：施密特触发器用双门限消除输入抖动；\n设触发 3.50 防误报、保持 1.575 兜住静坐，有人期冻结基线防吸收！",
             size=8.7, color=T["title"], bold=True, line_sp=1.30)

    add_card(s11, Inches(5.44), Inches(1.36), Inches(4.08), Inches(2.58), fill_rgb=T["chart_matte"], border_rgb=T["border_hi"])
    add_pic_fit(s11, "D07_图表_终版现场实测_迟滞双门限静坐保活与四态切换.png",
                Inches(5.50), Inches(1.42), Inches(3.96), Inches(2.46), border_rgb=None)

    s11_kpis = [
        ("775/775", "进入全程 100%", T["sky"] if T["is_dark"] else T["primary"]),
        ("194/194", "静坐 100% 保活", T["amber"]),
        ("α=0.002", "有人期基线冻结", T["green"]),
    ]
    for idx, (kv, kl, col) in enumerate(s11_kpis):
        kx = Inches(5.44 + idx * 1.40)
        add_card(s11, kx, Inches(4.06), Inches(1.28), Inches(0.92), accent_top=col)
        add_text(s11, kx + Inches(0.04), Inches(4.18), Inches(1.20), Inches(0.34), kv, size=14.5, color=col, bold=True, align=PP_ALIGN.CENTER)
        add_text(s11, kx + Inches(0.04), Inches(4.56), Inches(1.20), Inches(0.32), kl, size=8.2, color=T["mid"], align=PP_ALIGN.CENTER)
    add_notes(s11, "【P11 课本施密特触发器落地 1.2min】把模电/数电课本里的施密特触发器搬进软件状态机：高触发 3.50 防空房虚警，低保持 1.575 刚好兜住 +1.66～+3.27 的静坐区间，实测 194/194 窗静坐 100% 保活。")

    # ==========================================================================
    # P12 终版重构：单独成页讲调试发现开发板被遮蔽引发跳变与解决
    # ==========================================================================
    s12 = new_slide()
    setup_slide(
        s12, "03 · 终版重构", "终版重构",
        "调试意外发现：开发板被遮蔽引发跳变与冻结修复",
        "实机联调中主动捕捉的典型工程异常——从发现现象、定位硬件 AGC 根因到物理层彻底拦截",
        "对应设计文档 §5.3、测试报告 §5.2；右图截自现场演示视频 t=01:47 与 t=01:51",
        12
    )
    bug_steps = [
        ("01 调试发现异常", "实机联调时偶然用手捂住开发板天线再松开：人明明紧挨着设备，系统却在松手瞬间掉回「无人」1–2 秒！", T["red"]),
        ("02 定位硬件根因", "排查原始日志发现：近场强遮挡与松手瞬间触发接收端自动增益控制（AGC）剧烈回调，引起 CSI 幅度瞬态畸变并污染表决队列。", T["amber"]),
        ("03 物理层解法", "在特征提取前加独立监控：实时跟踪最近 25 帧（0.5s）RSSI 中位数；单帧偏离 > 8 dB 立即冻结状态 3.5 秒，隔离表决池与校准缓冲。", T["sky"] if T["is_dark"] else T["primary"]),
        ("04 回归验证成效", "3 段手捂实测误判从 35 窗骤降至 1 窗；回归样本精准拦截 8 次射频突变（隔离 197 个畸变窗），松手后稳保「有人」不掉线！", T["green"]),
    ]
    for idx, (bt, bd, col) in enumerate(bug_steps):
        by = Inches(1.36 + idx * 0.91)
        add_card(s12, Inches(0.48), by, Inches(5.05), Inches(0.81), accent_left=col)
        add_text(s12, Inches(0.66), by + Inches(0.06), Inches(1.55), Inches(0.22), bt, size=10.2, color=col, bold=True)
        add_text(s12, Inches(0.66), by + Inches(0.30), Inches(4.76), Inches(0.46), bd, size=8.8, color=T["mid"], line_sp=1.22)

    add_card(s12, Inches(5.74), Inches(1.36), Inches(3.78), Inches(1.74), border_rgb=T["amber"])
    add_pic_fit(s12, "t_107s.jpg", Inches(5.80), Inches(1.42), Inches(3.66), Inches(1.32), bg_rgb=RGBColor(0x0A, 0x10, 0x1C), border_rgb=None)
    add_rect(s12, Inches(5.80), Inches(2.76), Inches(3.66), Inches(0.28), fill_rgb=T["amber_tint"])
    add_text(s12, Inches(5.90), Inches(2.80), Inches(3.48), Inches(0.20),
             "手捂遮蔽瞬间：RSSI 突变 → 黄牌「信号受扰」冻结", size=8.6, color=T["amber"], bold=True)

    add_card(s12, Inches(5.74), Inches(3.22), Inches(3.78), Inches(1.74), border_rgb=T["green"])
    add_pic_fit(s12, "t_111s.jpg", Inches(5.80), Inches(3.28), Inches(3.66), Inches(1.32), bg_rgb=RGBColor(0x0A, 0x10, 0x1C), border_rgb=None)
    add_rect(s12, Inches(5.80), Inches(4.62), Inches(3.66), Inches(0.28), fill_rgb=T["green_tint"])
    add_text(s12, Inches(5.90), Inches(4.66), Inches(3.48), Inches(0.20),
             "松手恢复后：表决池零污染 → 稳稳保持「有人」不掉线", size=8.6, color=T["green"], bold=True)
    add_notes(s12, "【P12 遮蔽跳变破案 1.2min】调试过程中偶然手捂开发板发现了这个隐蔽问题，顺藤摸瓜定位到 AGC 剧烈回调，加了 25 帧 RSSI 突变冻结机制后把误判从 35 窗压到 1 窗。")

    # ==========================================================================
    # P13 终版重构：3 档运动强度与零依赖上位机
    # ==========================================================================
    s13 = new_slide()
    setup_slide(
        s13, "03 · 终版重构", "终版重构",
        "并行识别 3 档运动强度，零依赖重写交互上位机",
        "31 维全局特征实现 91.7% 活动强度分级；Python 内置 tkinter 替代 690 行强耦合原脚本",
        "对应设计文档 §3.4、§4.4、§5.4 及测试报告 §5.4；零额外 GUI 依赖，自动落盘 CSV",
        13
    )
    add_card(s13, Inches(0.48), Inches(1.36), Inches(4.45), Inches(1.80), accent_top=T["primary"])
    add_text(s13, Inches(0.68), Inches(1.50), Inches(4.08), Inches(0.26),
             "为什么做运动强度（而非人数/姿态）？", size=11.5, color=T["sky"] if T["is_dark"] else T["primary"], bold=True)
    add_bullets(s13, Inches(0.68), Inches(1.82), Inches(4.08), Inches(1.26), [
        ("实测取舍", "单天线 SISO 下人数 3 分类仅 66.9%、动作 7 分类仅 38.4%；聚焦三档强度可靠性大幅跃升"),
        ("31 维特征", "时域包络 11 + 频域自相关 11 + 载波协同 9，不绑子载波"),
        ("留一成绩", "400 棵梯度提升树 + 21 窗平滑，文件级 91.7%（11/12）"),
    ], size=8.9, space_after=5.0, bullet_col=T["sky"] if T["is_dark"] else T["primary"])

    add_card(s13, Inches(0.48), Inches(3.28), Inches(4.45), Inches(1.66), accent_top=T["green"])
    add_text(s13, Inches(0.68), Inches(3.42), Inches(4.08), Inches(0.26),
             "零依赖重写 demo_live.py 交互看板", size=11.5, color=T["green"], bold=True)
    add_bullets(s13, Inches(0.68), Inches(3.74), Inches(4.08), Inches(1.12), [
        ("全屏远视", "F11 全屏显示有人/无人、有人票曲线、分项异常分与 RSSI"),
        ("交互便捷", "快捷键 C 一键重校，兼容串口 / 倍速回放 / 后台长测"),
        ("自动审计", "每窗写标准 CSV，配合 idle_report.py 一键统计误报"),
    ], size=8.9, space_after=6.5, bullet_col=T["green"])

    ui13 = [
        ("B04_界面_v2_无人空场_零误报稳定状态.png", "无人空场 · 0% 有人票 / 异常分 +0.24"),
        ("B05_界面_v2_有人走动_高异常分与运动强度.png", "有人走动 · 异常分 +27.84 / 强度：走动"),
        ("B06_界面_v2_有人静坐_迟滞双门限保活状态.png", "有人静坐 · 空间偏移 12.5 双门限保活"),
    ]
    for idx, (un, ucap) in enumerate(ui13):
        uy = Inches(1.36 + idx * 1.22)
        add_card(s13, Inches(5.14), uy, Inches(4.38), Inches(1.12))
        add_pic_fit(s13, un, Inches(5.22), uy + Inches(0.06), Inches(1.75), Inches(1.00), border_rgb=T["border_hi"])
        add_text(s13, Inches(7.10), uy + Inches(0.22), Inches(2.32), Inches(0.68),
                 ucap, size=9.6, color=T["title"], bold=True, valign=MSO_ANCHOR.MIDDLE, line_sp=1.32)
    add_notes(s13, "【P13 运动强度与上位机 50s】聚焦物理可分性最强的三档运动强度，留一文件级 91.7%；并用 tkinter 零依赖重写大字交互上位机。")

    # ==========================================================================
    # P14 实机验证：现场演示视频四态实拍（无人 / 走动 / 剧烈 / 遮蔽）
    # ==========================================================================
    s14 = new_slide()
    setup_slide(
        s14, "04 · 实机验证", "实机验证",
        "现场演示视频实录：无人、走动、剧烈与遮蔽四态",
        "真实教室实景与上位机同步录屏对照，完整覆盖空房零误报、分级活动响应与近场遮蔽保护",
        "四图截自现场演示视频（02:36）：00:51 无人 / 01:02 走动 / 01:23 剧烈 / 01:47 遮蔽",
        14
    )
    vid_grid = [
        ("t_051s.jpg", "① 无人空场（00:51）", "校准完成，教室无人，稳显绿字「无人」", T["green"]),
        ("t_062s.jpg", "② 人员走动（01:02）", "人员步入走动，切换红字「有人 · 走动」", T["sky"] if T["is_dark"] else T["primary"]),
        ("t_083s.jpg", "③ 剧烈活动（01:23）", "大幅肢体动作，实时刷新「有人 · 剧烈」", T["red"]),
        ("t_107s.jpg", "④ 开发板遮蔽（01:47）", "手捂开发板触发保护，黄牌「信号受扰」", T["amber"]),
    ]
    for idx, (vf, vt, vd, col) in enumerate(vid_grid):
        r, c = idx // 2, idx % 2
        gx, gy = Inches(0.48 + c * 4.62), Inches(1.34 + r * 1.86)
        add_card(s14, gx, gy, Inches(4.42), Inches(1.76), border_rgb=T["border_hi"])
        add_pic_fit(s14, vf, gx + Inches(0.06), gy + Inches(0.06), Inches(4.30), Inches(1.30),
                    bg_rgb=RGBColor(0x0A, 0x10, 0x1C), border_rgb=None)
        add_rect(s14, gx + Inches(0.06), gy + Inches(1.38), Inches(4.30), Inches(0.32), fill_rgb=T["card_sub"])
        add_text(s14, gx + Inches(0.14), gy + Inches(1.42), Inches(1.48), Inches(0.24), vt, size=9.2, color=col, bold=True)
        add_text(s14, gx + Inches(1.62), gy + Inches(1.42), Inches(2.68), Inches(0.24), vd, size=8.5, color=T["mid"])
    add_notes(s14, "【P14 现场视频四态实拍 1min】汇总现场演示视频的四个核心片段：无人空场、人员走动、剧烈活动与开发板遮蔽保护。")

    # ==========================================================================
    # P15 实机验证：跨场景样本回放与实机终端审计
    # ==========================================================================
    s15 = new_slide()
    setup_slide(
        s15, "04 · 实机验证", "实机验证",
        "跨场景回放零误报全检出，端到端 8–11 倍余量",
        "终版默认自适应双门限（口径 D2）：静置、隔墙非视距、静坐与四类日常活动全部达标",
        "对应测试报告 §5.3.1（表 10）与图 11、图 13；无界面回放吞吐实测 415–567 帧/s",
        15
    )
    txs, tws = [0.48, 3.03, 4.10], [2.55, 1.07, 1.78]
    add_rect(s15, Inches(0.48), Inches(1.38), Inches(5.40), Inches(0.36), fill_rgb=T["tbl_hdr"])
    for cx, cw, ch in zip(txs, tws, ["测试场景样本", "窗口数", "判「有人」占比"]):
        add_text(s15, Inches(cx + 0.10), Inches(1.44), Inches(cw - 0.14), Inches(0.24), ch, size=9.8, color=T["tbl_hdr_txt"], bold=True)

    d2_rows = [
        ("12h 静置空房段（12–40 s）", "179 窗", "0.0%（0 误触）", T["green"]),
        ("12h 静置人离段（0–8 s）", "36 窗", "100.0%", T["sky"] if T["is_dark"] else T["primary"]),
        ("隔墙非视距 · 无人（后 45 s）", "321 窗", "0.0%（零漂移）", T["green"]),
        ("隔墙非视距 · 有人（全段）", "408 窗", "100.0%", T["sky"] if T["is_dark"] else T["primary"]),
        ("静止坐 / 静止站样本", "408 / 407", "100% / 100%", T["sky"] if T["is_dark"] else T["primary"]),
        ("挥手 / 走动 / 蹲下 / 坐下", "407–408", "全部 100.0%", T["sky"] if T["is_dark"] else T["primary"]),
    ]
    for idx, (sc, wn, pct, col) in enumerate(d2_rows):
        ry = Inches(1.75 + idx * 0.43)
        bg = T["card"] if idx % 2 == 0 else T["row_alt"]
        add_rect(s15, Inches(0.48), ry, Inches(5.40), Inches(0.42), fill_rgb=bg, border_rgb=T["border"], border_pt=0.5)
        add_text(s15, Inches(0.58), ry + Inches(0.09), Inches(2.42), Inches(0.24), sc, size=9.6, color=T["title"], bold=True)
        add_text(s15, Inches(3.13), ry + Inches(0.09), Inches(0.95), Inches(0.24), wn, size=9.4, color=T["mid"])
        add_text(s15, Inches(4.20), ry + Inches(0.09), Inches(1.60), Inches(0.24), pct, size=9.6, color=col, bold=True)

    add_card(s15, Inches(0.48), Inches(4.42), Inches(5.40), Inches(0.54), fill_rgb=T["soft_tint"], border_rgb=T["border_hi"])
    add_text(s15, Inches(0.62), Inches(4.49), Inches(5.14), Inches(0.40),
             "端到端吞吐 415–567 帧/s（50 Hz 实时需求的 8–11 倍）；\n真机四态连续实测 1,644 窗：无人 398 / 静止 344 / 走动 384 / 剧烈 518。",
             size=8.7, color=T["title"], line_sp=1.24)

    add_pic_fit(s15, "C04_终端_v2_实机COM16自适应校准与实时推理输出.png", Inches(6.08), Inches(1.38), Inches(3.44), Inches(1.72), border_rgb=T["border_hi"])
    add_pic_fit(s15, "C05_终端_v2_静置回放与idle_report零误触发审计.png", Inches(6.08), Inches(3.24), Inches(3.44), Inches(1.72), border_rgb=T["border_hi"])
    add_notes(s15, "【P15 跨场景定量验证 50s】全场景样本回放：空房与隔墙无人 0% 误报，隔墙有人、静坐静站和四类动作全部 100% 检出。")

    # ==========================================================================
    # P16 实机验证：五代方案全景对比
    # ==========================================================================
    s16 = new_slide()
    setup_slide(
        s16, "04 · 实机验证", "实机验证",
        "五代方案全景：离线看 MLP，现场看零权重自适应",
        "从 18.65 MB 课件基线到 0.08 MB 轻量网络，再到现场即插即用的完整技术选型脉络",
        "对应测试报告 §6.1 表 11；各方案均按实际评估口径清晰标明，避免跨口径混比",
        16
    )
    p16_x, p16_w = [0.48, 2.33, 3.83, 4.93, 6.43], [1.85, 1.50, 1.10, 1.50, 3.09]
    add_rect(s16, Inches(0.48), Inches(1.38), Inches(9.04), Inches(0.38), fill_rgb=T["tbl_hdr"])
    for cx, cw, ch in zip(p16_x, p16_w, ["演进阶段与方案", "算法与特征", "模型体积", "吞吐速度", "核心实测表现（注明口径）"]):
        add_text(s16, Inches(cx + 0.10), Inches(1.45), Inches(cw - 0.14), Inches(0.24), ch, size=10.0, color=T["tbl_hdr_txt"], bold=True)

    five16 = [
        ("课件基线模型", "径向基 SVM · 59 维", "18.65 MB", "209 帧/s", "口径 A：93.75%，单窗误报 7.07%", False),
        ("初版主力模型", "径向基 SVM · 59 维", "7.06 MB", "1,015 帧/s", "口径 A：97.54%，表决误报 0.085%", False),
        ("超轻量神经网络", "MLP 59-64-32", "0.08 MB", "262 万样本/s", "口径 C：88.51%，F1 达 0.9200", False),
        ("本房间专用模型", "梯度提升树 · 59 维", "0.55 MB", "14,656 样本/s", "口径 D1：留一 100%，前 10.35h 零误报", False),
        ("终版自适应（默认）", "逐帧 L2 + 双门限", "0 MB", "415–567 帧/s", "口径 D2：全场景达标，静坐 100% 保活", True),
    ]
    for idx, (c1, c2, c3, c4, c5, hi) in enumerate(five16):
        ry = Inches(1.78 + idx * 0.46)
        bg = T["amber_tint"] if hi else (T["card"] if idx % 2 == 0 else T["row_alt"])
        bd = T["amber"] if hi else T["border"]
        add_rect(s16, Inches(0.48), ry, Inches(9.04), Inches(0.44), fill_rgb=bg, border_rgb=bd, border_pt=1.0 if hi else 0.5)
        for j, (cx, cw, v) in enumerate(zip(p16_x, p16_w, [c1, c2, c3, c4, c5])):
            col = T["amber"] if (hi and j in (0, 2, 4)) else (T["green"] if (idx == 2 and j in (2, 3)) else (T["title"] if j == 0 or hi else T["mid"]))
            add_text(s16, Inches(cx + 0.10), ry + Inches(0.10), Inches(cw - 0.14), Inches(0.24),
                     v, size=9.6, color=col, bold=(j == 0 or hi or (idx == 2 and j in (2, 3))))

    picks16 = [
        ("离线基准最强 · v1 SVM", "标准口径 97.54%，体积缩 62%，误报累计压降 83 倍", T["sky"] if T["is_dark"] else T["primary"]),
        ("边缘算力最轻 · MLP", "仅 80 KB 权重、每秒 262 万样本，跨文件 11 项拿 9 项第一", T["green"]),
        ("现场落地最稳 · v2 自适应", "零离线权重，20s 开机标定，扛住换位、静坐与遮蔽", T["amber"]),
    ]
    for idx, (pt, pd, col) in enumerate(picks16):
        px = Inches(0.48 + idx * 3.06)
        add_card(s16, px, Inches(4.24), Inches(2.90), Inches(0.74), accent_left=col)
        add_text(s16, px + Inches(0.16), Inches(4.30), Inches(2.64), Inches(0.22), pt, size=10.0, color=col, bold=True)
        add_text(s16, px + Inches(0.16), Inches(4.54), Inches(2.64), Inches(0.38), pd, size=8.4, color=T["mid"], line_sp=1.20)
    add_notes(s16, "【P16 五代方案全景 50s】从 18.65 MB 课件基线到 0.08 MB 轻量网络，再到 0 MB 现场自适应，每一代都有清晰定位。")

    # ==========================================================================
    # P17 实机验证：GitHub 工程管理与 1:1:1 团队分工
    # ==========================================================================
    s17 = new_slide()
    setup_slide(
        s17, "04 · 实机验证", "实机验证",
        "双版本规范开源托管，三人 1:1:1 接力协同交付",
        "仓库托管于 GitHub（qingchen102/Wifi-CSI-team6），内置依赖克隆即跑，各阶段分工清晰",
        "对应设计文档 §2.2（图 2）与 §5.4；两份 LaTeX 报告、演示视频与全部源码同步归档",
        17
    )
    add_pic_fit(s17, "C06_终端_v1与v2源码目录结构一览.png", Inches(0.48), Inches(1.36), Inches(4.85), Inches(3.58), border_rgb=T["border_hi"])

    add_card(s17, Inches(5.52), Inches(1.36), Inches(4.00), Inches(1.32), accent_top=T["primary"])
    add_text(s17, Inches(5.70), Inches(1.48), Inches(3.66), Inches(0.24),
             "工程管理与开箱即用封装", size=11.0, color=T["sky"] if T["is_dark"] else T["primary"], bold=True)
    add_bullets(s17, Inches(5.70), Inches(1.76), Inches(3.68), Inches(0.88), [
        ("GitHub 规范托管", "v1 / v2 独立目录归档，附完整 README 与评估日志"),
        ("零硬编码克隆即跑", "内置精简 course/ 依赖 + preflight / idle_report 工具"),
    ], size=8.9, space_after=4.5, bullet_col=T["sky"] if T["is_dark"] else T["primary"])

    add_card(s17, Inches(5.52), Inches(2.80), Inches(4.00), Inches(2.14), accent_top=T["green"])
    add_text(s17, Inches(5.70), Inches(2.92), Inches(3.66), Inches(0.24),
             "团队分工与贡献比例（1 : 1 : 1 · 各占 1/3）", size=11.0, color=T["green"], bold=True)

    team17 = [
        ("麻轩诚", "前期基线 & 汇报主讲", "前期主导源码初步改善、早期数据采集及最终答辩主讲", T["sky"] if T["is_dark"] else T["primary"]),
        ("武旻阳", "核心突破 & 文档视频", "视频拍摄、空场校准与施密特双门限突破、文档源码整理", T["amber"]),
        ("黄  晨", "采数模型 & 展示 PPT", "全程数据采集与视频拍摄、模型改进优化及汇报 PPT 制作", T["green"]),
    ]
    for idx, (nm, tag, desc, col) in enumerate(team17):
        ry = Inches(3.24 + idx * 0.54)
        add_rect(s17, Inches(5.68), ry, Inches(3.68), Inches(0.48), fill_rgb=T["card_sub"], border_rgb=T["border"], border_pt=0.6, rounded=True, rad=0.10)
        add_rect(s17, Inches(5.68), ry, Inches(0.05), Inches(0.48), fill_rgb=col)
        add_text(s17, Inches(5.80), ry + Inches(0.04), Inches(0.60), Inches(0.20), nm, size=9.4, color=T["title"], bold=True)
        add_text(s17, Inches(6.42), ry + Inches(0.05), Inches(2.25), Inches(0.18), tag, size=8.0, color=col, bold=True)
        add_text(s17, Inches(8.92), ry + Inches(0.04), Inches(0.38), Inches(0.20), "1/3", size=9.2, color=col, bold=True, align=PP_ALIGN.RIGHT)
        add_text(s17, Inches(5.80), ry + Inches(0.25), Inches(3.50), Inches(0.20), desc, size=7.8, color=T["mid"])
    add_notes(s17, "【P17 工程管理与分工 40s】代码规范托管于 GitHub，克隆即跑；三人按 1:1:1 接力推进，各有明确侧重。")

    # ==========================================================================
    # P18 结论致谢：四大验收指标全达标与局限展望
    # ==========================================================================
    s18 = new_slide()
    setup_slide(
        s18, "05 · 结论致谢", "结论致谢",
        "四大课程验收指标全面达标，明确后续演进路径",
        "离线精度与效率大幅领先课件原版，真机现场依托自适应双门限与遮蔽冻结实现高鲁棒闭环",
        "对应测试报告 §6.2 表 12 与设计文档 §6",
        18
    )
    add_rect(s18, Inches(0.48), Inches(1.38), Inches(5.86), Inches(0.36), fill_rgb=T["tbl_hdr"])
    add_text(s18, Inches(0.60), Inches(1.44), Inches(1.45), Inches(0.24), "验收指标", size=9.8, color=T["tbl_hdr_txt"], bold=True)
    add_text(s18, Inches(2.04), Inches(1.44), Inches(1.05), Inches(0.24), "标准要求", size=9.8, color=T["tbl_hdr_txt"], bold=True)
    add_text(s18, Inches(3.12), Inches(1.44), Inches(3.12), Inches(0.24), "本系统实测达成情况与依据", size=9.8, color=T["tbl_hdr_txt"], bold=True)

    acc18 = [
        ("存在检测准确率", "≥ 95%", "大华口径 A 97.54%（三场景 96.5%–99.5%）；\n本房间留一 100%；终版回放/静坐 100%"),
        ("视距有效距离", "≥ 2 m", "小会议室 2 m 达 99.54%；\n自采 1–3 m 与现场 2–5 m 均稳定触发"),
        ("静态误报控制", "12 h 静置", "大华表决误报 0.085%（缩 83 倍）；12h 前\n10.35h 零持续误报；终版回放 0% 误报"),
        ("体积与计算量", "综合优异", "SVM 缩 62%，Hampel 快 4.9×；\nMLP 仅 0.08 MB；终版零离线权重"),
    ]
    for idx, (k, req, ev) in enumerate(acc18):
        ry = Inches(1.76 + idx * 0.80)
        bg = T["card"] if idx % 2 == 0 else T["row_alt"]
        add_rect(s18, Inches(0.48), ry, Inches(5.86), Inches(0.76), fill_rgb=bg, border_rgb=T["border"], border_pt=0.6)
        add_text(s18, Inches(0.60), ry + Inches(0.24), Inches(1.42), Inches(0.28), "✓ " + k, size=9.6, color=T["green"], bold=True)
        add_text(s18, Inches(2.04), ry + Inches(0.24), Inches(1.05), Inches(0.28), req, size=9.6, color=T["title"], bold=True)
        add_text(s18, Inches(3.12), ry + Inches(0.12), Inches(3.12), Inches(0.54), ev, size=8.8, color=T["mid"], line_sp=1.24)

    add_card(s18, Inches(6.54), Inches(1.38), Inches(2.98), Inches(1.70), accent_top=T["amber"])
    add_text(s18, Inches(6.72), Inches(1.52), Inches(2.64), Inches(0.24), "坦诚说明：单链路物理边界", size=11.0, color=T["amber"], bold=True)
    add_bullets(s18, Inches(6.72), Inches(1.84), Inches(2.64), Inches(1.16), [
        ("持续周期干扰", "视距内风扇/绿植剧烈摆动仍会引起真实多径扰动"),
        ("空间分辨受限", "1×1 单天线难以精确区分具体人数与室内坐标"),
    ], size=9.0, space_after=6, bullet_col=T["amber"])

    add_card(s18, Inches(6.54), Inches(3.22), Inches(2.98), Inches(1.72), accent_top=T["primary"])
    add_text(s18, Inches(6.72), Inches(3.36), Inches(2.64), Inches(0.24), "后续演进方向", size=11.0, color=T["sky"] if T["is_dark"] else T["primary"], bold=True)
    add_bullets(s18, Inches(6.72), Inches(3.68), Inches(2.64), Inches(1.16), [
        ("多天线 / 多节点", "提取载波相位差与到达角（AoA），拓展多人定位"),
        ("多普勒时频谱", "区分固定频率机械振动与非周期人体动作"),
    ], size=9.0, space_after=6, bullet_col=T["sky"] if T["is_dark"] else T["primary"])
    add_notes(s18, "【P18 验收总结 45s】四大硬指标全部达标，同时也坦诚说明单天线 SISO 物理边界与下一步演进方向。")

    # ==========================================================================
    # P19 致谢封底
    # ==========================================================================
    s19 = new_slide()
    s19.shapes.add_picture(T["closing"], 0, 0, width=prs.slide_width, height=prs.slide_height)
    add_rect(s19, 0, Inches(5.555), Inches(8.6), Inches(0.07), fill_rgb=T["primary"])
    add_rect(s19, Inches(8.6), Inches(5.555), Inches(1.4), Inches(0.07), fill_rgb=T["amber"])

    add_text(s19, Inches(5.12), Inches(1.42), Inches(4.55), Inches(1.30),
             "感谢各位老师聆听\n敬请批评指正", size=38.0, color=T["title"], bold=True, line_sp=1.22)
    add_rect(s19, Inches(5.15), Inches(3.02), Inches(0.68), Inches(0.035), fill_rgb=T["amber"])
    add_text(s19, Inches(5.15), Inches(3.22), Inches(4.45), Inches(0.32),
             "基于 WiFi CSI 的人员存在感知系统", size=14.0, color=T["sky"] if T["is_dark"] else T["primary"], bold=True)
    add_text(s19, Inches(5.15), Inches(3.62), Inches(4.45), Inches(0.75),
             "第 6 组：麻轩诚  ·  武旻阳  ·  黄晨\nGitHub：github.com/qingchen102/Wifi-CSI-team6",
             size=10.5, color=T["mid"], line_sp=1.40)

    back_btn = add_rect(s19, Inches(7.50), Inches(5.02), Inches(1.12), Inches(0.28),
                        fill_rgb=T["soft_tint"], border_rgb=T["border_hi"], border_pt=0.7, rounded=True, rad=0.45)
    btf = back_btn.text_frame
    btf.vertical_anchor = MSO_ANCHOR.MIDDLE
    bp = btf.paragraphs[0]
    bp.alignment = PP_ALIGN.CENTER
    br = bp.add_run()
    br.text = "返回目录"
    br.font.name = FONT_CN
    br.font.size = Pt(9.0)
    br.font.bold = True
    br.font.color.rgb = T["sky"] if T["is_dark"] else T["primary"]
    PENDING_LINKS.append((back_btn, 2))

    add_text(s19, Inches(8.80), Inches(5.04), Inches(0.72), Inches(0.26),
             f"{TOTAL_PAGES:02d} / {TOTAL_PAGES:02d}", size=9.8, color=T["sky"] if T["is_dark"] else T["primary"],
             bold=True, align=PP_ALIGN.RIGHT)
    add_notes(s19, """【5 分钟 Q&A 高频防坑备忘】
1. 问：97.54% 和 80.21% / 88.51% 为什么差这么多？
   答：150 帧滑窗每 7 帧出一次，相邻窗口重叠 95%。随机 8:2（口径 A）与课件对齐；严格按文件隔离（口径 C）才是跨录制真实泛化，也直接启发了终版空场自适应。
2. 问：为什么最后现场不用 0.08 MB 的 MLP，而用自适应双门限？
   答：MLP 虽轻快但仍绑定训练时的固定摆位与绝对电平；实测换房间或挪动支架后固定模型空房误报率高达 68%–80%。自适应逐帧 L2 + 开机 20s 标定，零权重且跨房间即插即用。
3. 问：施密特双门限 3.50 和 1.575（0.45 倍）怎么定的？
   答：空房异常分 95% 分位是 +1.23，所以触发门限留足余量定 3.50；彻底静坐时静态偏移在 +1.66～+3.27，保持门限定 1.575 刚好卡在空房上界和静坐下界之间，与模电/数电课本滞回比较器原理完全一致。
4. 问：有人静坐时 EMA 会不会把人吸收成空房背景？
   答：不会，仅在确认无人（state==-1）、未受扰且异常分 < 0.30×3.50 时以 α=0.002 跟踪温漂，有人期间基线彻底冻结。
5. 问：手捂开发板为什么会跳变？
   答：近场遮挡再松手引发硬件 AGC 剧烈回调，造成 CSI 瞬态畸变。我们用 25 帧 RSSI 中位数监控（>8 dB 冻结 3.5s）并隔离表决池，把误判从 35 窗压到 1 窗。""")

    for shape, target_pg in PENDING_LINKS:
        shape.click_action.target_slide = ALL_SLIDES[target_pg - 1]

    prs.save(T["out"])
    print(f"[{mode.upper()}] Generated {len(prs.slides)} slides ({len(PENDING_LINKS)} links) -> {T['out']}")


if __name__ == "__main__":
    build_deck("light")
    build_deck("dark")
