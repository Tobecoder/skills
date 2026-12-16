#!/usr/bin/env python3
"""
WeChat Official Account (微信公众号) Interactive Preview & 1-Click Copy HTML Generator.

Generates a standalone offline HTML preview page with:
- 3 publication-grade inline-styled themes (warm / minimal / forest)
- Zero inline font-family & zero quotes inside style="..." (prevents Chrome CSSOM & WeChat paste corruption)
- Synchronous copy-event rich HTML copy + native selection backup (reliable on file://)
- Automatic WeChat traffic-master (流量主) in-article ad slot calculation (>=300 effective chars per segment)
- Built-in strict HTML & ad-spacing self-validator
"""

import argparse
import html as html_lib
import json
import math
import re
import sys
from pathlib import Path

CLEAN_CHAR_RE = re.compile(r"[\u4e00-\u9fffA-Za-z0-9]")

THEMES = {
    "warm": {
        "name": "暖调杂志风",
        "desc": "温暖克制 · 推荐",
        "swatch": "linear-gradient(90deg, #b85035, #e2b49f)",
        "accent": "#b85035",
        "body": "#333333",
        "strong": "#1f1f1f",
        "muted": "#867e76",
        "cardBg": "#faf6f0",
        "cardBorder": "#ece2d4",
        "markBg": "#f6e7df",
        "closingBg": "#fbf7f2",
        "dividerLine": "#e4d8c8",
    },
    "minimal": {
        "name": "极简黑白风",
        "desc": "报刊专栏 · 利落",
        "swatch": "linear-gradient(90deg, #1f1f1f, #b5b5b5)",
        "accent": "#1f1f1f",
        "body": "#333333",
        "strong": "#111111",
        "muted": "#888888",
        "cardBg": "#f7f7f7",
        "cardBorder": "#e6e6e6",
        "markBg": "#ebebeb",
        "closingBg": "#f8f8f8",
        "dividerLine": "#dddddd",
    },
    "forest": {
        "name": "温润墨绿风",
        "desc": "舒缓书卷 · 耐读",
        "swatch": "linear-gradient(90deg, #2b5f4e, #98bfb2)",
        "accent": "#2b5f4e",
        "body": "#333333",
        "strong": "#1a3b30",
        "muted": "#7a8a84",
        "cardBg": "#f4f8f6",
        "cardBorder": "#dce7e2",
        "markBg": "#e2f0ea",
        "closingBg": "#f5f9f7",
        "dividerLine": "#d2e2db",
    },
}


def strip_markup(text: str) -> str:
    """Remove inline formatting markers (**, ^^, ==) to measure real text."""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"\^\^(.+?)\^\^", r"\1", text)
    text = re.sub(r"==(.+?)==", r"\1", text)
    return text


def clean_char_count(text: str) -> int:
    return len(CLEAN_CHAR_RE.findall(strip_markup(text)))


def block_text(block: dict) -> str:
    btype = block.get("type", "p")
    if btype == "heading":
        return f"{block.get('num', '')}{block.get('title', '')}"
    if btype == "p":
        return block.get("text", "")
    if btype == "quote":
        return " ".join(block.get("paragraphs", []))
    if btype == "card":
        return f"{block.get('num', '')}{block.get('title', '')} {block.get('text', '')}"
    if btype == "closing":
        return f"{block.get('lead', '')} {block.get('quote', '')}"
    if btype == "image_slot":
        return block.get("caption", "")
    return ""


def parse_markdown_to_spec(md_text: str) -> dict:
    """Simple fallback converter from plain Markdown to article spec."""
    lines = md_text.splitlines()
    title = "未命名公众号文章"
    blocks = []
    heading_idx = 0
    quote_buf = []

    def flush_quote():
        nonlocal quote_buf
        if quote_buf:
            blocks.append({"type": "quote", "paragraphs": quote_buf})
            quote_buf = []

    for raw in lines:
        line = raw.strip()
        if not line:
            flush_quote()
            continue
        if line.startswith("# ") and title == "未命名公众号文章":
            flush_quote()
            title = line[2:].strip()
            continue
        if line.startswith("## ") or line.startswith("### "):
            flush_quote()
            heading_idx += 1
            htext = re.sub(r"^#{2,3}\s+", "", line).strip()
            blocks.append({"type": "heading", "num": f"{heading_idx:02d}", "title": htext})
            continue
        if re.match(r"^[-*_]{3,}$", line):
            flush_quote()
            blocks.append({"type": "divider"})
            continue
        if line.startswith(">"):
            quote_buf.append(line.lstrip(">").strip())
            continue
        flush_quote()
        blocks.append({"type": "p", "text": line})

    flush_quote()
    return {
        "title": title,
        "account_name": "你的公众号",
        "alt_titles": [],
        "summary": "",
        "default_theme": "warm",
        "default_ad_mode": "auto",
        "footer_prompt": "读完有什么想法？欢迎在评论区聊聊。",
        "edit_notes": ["由 Markdown 自动转换为公众号排版。"],
        "blocks": blocks,
    }


def is_valid_ad_boundary(blocks: list, after_idx: int) -> bool:
    """Avoid placing ads right after a heading, divider, or mid-card group."""
    if after_idx < 0 or after_idx >= len(blocks) - 1:
        return False
    cur = blocks[after_idx].get("type")
    nxt = blocks[after_idx + 1].get("type")
    if cur in ("heading", "divider", "closing"):
        return False
    if cur == "card" and nxt == "card":
        return False
    if nxt == "divider":
        return False
    return True


def boundary_bonus(blocks: list, after_idx: int) -> int:
    """Prefer natural narrative transitions (e.g., right before a new heading)."""
    nxt = blocks[after_idx + 1].get("type")
    cur = blocks[after_idx].get("type")
    bonus = 0
    if nxt == "heading":
        bonus += 40
    if cur in ("quote", "card"):
        bonus += 15
    if blocks[after_idx].get("ad_after"):
        bonus += 100
    return bonus


