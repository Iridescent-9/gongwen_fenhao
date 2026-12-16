# -*- coding: utf-8 -*-
"""PDF 密级检测与批量生成服务"""

import pymupdf
from config import DENSE_KEYWORDS


def detect_dense_level(page):
    """按优先级检测密级关键词，返回 (关键词, 矩形) 或 (None, None)"""
    for kw in DENSE_KEYWORDS:
        rects = page.search_for(kw)
        if rects:
            rects = sorted(rects, key=lambda r: (r.y0, r.x0))
            return kw, rects[0]
    return None, None


def check_existing_fenhao(page):
    """检查页面顶部 25% 区域是否已有 6 位纯数字份号"""
    page_rect = page.rect
    top_area = pymupdf.Rect(0, 0, page_rect.width, page_rect.height * 0.25)
    words = page.get_text("words", clip=top_area)
    for w in words:
        text = w[4]
        if text.isdigit() and len(text) == 6:
            return text
    return None


def generate_pdf(args, progress_cb=None, log_cb=None):
    """
    批量生成份号 PDF。
    args: dict(src, out, font, n, m, size, gap)
    返回: (msg, out)
    """
    def log(msg):
        if log_cb:
            log_cb(msg)

    def progress(p):
        if progress_cb:
            progress_cb(p)

    log(f"打开源文件：{args['src']}")
    doc = pymupdf.open(args["src"])
    try:
        copy_pages = min(2, doc.page_count)
        log(f"源文件共 {doc.page_count} 页，每份复制前 {copy_pages} 页")

        page1 = doc[0]

        existing = check_existing_fenhao(page1)
        if existing:
            raise ValueError(
                f"检测到页面左上角已有疑似份号 '{existing}'，"
                f"该文件可能已经添加过份号，请勿重复操作。"
            )

        kw, r0 = detect_dense_level(page1)
        if kw is None:
            log("未检测到任何密级关键词，第 1 页文本预览：")
            log(page1.get_text("text"))
            raise ValueError(
                "未检测到密级（已尝试：" + "、".join(DENSE_KEYWORDS) + "）"
            )

        log(f"检测到密级：{kw}，矩形框 {r0}")
        fx, fy = r0.x0, r0.y0 - args["gap"]
        log(f"份号插入位置：x={fx:.2f}, y={fy:.2f}")

        total = args["m"] - args["n"] + 1
        new = pymupdf.open()
        try:
            for i, num in enumerate(range(args["n"], args["m"] + 1), start=1):
                new.insert_pdf(doc, from_page=0, to_page=0)
                pg = new[new.page_count - 1]
                pg.insert_font(fontname="HeiTi", fontfile=args["font"])
                text = f"{num:06d}"
                pg.insert_text(
                    (fx, fy), text,
                    fontsize=args["size"],
                    fontname="HeiTi",
                    color=(0, 0, 0),
                )
                if copy_pages >= 2:
                    new.insert_pdf(doc, from_page=1, to_page=1)
                progress(int(i / total * 100))
                log(f"第 {text} 份完成")

            new.save(args["out"], garbage=3, deflate=True)
        finally:
            new.close()

        msg = (
            f"全部完成：{args['out']}\n"
            f"共 {total} 份，每份 {copy_pages} 页，总 {total * copy_pages} 页"
        )
        return msg, args["out"]
    finally:
        doc.close()