def compute_ad_positions(blocks: list, footer_clean_chars: int = 0) -> dict:
    """
    Calculate optimal 1-ad and 2-ad insertion indices (insert AFTER block index i).
    Enforces WeChat's >= 300 effective characters rule per segment (strictly without punctuation).
    Also checks footer_clean_chars=0 safety so toggling footer off still stays >= 300 when possible.
    """
    counts = [clean_char_count(block_text(b)) for b in blocks]
    total_body = sum(counts)
    prefix = [0]
    for c in counts:
        prefix.append(prefix[-1] + c)

    # Check explicit ad_after hints from spec
    hinted = [i for i, b in enumerate(blocks) if b.get("ad_after") and is_valid_ad_boundary(blocks, i)]

    def seg_len(start_idx: int, end_idx_excl: int, include_footer: bool = False) -> int:
        val = prefix[end_idx_excl] - prefix[start_idx]
        if include_footer and end_idx_excl == len(blocks):
            val += footer_clean_chars
        return val

    # 1. Best single in-article ad position
    best_one = None
    best_one_score = -10**9
    for i in range(len(blocks) - 1):
        if not is_valid_ad_boundary(blocks, i):
            continue
        left = seg_len(0, i + 1)
        right_strict = seg_len(i + 1, len(blocks), include_footer=False)
        right_with_footer = seg_len(i + 1, len(blocks), include_footer=True)
        if left >= 300 and right_with_footer >= 300:
            balance_penalty = abs(left - right_with_footer) * 0.25
            strict_bonus = 30 if right_strict >= 300 else 0
            score = boundary_bonus(blocks, i) + strict_bonus - balance_penalty
            if score > best_one_score:
                best_one_score = score
                best_one = i

    # 2. Best dual in-article ad positions
    best_two = None
    best_two_score = -10**9
    # If author explicitly hinted exactly 2 valid positions that both satisfy >=300, honor them!
    if len(hinted) == 2:
        i, j = hinted
        s1 = seg_len(0, i + 1)
        s2 = seg_len(i + 1, j + 1)
        s3_f = seg_len(j + 1, len(blocks), include_footer=True)
        if s1 >= 300 and s2 >= 300 and s3_f >= 300:
            best_two = [i, j]

    if best_two is None:
        for i in range(len(blocks) - 2):
            if not is_valid_ad_boundary(blocks, i):
                continue
            s1 = seg_len(0, i + 1)
            if s1 < 300:
                continue
            for j in range(i + 1, len(blocks) - 1):
                if not is_valid_ad_boundary(blocks, j):
                    continue
                s2 = seg_len(i + 1, j + 1)
                if s2 < 300:
                    continue
                s3_strict = seg_len(j + 1, len(blocks), include_footer=False)
                s3_f = seg_len(j + 1, len(blocks), include_footer=True)
                if s3_f < 300:
                    continue
                target = (total_body + footer_clean_chars) / 3.0
                balance_penalty = (abs(s1 - target) + abs(s2 - target) + abs(s3_f - target)) * 0.25
                strict_bonus = 30 if s3_strict >= 300 else 0
                score = boundary_bonus(blocks, i) + boundary_bonus(blocks, j) + strict_bonus - balance_penalty
                if score > best_two_score:
                    best_two_score = score
                    best_two = [i, j]

    one_segs = None
    if best_one is not None:
        one_segs = [
            seg_len(0, best_one + 1),
            seg_len(best_one + 1, len(blocks), include_footer=True),
        ]

    two_segs = None
    if best_two is not None:
        two_segs = [
            seg_len(0, best_two[0] + 1),
            seg_len(best_two[0] + 1, best_two[1] + 1),
            seg_len(best_two[1] + 1, len(blocks), include_footer=True),
        ]

    return {
        "total_clean_body": total_body,
        "total_clean_with_footer": total_body + footer_clean_chars,
        "one_pos": best_one,
        "one_segs": one_segs,
        "two_pos": best_two,
        "two_segs": two_segs,
    }


def render_inline_markup_py(text: str, t: dict) -> str:
    """Server-side mirror of JS inline renderer, used for build-time strict validation."""
    escaped = html_lib.escape(text, quote=False)
    escaped = re.sub(
        r"==(.+?)==",
        lambda m: f'<strong style="color: {t["strong"]}; font-weight: 700; background-color: {t["markBg"]}; padding: 2px 4px; border-radius: 2px;">{m.group(1)}</strong>',
        escaped,
    )
    escaped = re.sub(
        r"\^\^(.+?)\^\^",
        lambda m: f'<strong style="color: {t["accent"]}; font-weight: 700;">{m.group(1)}</strong>',
        escaped,
    )
    escaped = re.sub(
        r"\*\*(.+?)\*\*",
        lambda m: f'<strong style="color: {t["strong"]}; font-weight: 700;">{m.group(1)}</strong>',
        escaped,
    )
    return escaped


def build_article_html_py(spec: dict, ad_plan: dict, theme_key: str, show_headings: bool, font_size: int, ad_mode: str, show_footer: bool) -> str:
    """Python mirror of client-side builder to rigorously validate all HTML output before saving."""
    t = THEMES[theme_key]
    fs = font_size
    blocks = spec["blocks"]

    def p_style(extra: str = "") -> str:
        return f"margin: 0 0 18px 0; font-size: {fs}px; line-height: 1.85; color: {t['body']}; letter-spacing: 0.7px; text-align: justify; {extra}".strip()

    def render_divider() -> str:
        return (
            f'<section style="margin: 30px 0 28px 0; text-align: center; line-height: 1;">'
            f'<span style="display: inline-block; width: 26px; height: 1px; background-color: {t["dividerLine"]}; vertical-align: middle;"></span>'
            f'<span style="display: inline-block; width: 5px; height: 5px; border-radius: 50%; background-color: {t["accent"]}; margin: 0 10px; vertical-align: middle;"></span>'
            f'<span style="display: inline-block; width: 26px; height: 1px; background-color: {t["dividerLine"]}; vertical-align: middle;"></span>'
            f"</section>"
        )

    def render_ad_slot(label: str) -> str:
        return f'<p style="margin: 24px 0; font-size: 13px; line-height: 1.6; color: {t["muted"]}; text-align: center; letter-spacing: 0.5px;">———【{html_lib.escape(label, quote=False)}】———</p>'

    ad_after_map = {}
    if ad_mode in ("two", "two_bottom") and ad_plan["two_pos"] is not None:
        ad_after_map[ad_plan["two_pos"][0]] = "文中广告位 1：选中本行，点击顶部「广告」直接替换"
        ad_after_map[ad_plan["two_pos"][1]] = "文中广告位 2：选中本行，点击顶部「广告」直接替换"
    elif ad_mode in ("one", "one_bottom") and ad_plan["one_pos"] is not None:
        ad_after_map[ad_plan["one_pos"]] = "文中广告位：选中本行，点击顶部「广告」直接替换"

    out = []
    heading_seen = 0
    prev_was_card = False

    for idx, b in enumerate(blocks):
        btype = b.get("type", "p")
        if btype == "heading":
            heading_seen += 1
            if show_headings:
                top_m = "4px" if heading_seen == 1 else "32px"
                num_html = f'<span style="font-size: 13px; font-weight: 700; color: {t["accent"]}; letter-spacing: 1px; margin-right: 8px;">{html_lib.escape(str(b.get("num", "")), quote=False)}</span>' if b.get("num") else ""
                out.append(
                    f'<section style="margin: {top_m} 0 20px 0; text-align: left;">'
                    f'<section style="display: inline-block; padding-bottom: 6px; border-bottom: 2px solid {t["accent"]};">'
                    f'{num_html}<span style="font-size: 16px; font-weight: 700; color: {t["strong"]}; letter-spacing: 0.8px;">{html_lib.escape(b.get("title", ""), quote=False)}</span>'
                    f"</section></section>"
                )
            elif heading_seen > 1:
                out.append(render_divider())
            prev_was_card = False
        elif btype == "p":
            extra = "margin-top: 22px;" if prev_was_card else ""
            out.append(f'<p style="{p_style(extra)}">{render_inline_markup_py(b.get("text", ""), t)}</p>')
            prev_was_card = False
        elif btype == "quote":
            paras = b.get("paragraphs", [])
            inner = []
            for p_i, p_txt in enumerate(paras):
                mb = "12px" if p_i < len(paras) - 1 else "0"
                inner.append(
                    f'<p style="margin: 0 0 {mb} 0; font-size: {fs}px; line-height: 1.85; color: {t["body"]}; letter-spacing: 0.6px; text-align: justify;">{render_inline_markup_py(p_txt, t)}</p>'
                )
            out.append(
                f'<section style="margin: 20px 0 22px 0; padding: 16px 18px; background-color: {t["cardBg"]}; border-left: 3px solid {t["accent"]}; border-radius: 0 6px 6px 0;">{"".join(inner)}</section>'
            )
            prev_was_card = False
        elif btype == "card":
            badge = (
                f'<span style="display: inline-block; padding: 1px 7px; margin-right: 8px; font-size: 12px; font-weight: 700; color: #ffffff; background-color: {t["accent"]}; border-radius: 4px; vertical-align: 1px;">{html_lib.escape(str(b.get("num", "")), quote=False)}</span>'
                if b.get("num")
                else ""
            )
            out.append(
                f'<section style="margin: 0 0 14px 0; padding: 16px 18px; background-color: {t["cardBg"]}; border: 1px solid {t["cardBorder"]}; border-radius: 8px;">'
                f'<p style="margin: 0 0 8px 0; font-size: {fs}px; line-height: 1.65; font-weight: 700; color: {t["strong"]}; letter-spacing: 0.6px; text-align: left;">{badge}{html_lib.escape(b.get("title", ""), quote=False)}</p>'
                f'<p style="margin: 0; font-size: {fs}px; line-height: 1.85; color: {t["body"]}; letter-spacing: 0.6px; text-align: justify;">{render_inline_markup_py(b.get("text", ""), t)}</p>'
                f"</section>"
            )
            prev_was_card = True
        elif btype == "divider":
            out.append(render_divider())
            prev_was_card = False
        elif btype == "closing":
            lead_html = (
                f'<p style="margin: 0 0 10px 0; font-size: 14px; line-height: 1.75; color: {t["muted"]}; letter-spacing: 0.6px;">{render_inline_markup_py(b["lead"], t)}</p>'
                if b.get("lead")
                else ""
            )
            out.append(
                f'<section style="margin: 22px 0 8px 0; padding: 20px 18px; background-color: {t["closingBg"]}; border-top: 2px solid {t["accent"]}; border-bottom: 1px solid {t["cardBorder"]}; text-align: center;">'
                f'{lead_html}<p style="margin: 0; font-size: {fs + 1}px; line-height: 1.75; font-weight: 700; color: {t["accent"]}; letter-spacing: 0.8px;">{render_inline_markup_py(b.get("quote", ""), t)}</p>'
                f"</section>"
            )
            prev_was_card = False
        elif btype == "image_slot":
            label = b.get("label", "配图")
            cap = f"（{b['caption']}）" if b.get("caption") else ""
            out.append(
                f'<p style="margin: 18px 0; font-size: 13px; line-height: 1.6; color: {t["muted"]}; text-align: center;">{html_lib.escape(f"{label}{cap}", quote=False)}</p>'
            )
            prev_was_card = False

        if idx in ad_after_map:
            out.append(render_ad_slot(ad_after_map[idx]))
            prev_was_card = False

    if ad_mode in ("two_bottom", "one_bottom"):
        out.append(render_ad_slot("文末返佣/自定义广告位：选中本行替换，或直接删除"))

    if show_footer:
        prompt_text = spec.get("footer_prompt") or "读完有什么想法？欢迎在评论区聊聊。"
        out.append(
            f'<section style="margin: 26px 0 4px 0; text-align: center;">'
            f'<section style="margin: 0 0 18px 0; font-size: 12px; color: {t["muted"]}; letter-spacing: 4px;">— END —</section>'
            f'<section style="padding: 14px 16px; background-color: {t["cardBg"]}; border: 1px solid {t["cardBorder"]}; border-radius: 8px; text-align: left;">'
            f'<p style="margin: 0; font-size: 14px; line-height: 1.8; color: {t["muted"]}; letter-spacing: 0.6px;">'
            f'<strong style="color: {t["accent"]}; font-weight: 700;">今日互动：</strong>{render_inline_markup_py(prompt_text, t)}'
            f"</p></section></section>"
        )

    return "".join(out)


def validate_generated_wechat_html(wechat_html: str) -> list:
    """Strict guardrail: 0 font-family, 0 quotes inside style, 0 &quot;, balanced tags."""
    errors = []
    if "font-family" in wechat_html:
        errors.append("Found forbidden inline font-family")
    if "&quot;" in wechat_html:
        errors.append("Found &quot; entity in WeChat HTML")

    tags = re.findall(r"<[^>]+>", wechat_html)
    stack = []
    for tag in tags:
        if tag.startswith("</"):
            m = re.match(r"^<\/([a-zA-Z0-9]+)>$", tag)
            if not m:
                errors.append(f"Malformed closing tag: {tag}")
                continue
            if not stack or stack[-1] != m.group(1):
                errors.append(f"Unbalanced closing tag: {tag}, stack={stack[-3:]}")
            else:
                stack.pop()
        else:
            # Check attribute syntax strictly
            m_name = re.match(r"^<([a-zA-Z0-9]+)", tag)
            if not m_name:
                errors.append(f"Malformed opening tag: {tag}")
                continue
            stripped = re.sub(r'\s+[a-zA-Z0-9_-]+="[^"]*"', "", tag)
            if not re.match(r"^<[a-zA-Z0-9]+>$", stripped):
                errors.append(f"Malformed attributes in tag: {tag}")
            # Check style value has no single quotes
            for sm in re.finditer(r'style="([^"]*)"', tag):
                if "'" in sm.group(1):
                    errors.append(f"Single quote inside style: {sm.group(1)}")
            stack.append(m_name.group(1))
    if stack:
        errors.append(f"Unclosed tags remaining: {stack}")
    return errors


def build_page_html(spec: dict, ad_plan: dict) -> str:
    title = spec.get("title", "未命名公众号文章")
    account_name = spec.get("account_name", "你的公众号")
    default_theme = spec.get("default_theme", "warm")
    if default_theme not in THEMES:
        default_theme = "warm"

    req_ad = spec.get("default_ad_mode", "auto")
    if req_ad == "auto":
        if ad_plan["two_pos"] is not None:
            default_ad_mode = "two"
        elif ad_plan["one_pos"] is not None:
            default_ad_mode = "one"
        else:
            default_ad_mode = "none"
    else:
        default_ad_mode = req_ad
        if default_ad_mode in ("two", "two_bottom") and ad_plan["two_pos"] is None:
            default_ad_mode = "one" if ad_plan["one_pos"] is not None else "none"
        if default_ad_mode in ("one", "one_bottom") and ad_plan["one_pos"] is None:
            default_ad_mode = "none"

    has_two = ad_plan["two_pos"] is not None
    has_one = ad_plan["one_pos"] is not None

    # Build ad toggle buttons dynamically based on article length
    ad_buttons = []
    if has_two:
        ad_buttons.append(("two", "2文中"))
        ad_buttons.append(("two_bottom", "2文中+文末"))
    if has_one:
        ad_buttons.append(("one", "1文中"))
        if not has_two:
            ad_buttons.append(("one_bottom", "1文中+文末"))
    ad_buttons.append(("none", "关闭"))

    ad_btn_html = "\n".join(
        f'              <button type="button" class="seg-btn{" active" if val == default_ad_mode else ""}" data-val="{val}">{label}</button>'
        for val, label in ad_buttons
    )

    # Meta items (Original title, alt titles, summary)
    meta_items = [
        ("原标题", title),
    ]
    for idx, alt in enumerate(spec.get("alt_titles", []), start=1):
        meta_items.append((f"备选 {idx}", alt))
    if spec.get("summary"):
        meta_items.append(("摘要", spec["summary"]))

    meta_html_parts = []
    for badge, txt in meta_items:
        safe_txt = html_lib.escape(txt, quote=True)
        display_txt = html_lib.escape(txt, quote=False)
        meta_html_parts.append(
            f'        <div class="meta-item">\n'
            f'          <div class="meta-text"><span class="meta-badge">{html_lib.escape(badge)}</span>{display_txt}</div>\n'
            f'          <button type="button" class="mini-copy-btn" data-copy="{safe_txt}">复制</button>\n'
            f'        </div>'
        )
    meta_html = "\n".join(meta_html_parts)

    # Stats bar & notes
    total_clean = ad_plan["total_clean_with_footer"]
    est_min = max(1, math.ceil(total_clean / 420))
    if has_two:
        seg_desc = f'双文中间距 <strong>{" / ".join(str(x) for x in ad_plan["two_segs"])}</strong> 纯字'
        ad_note = f'文章有效纯字约 {total_clean} 字，已按微信流量主 ≥300 字间距自动放置 2 个文中广告位（三段纯字分别为 {" / ".join(str(x) for x in ad_plan["two_segs"])} 字）。底部广告直接在公众号发布页勾选即可。'
    elif has_one:
        seg_desc = f'单文中间距 <strong>{" / ".join(str(x) for x in ad_plan["one_segs"])}</strong> 纯字'
        ad_note = f'文章有效纯字约 {total_clean} 字，已自动放置 1 个文中黄金广告位（前后纯字分别为 {" / ".join(str(x) for x in ad_plan["one_segs"])} 字，均 ≥300 字）。'
    else:
        seg_desc = "总字数暂不足 600，不建议插文中广告"
        ad_note = f"当前正文有效纯字约 {total_clean} 字，未达到微信流量主文中广告前后各 ≥300 字门槛，建议仅在发布页勾选底部广告。"

    notes = [ad_note] + list(spec.get("edit_notes", []))
    notes_html = "\n".join(f"          <li>{html_lib.escape(n, quote=False)}</li>" for n in notes)

    theme_buttons_html = "\n".join(
        f'          <button type="button" class="theme-btn{" active" if k == default_theme else ""}" data-theme="{k}">\n'
        f'            <span class="theme-swatch" style="background: {v["swatch"]};"></span>\n'
        f'            <span class="theme-name">{v["name"]}</span>\n'
        f'            <span class="theme-desc">{v["desc"]}</span>\n'
        f'          </button>'
        for k, v in THEMES.items()
    )

    payload = {
        "spec": spec,
        "adPlan": ad_plan,
        "themes": THEMES,
        "defaults": {
            "theme": default_theme,
            "showHeadings": True,
            "fontSize": 15,
            "adMode": default_ad_mode,
            "showFooter": True,
        },
    }
    payload_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>公众号排版预览 · {html_lib.escape(title, quote=False)}</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 0;
      background-color: #f2efe9;
      color: #2b2926;
      font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
      min-height: 100vh;
    }}
    .app-shell {{
      max-width: 1120px;
      margin: 0 auto;
      padding: 28px 20px 56px;
      display: flex;
      gap: 32px;
      align-items: flex-start;
      justify-content: center;
    }}
    .preview-column {{
      flex: 0 0 414px;
      position: sticky;
      top: 24px;
    }}
    .phone-frame {{
      background: #ffffff;
      border-radius: 26px;
      box-shadow: 0 20px 50px rgba(34, 28, 22, 0.10), 0 2px 10px rgba(34, 28, 22, 0.05);
      border: 1px solid #e6e0d6;
      overflow: hidden;
    }}
    .phone-topbar {{
      background: #fafafa;
      border-bottom: 1px solid #efefef;
      padding: 12px 18px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 13px;
      color: #666;
    }}
    .phone-topbar-title {{
      font-weight: 600;
      color: #222;
      font-size: 14px;
    }}
    .phone-scroll {{
      max-height: calc(100vh - 110px);
      overflow-y: auto;
      padding: 22px 18px 40px;
      background: #ffffff;
    }}
    .phone-scroll::-webkit-scrollbar {{ width: 5px; }}
    .phone-scroll::-webkit-scrollbar-thumb {{ background: #ddd6cb; border-radius: 99px; }}
    .mp-header-sim {{
      margin-bottom: 22px;
      padding-bottom: 16px;
      border-bottom: 1px dashed #ece8e0;
    }}
    .mp-header-sim h1 {{
      margin: 0 0 10px 0;
      font-size: 21px;
      line-height: 1.4;
      font-weight: 700;
      color: #1a1a1a;
      letter-spacing: 0.3px;
    }}
    .mp-meta-sim {{
      font-size: 13px;
      color: #8c8c8c;
      display: flex;
      gap: 10px;
      align-items: center;
    }}
    .mp-meta-tag {{
      display: inline-block;
      padding: 1px 6px;
      font-size: 11px;
      background: #f2f2f2;
      color: #666;
      border-radius: 3px;
    }}
    .mp-meta-account {{
      color: #576b95;
      font-weight: 500;
    }}
    #wechat-article {{
      font-family: -apple-system, BlinkMacSystemFont, sans-serif;
    }}
    .panel-column {{
      flex: 1;
      min-width: 320px;
      max-width: 520px;
      display: flex;
      flex-direction: column;
      gap: 18px;
    }}
    .card {{
      background: #ffffff;
      border-radius: 16px;
      padding: 20px 22px;
      border: 1px solid #e6e0d6;
      box-shadow: 0 4px 16px rgba(34, 28, 22, 0.04);
    }}
    .card-title {{
      margin: 0 0 14px 0;
      font-size: 15px;
      font-weight: 700;
      color: #222;
      display: flex;
      align-items: center;
      justify-content: space-between;
    }}
    .card-subtitle {{
      font-size: 12px;
      font-weight: 400;
      color: #888;
    }}
    .primary-btn {{
      width: 100%;
      padding: 14px 18px;
      border: none;
      border-radius: 12px;
      background: #07c160;
      color: #ffffff;
      font-size: 16px;
      font-weight: 600;
      cursor: pointer;
      transition: transform 0.12s ease, background 0.15s ease;
      box-shadow: 0 6px 18px rgba(7, 193, 96, 0.26);
      letter-spacing: 0.5px;
    }}
    .primary-btn:hover {{ background: #06ad56; transform: translateY(-1px); }}
    .primary-btn:active {{ transform: translateY(0); }}
    .secondary-btn {{
      width: 100%;
      margin-top: 8px;
      padding: 9px 14px;
      border: 1px solid #dfd8cd;
      border-radius: 10px;
      background: #faf8f4;
      color: #555;
      font-size: 13px;
      font-weight: 500;
      cursor: pointer;
    }}
    .secondary-btn:hover {{ border-color: #bbb; color: #222; background: #f4f0e8; }}
    .hint-text {{
      margin: 10px 0 0 0;
      font-size: 12.5px;
      line-height: 1.6;
      color: #777;
    }}
    .theme-grid {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 10px;
    }}
    .theme-btn {{
      border: 1.5px solid #e5dfd5;
      background: #fcfbf9;
      border-radius: 10px;
      padding: 10px;
      cursor: pointer;
      text-align: left;
      transition: all 0.15s ease;
    }}
    .theme-btn:hover {{ border-color: #c8bfb2; }}
    .theme-btn.active {{
      border-color: #222;
      background: #fff;
      box-shadow: 0 3px 10px rgba(0, 0, 0, 0.06);
    }}
    .theme-swatch {{
      display: block;
      width: 100%;
      height: 8px;
      border-radius: 99px;
      margin-bottom: 8px;
    }}
    .theme-name {{
      display: block;
      font-size: 13px;
      font-weight: 600;
      color: #222;
      margin-bottom: 2px;
    }}
    .theme-desc {{
      display: block;
      font-size: 11px;
      color: #888;
    }}
    .option-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 10px 0;
      border-bottom: 1px solid #f2eee8;
      gap: 12px;
    }}
    .option-row:last-child {{ border-bottom: none; padding-bottom: 0; }}
    .option-label {{ font-size: 13.5px; color: #333; font-weight: 500; }}
    .option-note {{ display: block; font-size: 11.5px; color: #8c8c8c; margin-top: 2px; font-weight: 400; }}
    .seg-group {{
      display: inline-flex;
      background: #f2efe9;
      border-radius: 8px;
      padding: 3px;
      gap: 2px;
      flex-shrink: 0;
    }}
    .seg-btn {{
      border: none;
      background: transparent;
      color: #666;
      font-size: 12px;
      padding: 5px 9px;
      border-radius: 6px;
      cursor: pointer;
      font-weight: 500;
      white-space: nowrap;
    }}
    .seg-btn.active {{
      background: #ffffff;
      color: #1f1f1f;
      box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
    }}
    .meta-item {{
      background: #faf8f4;
      border: 1px solid #ede7dd;
      border-radius: 10px;
      padding: 10px 12px;
      margin-bottom: 10px;
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 10px;
    }}
    .meta-item:last-child {{ margin-bottom: 0; }}
    .meta-text {{ font-size: 13px; line-height: 1.6; color: #333; flex: 1; }}
    .meta-badge {{
      display: inline-block;
      font-size: 11px;
      color: #b85035;
      background: #f6e7df;
      padding: 1px 6px;
      border-radius: 4px;
      margin-right: 6px;
      font-weight: 600;
    }}
    .mini-copy-btn {{
      flex-shrink: 0;
      border: 1px solid #dfd8cd;
      background: #ffffff;
      color: #444;
      font-size: 12px;
      padding: 4px 10px;
      border-radius: 6px;
      cursor: pointer;
    }}
    .mini-copy-btn:hover {{ border-color: #333; color: #111; }}
    .edit-log {{
      margin: 0;
      padding-left: 18px;
      font-size: 12.5px;
      line-height: 1.75;
      color: #666;
    }}
    .stats-bar {{
      display: flex;
      flex-wrap: wrap;
      gap: 14px;
      font-size: 12px;
      color: #777;
      margin-bottom: 12px;
      padding-bottom: 10px;
      border-bottom: 1px solid #f2eee8;
    }}
    .stats-bar strong {{ color: #222; }}
    .toast {{
      position: fixed;
      top: 22px;
      left: 50%;
      transform: translateX(-50%) translateY(-16px);
      background: #1f1f1f;
      color: #ffffff;
      padding: 11px 20px;
      border-radius: 99px;
      font-size: 13.5px;
      font-weight: 500;
      box-shadow: 0 10px 28px rgba(0, 0, 0, 0.22);
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.2s ease, transform 0.2s ease;
      z-index: 9999;
    }}
    .toast.show {{ opacity: 1; transform: translateX(-50%) translateY(0); }}
    @media (max-width: 860px) {{
      .app-shell {{ flex-direction: column; align-items: center; }}
      .preview-column {{ position: static; width: 100%; max-width: 414px; flex: none; }}
      .panel-column {{ width: 100%; max-width: 414px; }}
    }}
  </style>
</head>
<body>
  <div id="toast" class="toast">已复制</div>

  <div class="app-shell">
    <div class="preview-column">
      <div class="phone-frame">
        <div class="phone-topbar">
          <span>‹ 返回</span>
          <span class="phone-topbar-title">公众号手机预览</span>
          <span>···</span>
        </div>
        <div class="phone-scroll">
          <div class="mp-header-sim">
            <h1>{html_lib.escape(title, quote=False)}</h1>
            <div class="mp-meta-sim">
              <span class="mp-meta-tag">原创</span>
              <span class="mp-meta-account">{html_lib.escape(account_name, quote=False)}</span>
              <span>今天</span>
            </div>
          </div>
          <div id="wechat-article"></div>
        </div>
      </div>
    </div>

    <div class="panel-column">
      <div class="card">
        <div class="card-title">
          <span>发布到微信公众号</span>
          <span class="card-subtitle">纯内联样式 · 无字体引号防乱码</span>
        </div>
        <button id="copyArticleBtn" class="primary-btn" type="button">
          一键复制排版正文（粘贴到公众号后台）
        </button>
        <button id="copyNativeBtn" class="secondary-btn" type="button">
          备用：原生选区复制（若上方粘贴异常可用此项）
        </button>
        <p class="hint-text">
          使用方式：点击绿色按钮 → 打开微信公众号后台新建图文 → 正文区按 <strong>Ctrl + V</strong> 粘贴。广告位为独立顶层段落，选中后直接点顶部「广告」替换，不留空框。
        </p>
      </div>

      <div class="card">
        <div class="card-title">
          <span>风格与版式切换</span>
          <span class="card-subtitle">实时预览 · 所见即所复制</span>
        </div>
        <div class="theme-grid" id="themeGrid">
{theme_buttons_html}
        </div>
        <div style="margin-top: 14px;">
          <div class="option-row">
            <div class="option-label">
              章节小标题
              <span class="option-note">手机端长文加小标题更易扫读</span>
            </div>
            <div class="seg-group" id="headingToggle">
              <button type="button" class="seg-btn active" data-val="on">带编号小标</button>
              <button type="button" class="seg-btn" data-val="off">仅分割线</button>
            </div>
          </div>
          <div class="option-row">
            <div class="option-label">
              正文字号
              <span class="option-note">15px 为主流公号黄金字号</span>
            </div>
            <div class="seg-group" id="fontSizeToggle">
              <button type="button" class="seg-btn active" data-val="15">15px 标准</button>
              <button type="button" class="seg-btn" data-val="16">16px 偏大</button>
            </div>
          </div>
          <div class="option-row">
            <div class="option-label">
              广告位占位
              <span class="option-note">已按微信流量主 ≥300 纯字间距自动测算</span>
            </div>
            <div class="seg-group" id="adToggle">
{ad_btn_html}
            </div>
          </div>
          <div class="option-row">
            <div class="option-label">
              文末互动区
              <span class="option-note">附带 END 标识与评论区引导语</span>
            </div>
            <div class="seg-group" id="footerToggle">
              <button type="button" class="seg-btn active" data-val="on">开启</button>
              <button type="button" class="seg-btn" data-val="off">关闭</button>
            </div>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-title">
          <span>标题与摘要（公众号后台填写用）</span>
        </div>
{meta_html}
      </div>

      <div class="card">
        <div class="card-title">
          <span>排版与广告位说明</span>
        </div>
        <div class="stats-bar">
          <span>有效纯字约 <strong>{total_clean}</strong> 字</span>
          <span>预计阅读 <strong>{est_min}</strong> 分钟</span>
          <span>{seg_desc}</span>
        </div>
        <ul class="edit-log">
{notes_html}
        </ul>
      </div>
    </div>
  </div>

  <script>
    (function () {{
      const PAYLOAD = {payload_json};
      const THEMES = PAYLOAD.themes;
      const SPEC = PAYLOAD.spec;
      const AD_PLAN = PAYLOAD.adPlan;
      const state = Object.assign({{}}, PAYLOAD.defaults);

      function escapeHtml(str) {{
        return String(str || '')
          .replace(/&/g, '&amp;')
          .replace(/</g, '&lt;')
          .replace(/>/g, '&gt;');
      }}

      function renderInline(text, t) {{
        let s = escapeHtml(text);
        s = s.replace(/==(.+?)==/g, '<strong style="color: ' + t.strong + '; font-weight: 700; background-color: ' + t.markBg + '; padding: 2px 4px; border-radius: 2px;">$1</strong>');
        s = s.replace(/\\^\\^(.+?)\\^\\^/g, '<strong style="color: ' + t.accent + '; font-weight: 700;">$1</strong>');
        s = s.replace(/\\*\\*(.+?)\\*\\*/g, '<strong style="color: ' + t.strong + '; font-weight: 700;">$1</strong>');
        return s;
      }}

      function pStyle(t, fs, extra) {{
        return 'margin: 0 0 18px 0; font-size: ' + fs + 'px; line-height: 1.85; color: ' + t.body + '; letter-spacing: 0.7px; text-align: justify;' + (extra ? ' ' + extra : '');
      }}

      function renderDivider(t) {{
        return '<section style="margin: 30px 0 28px 0; text-align: center; line-height: 1;"><span style="display: inline-block; width: 26px; height: 1px; background-color: ' + t.dividerLine + '; vertical-align: middle;"></span><span style="display: inline-block; width: 5px; height: 5px; border-radius: 50%; background-color: ' + t.accent + '; margin: 0 10px; vertical-align: middle;"></span><span style="display: inline-block; width: 26px; height: 1px; background-color: ' + t.dividerLine + '; vertical-align: middle;"></span></section>';
      }}

      function renderAdSlot(label, t) {{
        return '<p style="margin: 24px 0; font-size: 13px; line-height: 1.6; color: ' + t.muted + '; text-align: center; letter-spacing: 0.5px;">———【' + escapeHtml(label) + '】———</p>';
      }}

      function buildArticleHtml() {{
        const t = THEMES[state.theme];
        const fs = state.fontSize;
        const blocks = SPEC.blocks || [];
        const adAfterMap = {{}};

        if ((state.adMode === 'two' || state.adMode === 'two_bottom') && AD_PLAN.two_pos) {{
          adAfterMap[AD_PLAN.two_pos[0]] = '文中广告位 1：选中本行，点击顶部「广告」直接替换';
          adAfterMap[AD_PLAN.two_pos[1]] = '文中广告位 2：选中本行，点击顶部「广告」直接替换';
        }} else if ((state.adMode === 'one' || state.adMode === 'one_bottom') && AD_PLAN.one_pos !== null) {{
          adAfterMap[AD_PLAN.one_pos] = '文中广告位：选中本行，点击顶部「广告」直接替换';
        }}

        const out = [];
        let headingSeen = 0;
        let prevWasCard = false;

        for (let idx = 0; idx < blocks.length; idx++) {{
          const b = blocks[idx];
          const btype = b.type || 'p';

          if (btype === 'heading') {{
            headingSeen++;
            if (state.showHeadings) {{
              const topMargin = headingSeen === 1 ? '4px' : '32px';
              const numHtml = b.num ? '<span style="font-size: 13px; font-weight: 700; color: ' + t.accent + '; letter-spacing: 1px; margin-right: 8px;">' + escapeHtml(b.num) + '</span>' : '';
              out.push('<section style="margin: ' + topMargin + ' 0 20px 0; text-align: left;"><section style="display: inline-block; padding-bottom: 6px; border-bottom: 2px solid ' + t.accent + ';">' + numHtml + '<span style="font-size: 16px; font-weight: 700; color: ' + t.strong + '; letter-spacing: 0.8px;">' + escapeHtml(b.title || '') + '</span></section></section>');
            }} else if (headingSeen > 1) {{
              out.push(renderDivider(t));
            }}
            prevWasCard = false;
          }} else if (btype === 'p') {{
            const extra = prevWasCard ? 'margin-top: 22px;' : '';
            out.push('<p style="' + pStyle(t, fs, extra) + '">' + renderInline(b.text || '', t) + '</p>');
            prevWasCard = false;
          }} else if (btype === 'quote') {{
            const paras = b.paragraphs || [];
            const inner = paras.map(function (pt, pi) {{
              const mb = pi < paras.length - 1 ? '12px' : '0';
              return '<p style="margin: 0 0 ' + mb + ' 0; font-size: ' + fs + 'px; line-height: 1.85; color: ' + t.body + '; letter-spacing: 0.6px; text-align: justify;">' + renderInline(pt, t) + '</p>';
            }}).join('');
            out.push('<section style="margin: 20px 0 22px 0; padding: 16px 18px; background-color: ' + t.cardBg + '; border-left: 3px solid ' + t.accent + '; border-radius: 0 6px 6px 0;">' + inner + '</section>');
            prevWasCard = false;
          }} else if (btype === 'card') {{
            const badge = b.num ? '<span style="display: inline-block; padding: 1px 7px; margin-right: 8px; font-size: 12px; font-weight: 700; color: #ffffff; background-color: ' + t.accent + '; border-radius: 4px; vertical-align: 1px;">' + escapeHtml(b.num) + '</span>' : '';
            out.push('<section style="margin: 0 0 14px 0; padding: 16px 18px; background-color: ' + t.cardBg + '; border: 1px solid ' + t.cardBorder + '; border-radius: 8px;"><p style="margin: 0 0 8px 0; font-size: ' + fs + 'px; line-height: 1.65; font-weight: 700; color: ' + t.strong + '; letter-spacing: 0.6px; text-align: left;">' + badge + escapeHtml(b.title || '') + '</p><p style="margin: 0; font-size: ' + fs + 'px; line-height: 1.85; color: ' + t.body + '; letter-spacing: 0.6px; text-align: justify;">' + renderInline(b.text || '', t) + '</p></section>');
            prevWasCard = true;
          }} else if (btype === 'divider') {{
            out.push(renderDivider(t));
            prevWasCard = false;
          }} else if (btype === 'closing') {{
            const leadHtml = b.lead ? '<p style="margin: 0 0 10px 0; font-size: 14px; line-height: 1.75; color: ' + t.muted + '; letter-spacing: 0.6px;">' + renderInline(b.lead, t) + '</p>' : '';
            out.push('<section style="margin: 22px 0 8px 0; padding: 20px 18px; background-color: ' + t.closingBg + '; border-top: 2px solid ' + t.accent + '; border-bottom: 1px solid ' + t.cardBorder + '; text-align: center;">' + leadHtml + '<p style="margin: 0; font-size: ' + (fs + 1) + 'px; line-height: 1.75; font-weight: 700; color: ' + t.accent + '; letter-spacing: 0.8px;">' + renderInline(b.quote || '', t) + '</p></section>');
            prevWasCard = false;
          }} else if (btype === 'image_slot') {{
            const label = (b.label || '配图') + (b.caption ? '（' + b.caption + '）' : '');
            out.push('<p style="margin: 18px 0; font-size: 13px; line-height: 1.6; color: ' + t.muted + '; text-align: center;">' + escapeHtml(label) + '</p>');
            prevWasCard = false;
          }}

          if (Object.prototype.hasOwnProperty.call(adAfterMap, idx)) {{
            out.push(renderAdSlot(adAfterMap[idx], t));
            prevWasCard = false;
          }}
        }}

        if (state.adMode === 'two_bottom' || state.adMode === 'one_bottom') {{
          out.push(renderAdSlot('文末返佣/自定义广告位：选中本行替换，或直接删除', t));
        }}

        if (state.showFooter) {{
          const promptText = SPEC.footer_prompt || '读完有什么想法？欢迎在评论区聊聊。';
          out.push('<section style="margin: 26px 0 4px 0; text-align: center;"><section style="margin: 0 0 18px 0; font-size: 12px; color: ' + t.muted + '; letter-spacing: 4px;">— END —</section><section style="padding: 14px 16px; background-color: ' + t.cardBg + '; border: 1px solid ' + t.cardBorder + '; border-radius: 8px; text-align: left;"><p style="margin: 0; font-size: 14px; line-height: 1.8; color: ' + t.muted + '; letter-spacing: 0.6px;"><strong style="color: ' + t.accent + '; font-weight: 700;">今日互动：</strong>' + renderInline(promptText, t) + '</p></section></section>');
        }}

        return out.join('');
      }}

      const container = document.getElementById('wechat-article');
      const toastEl = document.getElementById('toast');
      let toastTimer = null;

      function showToast(msg) {{
        toastEl.textContent = msg;
        toastEl.classList.add('show');
        clearTimeout(toastTimer);
        toastTimer = setTimeout(function () {{ toastEl.classList.remove('show'); }}, 2400);
      }}

      function render() {{
        container.innerHTML = buildArticleHtml();
      }}

      function copyNativeSelection() {{
        const range = document.createRange();
        range.selectNodeContents(container);
        const sel = window.getSelection();
        sel.removeAllRanges();
        sel.addRange(range);
        let ok = false;
        try {{
          ok = document.execCommand('copy');
        }} finally {{
          sel.removeAllRanges();
        }}
        showToast(ok ? '已通过原生选区复制！去公众号后台 Ctrl+V 粘贴' : '自动复制受限，请直接鼠标选中左侧预览区按 Ctrl+C');
      }}

      async function copyRichHtml() {{
        const html = buildArticleHtml();
        const plain = container.innerText || container.textContent || '';

        let intercepted = false;
        function handleCopy(e) {{
          if (e.clipboardData) {{
            e.preventDefault();
            e.clipboardData.setData('text/html', html);
            e.clipboardData.setData('text/plain', plain);
            intercepted = true;
          }}
        }}

        const range = document.createRange();
        range.selectNodeContents(container);
        const sel = window.getSelection();
        sel.removeAllRanges();
        sel.addRange(range);

        document.addEventListener('copy', handleCopy);
        let ok = false;
        try {{
          ok = document.execCommand('copy');
        }} finally {{
          document.removeEventListener('copy', handleCopy);
          sel.removeAllRanges();
        }}

        if (ok && intercepted) {{
          showToast('已复制排版正文！直接去公众号后台 Ctrl+V 粘贴');
          return;
        }}

        if (navigator.clipboard && window.ClipboardItem && window.isSecureContext) {{
          try {{
            const item = new ClipboardItem({{
              'text/html': new Blob([html], {{ type: 'text/html' }}),
              'text/plain': new Blob([plain], {{ type: 'text/plain' }})
            }});
            await navigator.clipboard.write([item]);
            showToast('已复制排版正文！直接去公众号后台 Ctrl+V 粘贴');
            return;
          }} catch (err) {{}}
        }}

        copyNativeSelection();
      }}

      async function copyPlainText(text) {{
        if (navigator.clipboard && window.isSecureContext) {{
          try {{
            await navigator.clipboard.writeText(text);
            showToast('已复制文案');
            return;
          }} catch (err) {{}}
        }}
        const ta = document.createElement('textarea');
        ta.value = text;
        ta.style.position = 'fixed';
        ta.style.left = '-9999px';
        document.body.appendChild(ta);
        ta.select();
        try {{
          document.execCommand('copy');
          showToast('已复制文案');
        }} finally {{
          document.body.removeChild(ta);
        }}
      }}

      document.getElementById('themeGrid').addEventListener('click', function (e) {{
        const btn = e.target.closest('.theme-btn');
        if (!btn) return;
        document.querySelectorAll('.theme-btn').forEach(function (b) {{ b.classList.remove('active'); }});
        btn.classList.add('active');
        state.theme = btn.dataset.theme;
        render();
      }});

      function bindSegment(id, callback) {{
        const el = document.getElementById(id);
        if (!el) return;
        el.addEventListener('click', function (e) {{
          const btn = e.target.closest('.seg-btn');
          if (!btn) return;
          el.querySelectorAll('.seg-btn').forEach(function (b) {{ b.classList.remove('active'); }});
          btn.classList.add('active');
          callback(btn.dataset.val);
          render();
        }});
      }}

      bindSegment('headingToggle', function (val) {{ state.showHeadings = val === 'on'; }});
      bindSegment('fontSizeToggle', function (val) {{ state.fontSize = Number(val); }});
      bindSegment('adToggle', function (val) {{ state.adMode = val; }});
      bindSegment('footerToggle', function (val) {{ state.showFooter = val === 'on'; }});

      document.getElementById('copyArticleBtn').addEventListener('click', copyRichHtml);
      document.getElementById('copyNativeBtn').addEventListener('click', copyNativeSelection);

      document.querySelectorAll('.mini-copy-btn').forEach(function (btn) {{
        btn.addEventListener('click', function () {{
          copyPlainText(btn.dataset.copy || '');
        }});
      }});

      render();
    }})();
  </script>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description="Generate WeChat Official Account interactive preview & 1-click copy HTML.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--spec", help="Path to structured article JSON spec")
    group.add_argument("--md", help="Path to plain Markdown draft (auto-parsed fallback)")
    parser.add_argument("--out", required=True, help="Output HTML file path")
    args = parser.parse_args()

    if args.spec:
        spec_path = Path(args.spec)
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
    else:
        md_path = Path(args.md)
        spec = parse_markdown_to_spec(md_path.read_text(encoding="utf-8"))

    footer_prompt = spec.get("footer_prompt") or "读完有什么想法？欢迎在评论区聊聊。"
    footer_clean = clean_char_count(f"END 今日互动 {footer_prompt}")
    ad_plan = compute_ad_positions(spec["blocks"], footer_clean_chars=footer_clean)

    # Validate all combinations before writing
    ad_modes = ["none"]
    if ad_plan["one_pos"] is not None:
        ad_modes.extend(["one", "one_bottom"])
    if ad_plan["two_pos"] is not None:
        ad_modes.extend(["two", "two_bottom"])

    checked = 0
    for theme_key in THEMES:
        for show_h in (True, False):
            for ad_m in ad_modes:
                for show_f in (True, False):
                    rendered = build_article_html_py(spec, ad_plan, theme_key, show_h, 15, ad_m, show_f)
                    errs = validate_generated_wechat_html(rendered)
                    if errs:
                        print(f"[ERROR] Validation failed ({theme_key}, h={show_h}, ad={ad_m}, f={show_f}): {errs}", file=sys.stderr)
                        sys.exit(1)
                    checked += 1

    page_html = build_page_html(spec, ad_plan)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(page_html, encoding="utf-8")

    print(f"[OK] Generated: {out_path}")
    print(f"[Stats] Clean body chars: {ad_plan['total_clean_body']} | With footer: {ad_plan['total_clean_with_footer']}")
    print(f"[Ads] 1-ad segments: {ad_plan['one_segs']} (after block {ad_plan['one_pos']})")
    print(f"[Ads] 2-ad segments: {ad_plan['two_segs']} (after blocks {ad_plan['two_pos']})")
    print(f"[Verify] Passed strict validation across {checked} style combinations (0 inline font-family, 0 style quotes, 0 unbalanced tags).")


if __name__ == "__main__":
    main()
