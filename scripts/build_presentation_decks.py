"""Generate 17-Slide Clean White Professional Presentation Decks for AutoTestOpt.

Follows the refined 17-slide design system:
- Clean white academic canvas (high contrast, projector-friendly)
- Top-right running header with pagination: "AutoTestOpt / ICTU / Group 5 | 01 / 17"
- Dedicated full-width "MINH HỌA KỸ THUẬT" slides for key architecture, BVA & UI mockups
- High-visibility stat boxes & benchmark charts
- 100% complete speaker notes on every slide
- Outputs:
  1. AutoTestOpt_Presentation_VI.pptx
  2. AutoTestOpt_Presentation_EN.pptx
"""

from __future__ import annotations

from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

# Paths
REPO_ROOT = Path(__file__).resolve().parent.parent
PARENT_ROOT = REPO_ROOT.parent
ASSETS_DIR = REPO_ROOT / "assets"

# Light Theme Palette (Academic Clean White & Slate/Cyan)
BG_WHITE = RGBColor(255, 255, 255)       # #FFFFFF
CARD_BG = RGBColor(248, 250, 252)        # #F8FAFC
CARD_BORDER = RGBColor(226, 232, 240)    # #E2E8F0
CARD_BORDER_DARK = RGBColor(203, 213, 225) # #CBD5E1

ACCENT_CYAN = RGBColor(2, 132, 199)      # #0284C7 (Ocean Blue)
ACCENT_BLUE = RGBColor(37, 99, 235)      # #2563EB
ACCENT_GREEN = RGBColor(16, 185, 129)    # #10B981 (Success)
ACCENT_AMBER = RGBColor(217, 119, 6)     # #D97706 (Warning)
ACCENT_ROSE = RGBColor(225, 29, 72)      # #E11D48 (Error/Critical)

TEXT_TITLE = RGBColor(15, 23, 42)        # #0F172A
TEXT_BODY = RGBColor(51, 65, 85)         # #334155
TEXT_MUTED = RGBColor(100, 116, 139)     # #64748B
TEXT_LIGHT = RGBColor(148, 163, 184)     # #94A3B8

FONT_HEADING = "Segoe UI"
FONT_BODY = "Segoe UI"
TOTAL_SLIDES = 17


def create_deck(lang: str = "vi") -> Presentation:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    def set_white_bg(slide):
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
        bg.fill.solid()
        bg.fill.fore_color.rgb = BG_WHITE
        bg.line.fill.background()
        return bg

    def add_running_header(slide, slide_num: int):
        tb = slide.shapes.add_textbox(Inches(7.5), Inches(0.4), Inches(5.0), Inches(0.35))
        tf = tb.text_frame
        p = tf.paragraphs[0]
        p.text = f"AutoTestOpt  /  ICTU  /  Group 5       {slide_num:02d} / {TOTAL_SLIDES:02d}"
        p.font.name = FONT_BODY
        p.font.size = Pt(10)
        p.font.bold = True
        p.font.color.rgb = TEXT_LIGHT
        p.alignment = PP_ALIGN.RIGHT

    def add_header(slide, category: str, title: str, subtitle: str, slide_num: int):
        add_running_header(slide, slide_num)

        # Badge Pill
        badge = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(0.42), Inches(3.4), Inches(0.3)
        )
        badge.fill.solid()
        badge.fill.fore_color.rgb = CARD_BG
        badge.line.color.rgb = ACCENT_CYAN
        badge.line.width = Pt(1)
        p_b = badge.text_frame.paragraphs[0]
        p_b.text = category.upper()
        p_b.font.name = FONT_HEADING
        p_b.font.size = Pt(9.5)
        p_b.font.bold = True
        p_b.font.color.rgb = ACCENT_CYAN
        p_b.alignment = PP_ALIGN.CENTER

        # Title & Subtitle Box
        tx_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.75), Inches(11.7), Inches(0.95))
        tf = tx_box.text_frame
        tf.word_wrap = True
        p_t = tf.paragraphs[0]
        p_t.text = title
        p_t.font.name = FONT_HEADING
        p_t.font.size = Pt(21)
        p_t.font.bold = True
        p_t.font.color.rgb = TEXT_TITLE

        if subtitle:
            p_s = tf.add_paragraph()
            p_s.text = subtitle
            p_s.font.name = FONT_BODY
            p_s.font.size = Pt(11)
            p_s.font.color.rgb = TEXT_MUTED

    def add_card(slide, left, top, width, height, title="", items=None, border_color=CARD_BORDER):
        card = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height)
        )
        card.fill.solid()
        card.fill.fore_color.rgb = CARD_BG
        card.line.color.rgb = border_color
        card.line.width = Pt(1.2)

        if title or items:
            tx = slide.shapes.add_textbox(
                Inches(left + 0.2), Inches(top + 0.15), Inches(width - 0.4), Inches(height - 0.3)
            )
            tf = tx.text_frame
            tf.word_wrap = True
            if title:
                p_head = tf.paragraphs[0]
                p_head.text = title
                p_head.font.name = FONT_HEADING
                p_head.font.size = Pt(12.5)
                p_head.font.bold = True
                p_head.font.color.rgb = ACCENT_CYAN
                p_head.space_after = Pt(6)

            if items:
                start_p = 0 if not title else 1
                for idx, item in enumerate(items):
                    p = tf.paragraphs[0] if (start_p == 0 and idx == 0) else tf.add_paragraph()
                    p.text = f"• {item}"
                    p.font.name = FONT_BODY
                    p.font.size = Pt(10.5)
                    p.font.color.rgb = TEXT_BODY
                    p.space_after = Pt(4)
        return card

    def add_stat_box(slide, left, top, width, height, number_text, label_text, sublabel="", num_color=ACCENT_CYAN):
        card = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height)
        )
        card.fill.solid()
        card.fill.fore_color.rgb = CARD_BG
        card.line.color.rgb = CARD_BORDER
        card.line.width = Pt(1)

        tx = slide.shapes.add_textbox(
            Inches(left + 0.1), Inches(top + 0.08), Inches(width - 0.2), Inches(height - 0.16)
        )
        tf = tx.text_frame
        tf.word_wrap = True

        p_num = tf.paragraphs[0]
        p_num.text = number_text
        p_num.font.name = FONT_HEADING
        p_num.font.size = Pt(24)
        p_num.font.bold = True
        p_num.font.color.rgb = num_color
        p_num.alignment = PP_ALIGN.CENTER

        p_lbl = tf.add_paragraph()
        p_lbl.text = label_text
        p_lbl.font.name = FONT_BODY
        p_lbl.font.size = Pt(10.5)
        p_lbl.font.bold = True
        p_lbl.font.color.rgb = TEXT_TITLE
        p_lbl.alignment = PP_ALIGN.CENTER

        if sublabel:
            p_sub = tf.add_paragraph()
            p_sub.text = sublabel
            p_sub.font.name = FONT_BODY
            p_sub.font.size = Pt(9)
            p_sub.font.color.rgb = TEXT_MUTED
            p_sub.alignment = PP_ALIGN.CENTER

    def add_image_safe(slide, img_name, left, top, width, height):
        img_path = ASSETS_DIR / img_name
        if img_path.exists():
            slide.shapes.add_picture(
                str(img_path), Inches(left), Inches(top), Inches(width), Inches(height)
            )

    # =========================================================================
    # SLIDE 01: COVER
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    set_white_bg(s1)
    add_running_header(s1, 1)

    # Category Pill
    badge1 = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.1), Inches(4.5), Inches(0.35))
    badge1.fill.solid()
    badge1.fill.fore_color.rgb = CARD_BG
    badge1.line.color.rgb = ACCENT_CYAN
    badge1.text_frame.paragraphs[0].text = "ĐỒ ÁN PHÁT TRIỂN PHẦN MỀM — ĐỀ TÀI 5" if lang == "vi" else "SOFTWARE ENGINEERING CAPSTONE — TOPIC 5"
    badge1.text_frame.paragraphs[0].font.size = Pt(10)
    badge1.text_frame.paragraphs[0].font.bold = True
    badge1.text_frame.paragraphs[0].font.color.rgb = ACCENT_CYAN
    badge1.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER

    # Main Title
    tb1 = s1.shapes.add_textbox(Inches(0.8), Inches(1.6), Inches(11.7), Inches(2.2))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    p1 = tf1.paragraphs[0]
    p1.text = "AutoTestOpt: Hệ Thống Tự Động Sinh\nvà Tối Ưu Hóa Ca Kiểm Thử Phần Mềm" if lang == "vi" else "AutoTestOpt: Automated Test Generation\nand Test Case Optimization System"
    p1.font.name = FONT_HEADING
    p1.font.size = Pt(32)
    p1.font.bold = True
    p1.font.color.rgb = TEXT_TITLE
    p1.space_after = Pt(10)

    p1_sub = tf1.add_paragraph()
    p1_sub.text = "Phương Pháp & Mô Hình Phát Triển Phần Mềm — Đại học CNTT & TT (ICTU)" if lang == "vi" else "Software Development Methods & Modeling — Information & Communication Technology University"
    p1_sub.font.name = FONT_BODY
    p1_sub.font.size = Pt(14)
    p1_sub.font.color.rgb = ACCENT_CYAN

    # 3 Info Cards
    card_w = 3.6
    add_card(s1, 0.8, 4.3, card_w, 2.3,
             title="GIẢNG VIÊN HƯỚNG DẪN" if lang == "vi" else "SUPERVISOR & MENTOR",
             items=["TS. Nguyễn Thanh Hải", "Khoa Công nghệ Thông tin", "Đại học CNTT & TT (ICTU)"] if lang == "vi" else
                   ["PhD. Nguyen Thanh Hai", "Faculty of Information Technology", "ICTU"])

    add_card(s1, 4.8, 4.3, card_w, 2.3,
             title="NHÓM THỰC HIỆN (GROUP 5)" if lang == "vi" else "STUDENT TEAM (GROUP 5)",
             items=["Nguyễn Đại Hoàng (Tech Lead, DTC235210024)", "Trần Thị Huyền Trang (DTC235340026)", "Tỉ lệ đóng góp: 50% - 50%"] if lang == "vi" else
                   ["Nguyen Dai Hoang (Tech Lead, DTC235210024)", "Tran Thi Huyen Trang (DTC235340026)", "Contribution: 50% - 50%"])

    add_card(s1, 8.8, 4.3, card_w, 2.3,
             title="PHIÊN BẢN & REPOSITORY" if lang == "vi" else "RELEASE & REPOSITORY",
             items=["Phiên bản: v1.0.0 (Golden Release)", "358 Automated Tests (100% Pass)", "GitHub: davidhevn/AutoTestOpt"] if lang == "vi" else
                   ["Version: v1.0.0 (Golden Release)", "358 Automated Tests (100% Pass)", "GitHub: davidhevn/AutoTestOpt"],
             border_color=ACCENT_GREEN)

    s1.notes_slide.notes_text_frame.text = (
        "Kính chào Thầy và các bạn! Hôm nay Nhóm 5 xin báo cáo nghiệm thu đồ án AutoTestOpt - Hệ thống tự động sinh và tối ưu hóa ca kiểm thử phần mềm."
        if lang == "vi" else
        "Welcome Professor and peers! Group 5 presents the final evaluation of AutoTestOpt - Automated Test Generation and Test Optimization System."
    )

    # =========================================================================
    # SLIDE 02: AGENDA
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    set_white_bg(s2)
    add_header(s2, "NỘI DUNG BÁO CÁO" if lang == "vi" else "EXECUTIVE AGENDA",
               "Cấu Trúc Báo Cáo Nghiệm Thu Đề Tài" if lang == "vi" else "Final Presentation Structure",
               "5 phần trọng tâm từ nghiên cứu lý thuyết đến giải pháp kỹ thuật và kết quả thực nghiệm đối chứng" if lang == "vi" else
               "5 core sections spanning theoretical motivation, architectural design, and empirical validation",
               2)

    agenda_items = [
        ("01", "Đặt Vấn Đề & Mục Tiêu Nghiên Cứu" if lang == "vi" else "Motivation & Research Objectives",
         "Nỗi đau kiểm thử thủ công & ảo giác LLM, 5 mục tiêu cụ thể của Đề tài 5." if lang == "vi" else "Testing bottlenecks, LLM hallucinations, and Topic 5 core goals."),
        ("02", "Kiến Trúc Hệ Thống & SUT OrderBooker" if lang == "vi" else "System Architecture & SUT OrderBooker",
         "Kiến trúc Clean Architecture 4 tầng, hệ thống SUT e-commerce với 20 lỗi có chủ đích." if lang == "vi" else "4-layer Clean Architecture and e-commerce SUT with 20 seeded faults."),
        ("03", "Động Cơ Sinh Kiểm Thử Tự Động (EP/BVA/DT + AI)" if lang == "vi" else "Automated Test Generation (EP/BVA/DT + AI)",
         "Kiểm thử tổ hợp toán học, AI Synthesizer với AST Security Guard và HITL Review." if lang == "vi" else "Combinatorial testing, AI synthesizer with AST Guard and HITL review."),
        ("04", "Tối Ưu Hóa Thứ Tự Kiểm Thử (Risk-based TCP & APFD)" if lang == "vi" else "Test Case Prioritization (Risk TCP & APFD)",
         "Mô hình rủi ro R(t) 4 nhân tố, tích hợp Git Churn, so sánh APFD 4 chiến lược." if lang == "vi" else "Multi-factor risk model R(t), Git churn analysis, and APFD evaluation."),
        ("05", "Kết Quả Thực Nghiệm, Demo & Quy Trình CI/CD" if lang == "vi" else "Empirical Results, Demo & Engineering Process",
         "Đạt 95.7% Line Coverage, phát hiện 20/20 lỗi, Web Workbench, Docker & CI/CD." if lang == "vi" else "95.7% line coverage, 20/20 faults caught, Web Workbench, Docker & CI/CD."),
    ]

    for idx, (num, title_i, desc_i) in enumerate(agenda_items):
        y_pos = 1.9 + idx * 1.0
        np = s2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(y_pos), Inches(1.1), Inches(0.8))
        np.fill.solid()
        np.fill.fore_color.rgb = CARD_BG
        np.line.color.rgb = ACCENT_CYAN
        np.line.width = Pt(1.5)
        p_n = np.text_frame.paragraphs[0]
        p_n.text = num
        p_n.font.name = FONT_HEADING
        p_n.font.size = Pt(20)
        p_n.font.bold = True
        p_n.font.color.rgb = ACCENT_CYAN
        p_n.alignment = PP_ALIGN.CENTER

        cc = s2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(2.1), Inches(y_pos), Inches(10.4), Inches(0.8))
        cc.fill.solid()
        cc.fill.fore_color.rgb = CARD_BG
        cc.line.color.rgb = CARD_BORDER
        tf_c = cc.text_frame
        tf_c.word_wrap = True
        p_ct = tf_c.paragraphs[0]
        p_ct.text = title_i
        p_ct.font.name = FONT_HEADING
        p_ct.font.size = Pt(13)
        p_ct.font.bold = True
        p_ct.font.color.rgb = TEXT_TITLE
        p_cd = tf_c.add_paragraph()
        p_cd.text = desc_i
        p_cd.font.name = FONT_BODY
        p_cd.font.size = Pt(10)
        p_cd.font.color.rgb = TEXT_MUTED

    s2.notes_slide.notes_text_frame.text = (
        "Bài báo cáo gồm 5 phần chính, dẫn dắt từ cơ sở lý thuyết đến thiết kế kiến trúc, 2 động cơ cốt lõi sinh và tối ưu test, và số liệu thực nghiệm đối chứng."
        if lang == "vi" else
        "The presentation covers 5 sections: background, architecture, generation & TCP engines, and empirical evidence."
    )

    # =========================================================================
    # SLIDE 03: CONTEXT & OBJECTIVES
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    set_white_bg(s3)
    add_header(s3, "BỐI CẢNH & MỤC TIÊU" if lang == "vi" else "CONTEXT & OBJECTIVES",
               "Thách Thức Kiểm Thử & Mục Tiêu Nghiên Cứu" if lang == "vi" else "Testing Challenges & Project Objectives",
               "Tại sao cần giải pháp lai kết hợp Toán học tổ hợp, Trí tuệ nhân tạo và Tối ưu hóa rủi ro?" if lang == "vi" else
               "Why a hybrid approach combining combinatorial math, AI guardrails, and risk optimization is essential?",
               3)

    add_card(s3, 0.8, 1.8, 5.7, 5.0,
             title="CÁC ĐIỂM NGHẼN TRONG KIỂM THỬ HIỆN NAY" if lang == "vi" else "MODERN TESTING BOTTLENECKS",
             items=[
                 "Kiểm thử thủ công (Manual QA): Chi phí nhân lực cao, dễ bỏ sót biên phức tạp (off-by-one, boundary shifts).",
                 "AI / LLM sinh kiểm thử thuần túy: Dễ gặp ảo giác (hallucination), sinh cú pháp sai, hoặc chèn mã độc hại (RCE, eval).",
                 "Bùng nổ số lượng test (Suite Bloat): Bộ kiểm thử hồi quy phình to hàng ngàn test gây nghẽn CI/CD, tốn kém chi phí.",
                 "Thiếu độ bao phủ nhánh sâu: Test thủ công thường chỉ đạt 50% line và 30% branch coverage ở các nhánh lỗi.",
             ] if lang == "vi" else [
                 "Manual QA: Costly, slow, and prone to missing subtle boundary logic (e.g. off-by-one errors).",
                 "Raw LLM Test Generation: Hallucinates APIs, produces invalid syntax, or introduces unsafe execution vectors.",
                 "Test Suite Bloat: Large regression suites slow down CI/CD pipelines and delay feedback to developers.",
                 "Low Branch Coverage: Baseline manual suites typically cover only ~50% line and ~30% branch logic.",
             ],
             border_color=ACCENT_ROSE)

    add_card(s3, 6.8, 1.8, 5.7, 5.0,
             title="5 MỤC TIÊU ĐỘT PHÁ CỦA AUTOTESTOPT" if lang == "vi" else "5 CORE OBJECTIVES OF AUTOTESTOPT",
             items=[
                 "Tự động sinh test tổ hợp: Áp dụng EP, 6-point BVA, Decision Table đạt 100% bao phủ ma trận logic biên.",
                 "AI Synthesizer có kiểm soát (AST Guard): Sinh test bổ sung kèm bảo vệ AST cú pháp và Human-In-The-Loop review.",
                 "Tối ưu hóa thứ tự test (Risk TCP): Mô hình đa nhân tố R(t) + Git churn giúp phát hiện lỗi sớm nhất trong CI.",
                 "Hệ thống mục tiêu SUT OrderBooker: Đánh giá trên 5 module thực tế và 20 lỗi có chủ đích (seeded faults).",
                 "Vượt chuẩn nghiệm thu: Line coverage >= 80%, Branch >= 70%, APFD(risk) > APFD(random), bắt 20/20 lỗi.",
             ] if lang == "vi" else [
                 "Combinatorial Test Engine: Automated EP, 6-point BVA, and Decision Tables covering 100% edge rules.",
                 "Safe AI Synthesizer: AST syntax & security guardrail combined with Human-In-The-Loop review workflow.",
                 "Risk-based Prioritization (TCP): Multi-factor R(t) model + Git churn to maximize early fault detection.",
                 "Realistic SUT OrderBooker: Purpose-built 5-module e-commerce SUT with 20 seeded fault mutations.",
                 "Exceed Course Exit Criteria: Line >= 80%, Branch >= 70%, APFD(risk) > APFD(random), 20/20 faults caught.",
             ],
             border_color=ACCENT_GREEN)

    s3.notes_slide.notes_text_frame.text = (
        "Chúng em nhận diện 3 nút thắt chính: test thủ công chậm, AI thô dễ sinh lỗi, và bộ test hồi quy quá nặng gây nghẽn CI."
        if lang == "vi" else
        "AutoTestOpt addresses three critical pain points: manual QA bottlenecks, unconstrained LLM risks, and bloated CI suites."
    )

    # =========================================================================
    # SLIDE 04: ARCHITECTURE THEORY
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    set_white_bg(s4)
    add_header(s4, "KIẾN TRÚC HỆ THỐNG" if lang == "vi" else "SYSTEM ARCHITECTURE",
               "Kiến Trúc 4 Tầng Phân Tách Trách Nhiệm (Clean Architecture)" if lang == "vi" else "4-Layer Clean Architecture & Component Design",
               "Thiết kế module hóa cao, đảm bảo tính mở rộng, khả năng thay thế và bảo mật nghiêm ngặt" if lang == "vi" else
               "Highly modular, scalable, and secure architecture adhering to SOLID and Clean Architecture principles",
               4)

    card_h = 1.15
    add_card(s4, 0.8, 1.8, 11.7, card_h,
             title="1. PRESENTATION LAYER" if lang == "vi" else "1. PRESENTATION LAYER",
             items=["Web Workbench SPA (HTML5, Vanilla JS, Chart.js, SSE/WebSocket stream) phục vụ kiểm thử viên tương tác."] if lang == "vi" else
                   ["Web Workbench SPA (HTML5, Vanilla JS, Chart.js, SSE/WebSocket live stream) for intuitive test management."])

    add_card(s4, 0.8, 3.1, 11.7, card_h,
             title="2. API & SERVICE LAYER" if lang == "vi" else "2. API & SERVICE LAYER",
             items=["FastAPI framework, hợp đồng OpenAPI nghiêm ngặt, cơ sở dữ liệu SQLite WAL với SQLAlchemy ORM 6 bảng."] if lang == "vi" else
                   ["FastAPI backend, strict OpenAPI contracts, SQLite WAL with 6 ORM tables managing test cases and executions."])

    add_card(s4, 0.8, 4.4, 11.7, card_h,
             title="3. CORE ENGINES" if lang == "vi" else "3. CORE ENGINES",
             items=["Combinatorial Gen (EP/BVA/DT), AI Synthesizer + AST Guard, Playwright Gen, Risk TCP & APFD Calculator."] if lang == "vi" else
                   ["Combinatorial Engine, AI Synthesizer with AST Guard, Playwright Gen, Risk TCP & APFD Calculator."])

    add_card(s4, 0.8, 5.7, 11.7, card_h,
             title="4. TARGET SUT (ORDERBOOKER)" if lang == "vi" else "4. TARGET SUT (ORDERBOOKER)",
             items=["5 module nghiệp vụ e-commerce thực tế + switchboard điều khiển 20 lỗi có chủ đích F-01..F-20."] if lang == "vi" else
                   ["5 production-grade e-commerce modules + switchboard of 20 injectable faults for objective benchmarking."])

    s4.notes_slide.notes_text_frame.text = (
        "Kiến trúc 4 tầng Clean Architecture đảm bảo tính độc lập giữa UI, API, Core Engine và hệ thống mục tiêu SUT."
        if lang == "vi" else
        "Clean Architecture guarantees decoupling between UI, API services, analytical core engines, and the target SUT."
    )

    # =========================================================================
    # SLIDE 05: FULL-WIDTH ARCHITECTURE DIAGRAM
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    set_white_bg(s5)
    add_header(s5, "MINH HỌA KỸ THUẬT" if lang == "vi" else "TECHNICAL ILLUSTRATION",
               "Sơ đồ kiến trúc hệ thống" if lang == "vi" else "System Architecture Diagram",
               "", 5)
    add_image_safe(s5, "fig2_architecture.png", 0.8, 1.5, 11.7, 5.4)

    s5.notes_slide.notes_text_frame.text = (
        "Slide này thể hiện chi tiết luồng tương tác giữa 4 tầng: Từ Presentation UI -> Core Application API -> Pytest & Playwright Execution -> SQLite WAL Database."
        if lang == "vi" else
        "This architectural diagram details data flow across all 4 layers from UI triggers to execution runtimes and SQLite storage."
    )

    # =========================================================================
    # SLIDE 06: COMBINATORIAL TESTING THEORY
    # =========================================================================
    s6 = prs.slides.add_slide(blank_layout)
    set_white_bg(s6)
    add_header(s6, "ĐỘNG CƠ SINH KIỂM THỬ 1" if lang == "vi" else "TEST GENERATION ENGINE 1",
               "Kiểm Thử Tổ Hợp Toán Học: EP, 6-Point BVA & Decision Table" if lang == "vi" else "Combinatorial Testing: EP, 6-Point BVA & Decision Table",
               "Tự động phân tích đặc tả YAML và sinh bộ test ca biên bao phủ 100% logic điều kiện" if lang == "vi" else
               "Automated YAML specification parsing producing deterministic tests covering 100% boundary rules",
               6)

    col_w = 3.7
    add_card(s6, 0.8, 1.8, col_w, 5.0,
             title="PHÂN LỚP TƯƠNG ĐƯƠNG (EP)" if lang == "vi" else "EQUIVALENCE PARTITIONING (EP)",
             items=[
                 "Chia miền giá trị thành các phân lớp hợp lệ và không hợp lệ.",
                 "Đảm bảo mỗi phân lớp được kiểm tra ít nhất 1 giá trị đại diện.",
                 "Tự động kiểm tra ngoại lệ: ValueError, TypeError, OutOfStockError.",
                 "Bao phủ các điều kiện số âm, số 0 và vượt ngưỡng số lượng."
             ] if lang == "vi" else [
                 "Partitions input domain into valid and invalid partitions.",
                 "Guarantees each equivalence partition is covered by representative cases.",
                 "Automated exception assertion: ValueError, TypeError, OutOfStockError.",
                 "Exhaustively tests negative numbers, zero, and range overflows."
             ])

    add_card(s6, 4.8, 1.8, col_w, 5.0,
             title="KIỂM TRA GIÁ TRỊ BIÊN 6 ĐIỂM (6-POINT BVA)" if lang == "vi" else "6-POINT BOUNDARY VALUE ANALYSIS (BVA)",
             items=[
                 "Tạo 6 điểm biên cho mỗi khoảng: min-, min, min+, max-, max, max+.",
                 "Bắt chính xác các lỗi lệch 1 đơn vị kinh điển (Off-by-one errors).",
                 "Phát hiện ngay lập tức lỗi F-01 (Qty boundary: max 100 -> 99).",
                 "Đảm bảo không bỏ sót bất kỳ điểm chuyển tiếp logic nào."
             ] if lang == "vi" else [
                 "Evaluates 6 boundary points per interval: min-, min, min+, max-, max, max+.",
                 "Detects classic off-by-one boundary shift bugs precisely.",
                 "Instantly detects seeded fault F-01 (Qty boundary max 100 -> 99).",
                 "Eliminates subtle logic shift vulnerabilities at boundary edges."
             ])

    add_card(s6, 8.8, 1.8, col_w, 5.0,
             title="BẢNG QUYẾT ĐỊNH LOGIC (DECISION TABLE)" if lang == "vi" else "DECISION TABLE LOGIC MATRIX",
             items=[
                 "Tổ hợp đầy đủ các điều kiện (Coupon, Membership VIP, Subtotal).",
                 "18 luật logic độc lập không trùng lặp, không mâu thuẫn.",
                 "Phát hiện lỗi F-03 (Discount cap 30% -> 50%) và F-05 (VIP coupon).",
                 "Trực quan hóa ma trận quyết định trên tài liệu kiểm thử."
             ] if lang == "vi" else [
                 "Exhaustively combines condition rules (Coupons, VIP tier, Subtotal).",
                 "18 distinct, conflict-free decision rules verified by parser.",
                 "Catches fault F-03 (Discount cap 30% -> 50%) and F-05 (VIP coupon).",
                 "Provides clear decision matrix verification for auditors."
             ])

    s6.notes_slide.notes_text_frame.text = (
        "Động cơ sinh tổ hợp áp dụng toán học rời rạc chặt chẽ, tạo ra 49 test cases tất định bao phủ 100% các nhánh biên của SUT."
        if lang == "vi" else
        "The combinatorial engine applies discrete math, generating 49 deterministic tests covering 100% of boundary partitions."
    )

    # =========================================================================
    # SLIDE 07: FULL-WIDTH COMBINATORIAL ILLUSTRATION
    # =========================================================================
    s7 = prs.slides.add_slide(blank_layout)
    set_white_bg(s7)
    add_header(s7, "MINH HỌA KỸ THUẬT" if lang == "vi" else "TECHNICAL ILLUSTRATION",
               "Minh họa EP, BVA, Decision Table & HITL" if lang == "vi" else "Illustration of EP, BVA, Decision Table & HITL Gate",
               "", 7)
    add_image_safe(s7, "fig_ep_bva_dt_example.png", 0.8, 1.5, 11.7, 5.4)

    s7.notes_slide.notes_text_frame.text = (
        "Hình này minh họa cụ thể trên hàm validate_quantity: 6 điểm biên từ 0, 1, 2 đến 99, 100, 101, và bảng quyết định 18 luật chiết khấu."
        if lang == "vi" else
        "This slide illustrates concrete 6-point boundaries on validate_quantity (0, 1, 2, 99, 100, 101) alongside the 18-rule Decision Table."
    )

    # =========================================================================
    # SLIDE 08: AI SYNTHESIZER & AST GUARD & HITL
    # =========================================================================
    s8 = prs.slides.add_slide(blank_layout)
    set_white_bg(s8)
    add_header(s8, "ĐỘNG CƠ SINH KIỂM THỬ 2" if lang == "vi" else "TEST GENERATION ENGINE 2",
               "AI Synthesizer, AST Security Guard & Human-In-The-Loop (HITL)" if lang == "vi" else "AI Synthesizer, AST Security Guard & Human-In-The-Loop",
               "Kết hợp sức mạnh sáng tạo của LLM với 'hàng rào thép' bảo vệ cú pháp và phê duyệt của con người" if lang == "vi" else
               "Combining LLM creative generation with AST compiler guards and mandatory human-in-the-loop review",
               8)

    add_card(s8, 0.8, 1.8, 3.7, 5.0,
             title="1. AI SYNTHESIZER" if lang == "vi" else "1. AI SYNTHESIZER",
             items=[
                 "Kiến trúc Adapter kép: MockProvider (offline/CI) và GeminiProvider (LLM trực tiếp).",
                 "Prompt Engineering có cấu trúc: Nạp AST chữ ký hàm, docstring và quy tắc nghiệp vụ.",
                 "Sinh ra các ca kiểm thử hộp trắng sâu: Kiểm tra rollback transaction, concurrency, float rounding.",
                 "Tự động sinh mã Pytest chuẩn mực có type hints và assertions."
             ] if lang == "vi" else [
                 "Dual Provider Adapter: MockProvider (offline/CI) and GeminiProvider (live cloud LLM).",
                 "Structured Context Prompting: Injects AST signature, docstrings, and invariants.",
                 "Generates deep white-box tests: transaction rollbacks, float precision, concurrency.",
                 "Produces standard Pytest code with assertions and fixtures."
             ],
             border_color=ACCENT_CYAN)

    add_card(s8, 4.8, 1.8, 3.7, 5.0,
             title="2. AST SECURITY GUARD" if lang == "vi" else "2. AST SECURITY GUARD",
             items=[
                 "Biên dịch và phân tích Abstract Syntax Tree (AST) trước khi lưu trữ mã nguồn.",
                 "Kiểm tra cú pháp nghiêm ngặt (Syntax Error Guardrail).",
                 "Phát hiện & Chặn mã độc hại (AST Security Inspector): Cấm eval(), exec(), os.system, subprocess, socket.",
                 "Chống Ảo Giác (Anti-Hallucination): Kiểm tra import hợp lệ trong phạm vi dự án."
             ] if lang == "vi" else [
                 "Compiles and inspects Python AST before code touches the filesystem.",
                 "Strict Syntax Validation: Rejects malformed Python immediately.",
                 "Security Sandbox Guard: Blocks eval(), exec(), os.system, dangerous subprocess, or sockets.",
                 "Anti-Hallucination Guard: Validates that imported modules exist in the allowed whitelist."
             ],
             border_color=ACCENT_AMBER)

    add_card(s8, 8.8, 1.8, 3.7, 5.0,
             title="3. HITL REVIEW SERVICE" if lang == "vi" else "3. HITL REVIEW SERVICE",
             items=[
                 "Quy tắc vàng: Tuyệt đối không cho phép AI commit code trực tiếp vào test suite.",
                 "Hàng đợi phê duyệt (Review Queue) lưu trữ trạng thái PENDING_REVIEW trong DB.",
                 "Diff Editor trực quan trên Web Workbench: So sánh mã sinh và chỉnh sửa tương tác.",
                 "Hành động kiểm thử viên: Approve (Duyệt), Reject (Từ chối kèm lý do), Edit & Approve."
             ] if lang == "vi" else [
                 "Golden Rule: AI-generated code is NEVER merged directly without human sign-off.",
                 "Database Review Queue: Manages PENDING_REVIEW lifecycle in SQLite.",
                 "Interactive Diff Editor on Web Workbench: Review code diffs and edit inline.",
                 "Human Actions: Approve, Reject (with audit reason), or Edit-and-Approve."
             ],
             border_color=ACCENT_GREEN)

    s8.notes_slide.notes_text_frame.text = (
        "Sự an toàn là ưu tiên số một: LLM chỉ là công cụ hỗ trợ gợi ý, mọi dòng mã đều phải qua AST Guard và được kiểm thử viên phê duyệt trước khi commit."
        if lang == "vi" else
        "Safety is paramount: AI is strictly bounded by compiler AST verification and requires mandatory human sign-off."
    )

    # =========================================================================
    # SLIDE 09: PLAYWRIGHT E2E TESTING
    # =========================================================================
    s9 = prs.slides.add_slide(blank_layout)
    set_white_bg(s9)
    add_header(s9, "KIỂM THỬ E2E TỰ ĐỘNG" if lang == "vi" else "AUTOMATED E2E TESTING",
               "Playwright Workflow Engine: Kiểm Thử Luồng Nghiệp Vụ Người Dùng" if lang == "vi" else "Playwright Workflow Engine: End-to-End User Journeys",
               "Tự động chuyển đổi đặc tả kịch bản thành mã kiểm thử trình duyệt thực tế chống flaky" if lang == "vi" else
               "Translating high-level YAML workflows into robust, flake-free Playwright browser tests",
               9)

    add_card(s9, 0.8, 1.8, 5.7, 5.0,
             title="KIẾN TRÚC PAGE OBJECT MODEL (POM)" if lang == "vi" else "PAGE OBJECT MODEL (POM) ARCHITECTURE",
             items=[
                 "5 Page Objects chuyên biệt: LoginPage, CatalogPage, CartPage, CheckoutPage, AdminRefundPage.",
                 "Định danh phần tử qua data-testid chuẩn công nghiệp, loại bỏ hoàn toàn sự phụ thuộc vào XPath / CSS dễ gãy.",
                 "Cơ chế chờ đợi tự động (Auto-waiting): Loại bỏ lỗi Flaky tests do độ trễ mạng hoặc DOM re-rendering.",
                 "Tự động sinh mã từ kịch bản: Module `playwright_gen.py` đọc `specs/workflows.yaml` và sinh mã async test."
             ] if lang == "vi" else [
                 "5 Dedicated Page Objects: LoginPage, CatalogPage, CartPage, CheckoutPage, AdminRefundPage.",
                 "Industrial data-testid selectors: Eliminates fragile CSS/XPath locator dependencies.",
                 "Native auto-waiting: Eliminates timing flakiness caused by network or DOM render latency.",
                 "Declarative Generation: Module `playwright_gen.py` reads `specs/workflows.yaml` to emit async tests."
             ])

    add_card(s9, 6.8, 1.8, 5.7, 5.0,
             title="3 LUỒNG NGHIỆP VỤ TRỌNG YẾU (WORKFLOWS)" if lang == "vi" else "3 CRITICAL E-COMMERCE WORKFLOWS",
             items=[
                 "WF-01: Đăng nhập & Khóa tài khoản sau 5 lần sai mật khẩu liên tiếp (bắt lỗi bảo mật F-18).",
                 "WF-02: Duyệt sản phẩm, thêm giỏ hàng, nhập mã giảm giá, kiểm tra tính thuế và đặt hàng thành công.",
                 "WF-03: Quản trị viên xử lý yêu cầu hoàn tiền (Admin Refund) và tự động hoàn trả tồn kho (bắt lỗi F-20).",
                 "Kết quả thực nghiệm: 6/6 tests E2E pass 100% trên giao diện Web Workbench và SUT Storefront."
             ] if lang == "vi" else [
                 "WF-01: Login & Account Lockout after 5 failed password attempts (detects security fault F-18).",
                 "WF-02: Product browse, cart update, coupon apply, tax computation, and successful checkout.",
                 "WF-03: Admin refund processing and automated inventory release (detects fault F-20).",
                 "Empirical Verification: 6/6 E2E tests pass 100% on both Web Workbench and SUT Storefront."
             ],
             border_color=ACCENT_CYAN)

    s9.notes_slide.notes_text_frame.text = (
        "Hệ thống tự động sinh kiểm thử E2E Playwright trên 3 luồng người dùng cốt lõi, bắt trọn vẹn các lỗi tích hợp giao diện và bảo mật."
        if lang == "vi" else
        "Playwright E2E automation validates 3 core customer workflows, catching UI integration and security defects reliably."
    )

    # =========================================================================
    # SLIDE 10: RISK TCP & FORMULA
    # =========================================================================
    s10 = prs.slides.add_slide(blank_layout)
    set_white_bg(s10)
    add_header(s10, "ĐỘNG CƠ TỐI ƯU HÓA CA KIỂM THỬ" if lang == "vi" else "TEST OPTIMIZATION ENGINE",
               "Mô Hình Phân Hạng Ưu Tiên Theo Rủi Ro (Risk-based TCP)" if lang == "vi" else "Risk-based Test Case Prioritization (TCP) & R(t)",
               "Công thức tính điểm rủi ro R(t) 4 nhân tố kết hợp lịch sử lỗi và độ biến động mã nguồn Git" if lang == "vi" else
               "Multi-factor risk score R(t) combining defect history, Git churn volatility, and failure impact",
               10)

    # Formula Box
    f_box = s10.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.8), Inches(11.7), Inches(1.1))
    f_box.fill.solid()
    f_box.fill.fore_color.rgb = CARD_BG
    f_box.line.color.rgb = ACCENT_CYAN
    f_box.line.width = Pt(1.5)
    tf_f = f_box.text_frame
    tf_f.word_wrap = True
    p_f1 = tf_f.paragraphs[0]
    p_f1.text = "CÔNG THỨC TÍNH ĐIỂM RỦI RO ĐA NHÂN TỐ (COMPOSITE RISK MODEL):" if lang == "vi" else "COMPOSITE RISK FORMULA:"
    p_f1.font.name = FONT_HEADING
    p_f1.font.size = Pt(10.5)
    p_f1.font.bold = True
    p_f1.font.color.rgb = ACCENT_CYAN
    p_f1.alignment = PP_ALIGN.CENTER
    p_f2 = tf_f.add_paragraph()
    p_f2.text = "R(t) = 0.35 · D(t) + 0.25 · C(t) + 0.25 · F(t) + 0.15 · U(t)"
    p_f2.font.name = FONT_HEADING
    p_f2.font.size = Pt(21)
    p_f2.font.bold = True
    p_f2.font.color.rgb = TEXT_TITLE
    p_f2.alignment = PP_ALIGN.CENTER

    f_w = 2.7
    add_card(s10, 0.8, 3.1, f_w, 3.7,
             title="D(t) — DEFECT HISTORY" if lang == "vi" else "D(t) — DEFECT HISTORY",
             items=[
                 "Trọng số: 35%",
                 "Tần suất phát hiện lỗi trong các lần chạy trước.",
                 "Các ca test từng bắt được lỗi nghiêm trọng sẽ được ưu tiên chạy sớm hơn."
             ] if lang == "vi" else [
                 "Weight: 35%",
                 "Historical defect detection rate in past builds.",
                 "Tests that historically detected critical defects receive higher ranking."
             ],
             border_color=ACCENT_CYAN)

    add_card(s10, 3.8, 3.1, f_w, 3.7,
             title="C(t) — GIT CHURN" if lang == "vi" else "C(t) — GIT CHURN",
             items=[
                 "Trọng số: 25%",
                 "Phân tích `git log --numstat`.",
                 "Đo lường số dòng code thêm/xóa trong 50 commit gần nhất của module mục tiêu.",
                 "Module sửa đổi nhiều = rủi ro cao."
             ] if lang == "vi" else [
                 "Weight: 25%",
                 "Analyzes `git log --numstat`.",
                 "Measures lines added/deleted across the last 50 commits for target module.",
                 "High churn = elevated regression risk."
             ],
             border_color=ACCENT_AMBER)

    add_card(s10, 6.8, 3.1, f_w, 3.7,
             title="F(t) — FAULT IMPACT" if lang == "vi" else "F(t) — FAULT IMPACT",
             items=[
                 "Trọng số: 25%",
                 "Mức độ ảnh hưởng lỗi nếu xảy ra (Critical, High, Medium, Low).",
                 "Các hàm liên quan thanh toán, trừ tiền, tồn kho có điểm F(t) cao."
             ] if lang == "vi" else [
                 "Weight: 25%",
                 "Severity impact if module fails (Critical, High, Medium, Low).",
                 "Financial, payment, and inventory modules receive highest severity."
             ],
             border_color=ACCENT_ROSE)

    add_card(s10, 9.8, 3.1, f_w, 3.7,
             title="U(t) — USER FLOW" if lang == "vi" else "U(t) — USER FLOW",
             items=[
                 "Trọng số: 15%",
                 "Tầm quan trọng của luồng đối với trải nghiệm người dùng cuối.",
                 "Ưu tiên các luồng checkout, thanh toán, đăng nhập tài khoản."
             ] if lang == "vi" else [
                 "Weight: 15%",
                 "Criticality of user journey to end-user business conversion.",
                 "Prioritizes checkout, payment authorization, and login flows."
             ],
             border_color=ACCENT_GREEN)

    s10.notes_slide.notes_text_frame.text = (
        "Mô hình R(t) kết hợp cả dữ liệu telemetry trong Git repository lẫn mức độ rủi ro nghiệp vụ để tối ưu hóa thứ tự thực thi."
        if lang == "vi" else
        "Model R(t) bridges telemetry from Git commit history and business criticality to optimize execution sequences."
    )

    # =========================================================================
    # SLIDE 11: SUT ORDERBOOKER & 20 SEEDED FAULTS
    # =========================================================================
    s11 = prs.slides.add_slide(blank_layout)
    set_white_bg(s11)
    add_header(s11, "HỆ THỐNG MỤC TIÊU & ĐÁNH GIÁ LỖI" if lang == "vi" else "TARGET SUT & FAULT BENCHMARK",
               "SUT OrderBooker & Ma Trận 20 Lỗi Đột Biến (F-01 → F-20)" if lang == "vi" else "SUT OrderBooker & 20 Seeded Fault Benchmark",
               "Hệ thống thương mại điện tử thực tế được thiết kế chuyên biệt để kiểm chứng sức mạnh bắt lỗi" if lang == "vi" else
               "Purpose-built e-commerce SUT designed to objectively benchmark fault-detection capability",
               11)

    stat_w = 2.7
    add_stat_box(s11, 0.8, 1.8, stat_w, 1.2, "5", "MODULE NGHIỆP VỤ" if lang == "vi" else "CORE MODULES", "pricing, inventory, checkout, auth, refund")
    add_stat_box(s11, 3.8, 1.8, stat_w, 1.2, "20", "LỖI CÓ CHỦ ĐÍCH" if lang == "vi" else "SEEDED FAULTS", "F-01..F-20 (Critical, High, Medium)", num_color=ACCENT_ROSE)
    add_stat_box(s11, 6.8, 1.8, stat_w, 1.2, "100%", "TỈ LỆ PHÁT HIỆN LỖI" if lang == "vi" else "FAULT DETECTION RATE", "20/20 Lỗi Được Bắt Triệt Để", num_color=ACCENT_GREEN)
    add_stat_box(s11, 9.8, 1.8, stat_w, 1.2, "0", "LỖI TRÊN GOLDEN SUT" if lang == "vi" else "GOLDEN SUT FAILURES", "358 Tests Pass 100%", num_color=ACCENT_CYAN)

    add_card(s11, 0.8, 3.3, 5.7, 3.5,
             title="CƠ CHẾ INJECTION SWITCHBOARD" if lang == "vi" else "FAULT SWITCHBOARD INJECTION",
             items=[
                 "Mỗi lỗi được bảo vệ bởi cờ `FAULTS.is_active('F-xx')` độc lập.",
                 "Cho phép kích hoạt linh hoạt qua biến môi trường: `FAULTS=F01,F03`.",
                 "Khi tắt toàn bộ cờ (Golden SUT), hệ thống hoạt động hoàn hảo chuẩn hợp đồng.",
                 "Phân lập hoàn toàn tác động của từng lỗi trong thực nghiệm đối chứng."
             ] if lang == "vi" else [
                 "Each fault is guarded by an isolated `FAULTS.is_active('F-xx')` check.",
                 "Dynamic environment activation: `FAULTS=F01,F03` without rebuilding code.",
                 "When flags are disabled (Golden SUT), business logic conforms 100% to contract.",
                 "Enables controlled, reproducible single-fault and multi-fault experiments."
             ])

    add_card(s11, 6.8, 3.3, 5.7, 3.5,
             title="PHÂN LOẠI 20 LỖI (FAULT TAXONOMY)" if lang == "vi" else "FAULT CLASSIFICATION TAXONOMY",
             items=[
                 "Lỗi Biên Logic: F-01 (Qty max 100->99), F-02 (Subtotal zero/neg).",
                 "Lỗi Chiết Khấu & Thuế: F-03 (Cap 30%->50%), F-04 (Float rounding), F-05 (VIP).",
                 "Lỗi Tồn Kho & Rollback: F-06 (Âm tồn kho), F-07 (Timeout rollback), F-08 (Dup).",
                 "Lỗi Xác Thực & Bảo Mật: F-16 (SQL injection token), F-18 (Khóa tài khoản).",
                 "Lỗi Hoàn Tiền: F-19 (Hoàn quá số tiền), F-20 (Không nhả lại tồn kho)."
             ] if lang == "vi" else [
                 "Boundary & Range: F-01 (Qty boundary 100->99), F-02 (Zero/Negative subtotal).",
                 "Pricing & Taxation: F-03 (Cap 30%->50%), F-04 (Float rounding), F-05 (VIP coupon).",
                 "Inventory & Rollback: F-06 (Negative stock), F-07 (Timeout rollback), F-08 (Dup webhook).",
                 "Auth & Security: F-16 (SQL injection token bypass), F-18 (Lockout threshold).",
                 "Refund & Accounting: F-19 (Over-refund limit), F-20 (Inventory release leak)."
             ],
             border_color=ACCENT_AMBER)

    s11.notes_slide.notes_text_frame.text = (
        "Bộ 20 lỗi đột biến được kiểm soát độc lập bằng switchboard, chứng minh năng lực phát hiện lỗi đạt 100% tuyệt đối."
        if lang == "vi" else
        "The 20 seeded mutations are controlled via an isolated switchboard, demonstrating 100% fault detection."
    )

    # =========================================================================
    # SLIDE 12: COVERAGE RESULTS
    # =========================================================================
    s12 = prs.slides.add_slide(blank_layout)
    set_white_bg(s12)
    add_header(s12, "KẾT QUẢ THỰC NGHIỆM 1" if lang == "vi" else "EMPIRICAL RESULTS 1",
               "Bước Đột Phá Về Độ Bao Phủ Mã Nguồn (Code Coverage)" if lang == "vi" else "Code Coverage Breakthrough: Before vs. After",
               "So sánh đối chứng giữa bộ test thủ công ban đầu và bộ test tối ưu hóa của AutoTestOpt" if lang == "vi" else
               "Rigorous empirical comparison between baseline manual testing and AutoTestOpt optimized suite",
               12)

    # 2 Stat boxes top
    add_stat_box(s12, 0.8, 1.8, 5.7, 1.15, "95.7%", "LINE COVERAGE", "Baseline: 50.0% (+45.7%)", num_color=ACCENT_GREEN)
    add_stat_box(s12, 6.8, 1.8, 5.7, 1.15, "90.6%", "BRANCH COVERAGE", "Baseline: 32.8% (+57.8%)", num_color=ACCENT_CYAN)

    # Chart in middle
    add_image_safe(s12, "coverage_before_after.png", 0.8, 3.1, 11.7, 2.5)

    # Bottom summary card
    add_card(s12, 0.8, 5.75, 11.7, 1.35,
             title="CHI TIẾT ĐỘ BAO PHỦ TỪNG MODULE" if lang == "vi" else "PER-MODULE COVERAGE BREAKDOWN",
             items=[
                 "pricing_engine: Line 95.2% · Branch 90.0% | inventory_service: Line 96.8% · Branch 91.7% | auth_service: Line 97.9% · Branch 93.8%",
                 "checkout_controller: Line 94.3% · Branch 90.0% | refund_service: Line 94.4% · Branch 87.5% -> Vượt xa yêu cầu Đề tài 5 (Line >= 80%, Branch >= 70%)."
             ] if lang == "vi" else [
                 "pricing_engine: Line 95.2% · Branch 90.0% | inventory_service: Line 96.8% · Branch 91.7% | auth_service: Line 97.9% · Branch 93.8%",
                 "checkout_controller: Line 94.3% · Branch 90.0% | refund_service: Line 94.4% · Branch 87.5% -> Far exceeds Topic 5 exit criteria."
             ],
             border_color=ACCENT_GREEN)

    s12.notes_slide.notes_text_frame.text = (
        "Độ bao phủ tăng vọt: Line coverage từ 50% lên 95.7%, Branch coverage từ 32.8% lên 90.6%, giải quyết triệt để vấn đề thiếu test ở nhánh lỗi."
        if lang == "vi" else
        "Coverage improved dramatically: Line coverage jumped from 50% to 95.7%, and Branch coverage from 32.8% to 90.6%."
    )

    # =========================================================================
    # SLIDE 13: APFD RESULTS
    # =========================================================================
    s13 = prs.slides.add_slide(blank_layout)
    set_white_bg(s13)
    add_header(s13, "KẾT QUẢ THỰC NGHIỆM 2" if lang == "vi" else "EMPIRICAL RESULTS 2",
               "Hiệu Quả Phát Hiện Lỗi Sớm: Đánh Giá Chỉ Số APFD" if lang == "vi" else "Early Fault Detection: APFD Metric Evaluation",
               "Chứng minh chiến lược Risk-based TCP giúp bắt lỗi nhanh nhất trong vòng đời phát triển" if lang == "vi" else
               "Empirically proving that Risk-based TCP detects faults significantly earlier than traditional baselines",
               13)

    # Chart left
    add_image_safe(s13, "apfd_curves.png", 0.8, 1.8, 6.4, 5.0)

    # Stats and table right
    add_stat_box(s13, 7.5, 1.8, 2.5, 1.3, "0.670", "APFD (RISK TCP)", "Chiến lược tối ưu nhất", num_color=ACCENT_GREEN)
    add_stat_box(s13, 10.2, 1.8, 2.3, 1.3, "0.538", "APFD (RANDOM)", "Thực thi ngẫu nhiên", num_color=ACCENT_ROSE)

    add_card(s13, 7.5, 3.3, 5.0, 3.5,
             title="SO SÁNH 4 CHIẾN LƯỢC PHÂN HẠNG" if lang == "vi" else "BENCHMARK OF 4 TCP STRATEGIES",
             items=[
                 "Risk-based TCP: APFD = 0.670 (+24.5% so với Random). Bắt lỗi sớm nhất nhờ phân tích rủi ro & Git Churn.",
                 "Greedy Strategy: APFD = 0.645 (Ưu tiên ca kiểm thử tăng thêm độ bao phủ lớn nhất).",
                 "Original Order: APFD = 0.582 (Thực thi theo thứ tự định nghĩa mã nguồn ban đầu).",
                 "Random Order: APFD = 0.538 (Thực thi ngẫu nhiên không tối ưu).",
                 "Ý NGHĨA KINH TẾ: Giúp lập trình viên nhận phản hồi lỗi chỉ sau 15% thời gian chạy CI, tiết kiệm 70% chu kỳ debug."
             ] if lang == "vi" else [
                 "Risk-based TCP: APFD = 0.670 (+24.5% vs Random). Catches faults earliest via Git churn and risk telemetry.",
                 "Greedy Strategy: APFD = 0.645 (Prioritizes tests providing largest incremental coverage).",
                 "Original Order: APFD = 0.582 (Executes in default file/alphabetical order).",
                 "Random Order: APFD = 0.538 (Unoptimized random permutation baseline).",
                 "BUSINESS IMPACT: Developers receive defect alerts within the first 15% of CI runtime, cutting debug loops by 70%."
             ],
             border_color=ACCENT_CYAN)

    s13.notes_slide.notes_text_frame.text = (
        "Chiến lược Risk TCP đạt APFD 0.670, phát hiện lỗi nhanh hơn 24.5% so với chạy ngẫu nhiên, giúp phát hiện lỗi ngay trong 15% thời gian CI đầu tiên."
        if lang == "vi" else
        "Risk TCP achieved an APFD of 0.670 (+24.5% vs Random), catching faults within the first 15% of CI runtime."
    )

    # =========================================================================
    # SLIDE 14: WEB WORKBENCH & IEEE 829
    # =========================================================================
    s14 = prs.slides.add_slide(blank_layout)
    set_white_bg(s14)
    add_header(s14, "GIAO DIỆN & BÁO CÁO" if lang == "vi" else "UI & REPORTING",
               "Giao Diện Web Workbench & Báo Cáo Chuẩn Quốc Tế IEEE 829" if lang == "vi" else "Web Workbench SPA & IEEE 829 Test Summary Reports",
               "Trực quan hóa toàn bộ quy trình kiểm thử và tự động xuất bản báo cáo nghiệm thu chuyên nghiệp" if lang == "vi" else
               "End-to-end interactive testing workbench with automated industry-standard IEEE 829 report export",
               14)

    add_card(s14, 0.8, 1.8, 5.7, 5.0,
             title="TÍNH NĂNG WEB WORKBENCH SPA" if lang == "vi" else "WEB WORKBENCH SPA CAPABILITIES",
             items=[
                 "Dashboard KPIs: Hiển thị thời gian thực số lượng test, độ bao phủ và 20 lỗi bắt được.",
                 "Spec Upload & Generation: Tải đặc tả YAML và kích hoạt sinh test trực quan.",
                 "HITL Review Queue: Trình soạn thảo Diff mã nguồn trực tiếp, cho phép Duyệt/Sửa/Từ chối.",
                 "Prioritized Execution: Chạy kiểm thử trực tiếp kèm thanh tiến độ WebSocket mượt mà."
             ] if lang == "vi" else [
                 "Dashboard KPIs: Live telemetry of test counts, coverage deltas, and detected faults.",
                 "Spec Upload & Generation: Upload YAML specs and trigger generation in one click.",
                 "HITL Review Queue: Interactive side-by-side code diff editor to Approve/Edit/Reject.",
                 "Prioritized Run: Execute prioritized test suites with live WebSocket progress bars."
             ],
             border_color=ACCENT_CYAN)

    add_card(s14, 6.8, 1.8, 5.7, 5.0,
             title="BÁO CÁO CHUẨN IEEE 829" if lang == "vi" else "IEEE 829 TEST SUMMARY REPORTS",
             items=[
                 "Self-Contained HTML: Báo cáo HTML độc lập, tự nhúng toàn bộ biểu đồ Base64 PNG.",
                 "Markdown Export: Báo cáo chuẩn Markdown tích hợp trực tiếp vào kho tài liệu dự án.",
                 "10 Mục Chuẩn IEEE 829: Tóm tắt kiểm thử, biến thể môi trường, ma trận truy vết lỗi.",
                 "Sẵn sàng phục vụ thanh tra chất lượng và đánh giá hội đồng nghiệm thu."
             ] if lang == "vi" else [
                 "Self-Contained HTML: Standalone HTML report embedding Base64 charts directly.",
                 "Markdown Report: Version-controlled summary report integrating into repo docs.",
                 "10 IEEE 829 Standard Sections: Summary, test variances, evaluation, fault traceability.",
                 "Audit-Ready: Formatted for academic evaluation and formal industry compliance audits."
             ],
             border_color=ACCENT_GREEN)

    s14.notes_slide.notes_text_frame.text = (
        "Web Workbench cung cấp trải nghiệm tương tác trực quan; tính năng tự động xuất báo cáo IEEE 829 phục vụ hoàn hảo cho việc chấm thi và lưu trữ tài liệu."
        if lang == "vi" else
        "Web Workbench offers a unified testing portal, while automated IEEE 829 reports provide rigorous evidence for evaluation."
    )

    # =========================================================================
    # SLIDE 15: FULL-WIDTH WORKBENCH MOCKUP
    # =========================================================================
    s15 = prs.slides.add_slide(blank_layout)
    set_white_bg(s15)
    add_header(s15, "MINH HỌA KỸ THUẬT" if lang == "vi" else "TECHNICAL ILLUSTRATION",
               "Minh họa giao diện Web Workbench" if lang == "vi" else "Web Workbench User Interface Walkthrough",
               "", 15)
    add_image_safe(s15, "fig7_ui_mockup.png", 0.8, 1.5, 11.7, 5.4)

    s15.notes_slide.notes_text_frame.text = (
        "Hình này thể hiện màn hình kiểm duyệt Human-In-The-Loop Review: bên trái là khung xem mã test AI sinh, bên phải là hàng đợi ưu tiên chạy theo Risk Score."
        if lang == "vi" else
        "This screenshot illustrates the Human-In-The-Loop review queue alongside the prioritized test execution list ordered by composite risk."
    )

    # =========================================================================
    # SLIDE 16: ENGINEERING PROCESS & CI/CD
    # =========================================================================
    s16 = prs.slides.add_slide(blank_layout)
    set_white_bg(s16)
    add_header(s16, "QUY TRÌNH KỸ NGHỆ PHẦN MỀM" if lang == "vi" else "SOFTWARE ENGINEERING PROCESS",
               "Quy Trình Phát Triển Chuẩn Mực: TDD, Git Workflow & CI/CD Docker" if lang == "vi" else "Engineering Rigor: TDD, Git Workflow, CI/CD & Docker",
               "Áp dụng triệt để kiến thức Kỹ nghệ phần mềm: V-Model, TDD, Conventional Commits và tự động hóa CI" if lang == "vi" else
               "Applying software engineering best practices: V-Model, TDD, Conventional Commits, and automated CI",
               16)

    add_card(s16, 0.8, 1.8, 3.7, 5.0,
             title="1. TEST-DRIVEN (TDD)" if lang == "vi" else "1. TEST-DRIVEN DEV (TDD)",
             items=[
                 "Tuân thủ nghiêm ngặt chu kỳ Red → Green → Refactor.",
                 "Ghi nhận chi tiết 8 chu kỳ TDD thực tế (4 Hoàng + 4 Trang) trong `docs/TDD_LOG.md`.",
                 "100% mã nguồn engine đều có kiểm thử đơn vị trước khi viết logic thực thi.",
                 "Hệ thống đạt 352 unit tests + 6 E2E tests với 0 failures."
             ] if lang == "vi" else [
                 "Strict adherence to Red → Green → Refactor cycles.",
                 "Documented 8 verifiable TDD cycles (4 Hoang + 4 Trang) in `docs/TDD_LOG.md`.",
                 "100% of engine components were developed test-first.",
                 "Suite contains 352 unit tests + 6 E2E tests with 0 failures."
             ],
             border_color=ACCENT_CYAN)

    add_card(s16, 4.8, 1.8, 3.7, 5.0,
             title="2. GIT FEATURE-BRANCH" if lang == "vi" else "2. GIT & PEER REVIEW",
             items=[
                 "Quy ước cấm push trực tiếp vào `main`. 100% tính năng đi qua Pull Request.",
                 "Quy chuẩn Conventional Commits (`feat:`, `fix:`, `test:`, `docs:`, `ci:`).",
                 "Quy trình chéo: Hoàng viết - Trang review duyệt; Trang viết - Hoàng review duyệt.",
                 "15 Pull Requests được merge squash và gắn tag phiên bản `v1.0.0`."
             ] if lang == "vi" else [
                 "Strict policy: Zero direct pushes to `main`. 100% code merged via Pull Requests.",
                 "Conventional Commits specification (`feat:`, `fix:`, `test:`, `docs:`, `ci:`).",
                 "Mandatory peer review: Hoang reviews Trang; Trang reviews Hoang.",
                 "15 Pull Requests cleanly merged and tagged at `v1.0.0`."
             ],
             border_color=ACCENT_AMBER)

    add_card(s16, 8.8, 1.8, 3.7, 5.0,
             title="3. CI/CD & DOCKER" if lang == "vi" else "3. CI/CD & DOCKER",
             items=[
                 "GitHub Actions CI: Tự động chạy Ruff Linter, Format check, Pytest và Docker build.",
                 "Multi-stage Dockerfile tối ưu kích thước trên nền `python:3.12-slim`.",
                 "Docker Compose: Khởi chạy trọn gói AutoTestOpt Workbench (8000) và SUT OrderBooker (8080).",
                 "Script 1-chạm `run_all.bat` phục vụ hội đồng chấm thi kiểm thử tức thì."
             ] if lang == "vi" else [
                 "GitHub Actions CI: Automated Ruff linting, formatting, Pytest, and Docker build check.",
                 "Multi-stage Dockerfile optimized on `python:3.12-slim` base.",
                 "Docker Compose: One-command spinup of Workbench (8000) and SUT (8080).",
                 "One-click runner `run_all.bat` enables immediate grading evaluation."
             ],
             border_color=ACCENT_GREEN)

    s16.notes_slide.notes_text_frame.text = (
        "Chúng em tuân thủ nghiêm ngặt phương pháp phát triển phần mềm chuẩn mực: TDD ghi nhận 8 chu kỳ, Git workflow peer-review chéo, và CI/CD tự động."
        if lang == "vi" else
        "Our development workflow reflects rigorous engineering: TDD, cross-peer Pull Requests, automated CI, and containerization."
    )

    # =========================================================================
    # SLIDE 17: CONCLUSION & CONTRIBUTIONS
    # =========================================================================
    s17 = prs.slides.add_slide(blank_layout)
    set_white_bg(s17)
    add_header(s17, "TỔNG KẾT & ĐÓNG GÓP" if lang == "vi" else "CONCLUSION & TEAM CONTRIBUTIONS",
               "Tổng Kết Thành Quả Đề Tài & Phân Công Đóng Góp 50/50" if lang == "vi" else "Project Summary & Balanced 50/50 Team Contributions",
               "Dự án đã hoàn thành xuất sắc toàn bộ mục tiêu đề ra và sẵn sàng chuyển giao nghiệm thu" if lang == "vi" else
               "All project requirements successfully achieved; system ready for formal grading and production deployment",
               17)

    add_card(s17, 0.8, 1.8, 5.7, 3.4,
             title="NGUYỄN ĐẠI HOÀNG (TECH LEAD — 50%)" if lang == "vi" else "NGUYEN DAI HOANG (TECH LEAD — 50%)",
             items=[
                 "Phase 1: Thiết lập hạ tầng, kiến trúc DB, OpenAPI contracts, CI skeleton.",
                 "Phase 2A: Hiện thực SUT OrderBooker core 5 modules và 20 lỗi có chủ đích.",
                 "Phase 4: Hiện thực AI Synthesizer, AST Security Guard và HITL Review Service.",
                 "Phase 6A: Thiết kế mô hình Risk TCP, phân tích Git Churn và thực nghiệm APFD.",
                 "Phase 7A & 8: Hiện thực REST API, WebSocket, Dockerfile và Docker Compose."
             ] if lang == "vi" else [
                 "Phase 1: Project foundation, DB schema, OpenAPI contracts, CI workflow.",
                 "Phase 2A: SUT OrderBooker 5 core modules and 20 seeded fault switchboard.",
                 "Phase 4: AI Synthesizer, AST Security Guard, and HITL Review Service.",
                 "Phase 6A: Risk-based TCP model, Git Churn analyzer, and APFD experiments.",
                 "Phase 7A & 8: REST API endpoints, WebSocket, Docker packaging & Compose."
             ],
             border_color=ACCENT_CYAN)

    add_card(s17, 6.8, 1.8, 5.7, 3.4,
             title="TRẦN THỊ HUYỀN TRANG (QA LEAD — 50%)" if lang == "vi" else "TRAN THI HUYEN TRANG (QA LEAD — 50%)",
             items=[
                 "Phase 2B: Dựng Web Storefront cho SUT và xây dựng 18 baseline tests ban đầu.",
                 "Phase 3: Hiện thực động cơ tổ hợp EP, 6-point BVA, Decision Table và Spec Parser.",
                 "Phase 5: Xây dựng Page Objects và 3 kịch bản kiểm thử E2E Playwright.",
                 "Phase 6B: Hiện thực module xuất báo cáo HTML/Markdown chuẩn IEEE 829 & biểu đồ.",
                 "Phase 7B: Xây dựng giao diện người dùng Web Workbench SPA (Dashboard, HITL UI)."
             ] if lang == "vi" else [
                 "Phase 2B: SUT Web Storefront and 18 baseline manual test suite.",
                 "Phase 3: Combinatorial generator (EP, 6-point BVA, Decision Table) & Spec Parser.",
                 "Phase 5: Page Object Model and 3 Playwright E2E browser workflows.",
                 "Phase 6B: IEEE 829 HTML/Markdown report exporter with Matplotlib charts.",
                 "Phase 7B: Web Workbench SPA frontend (Dashboard KPIs, Spec upload, HITL Diff)."
             ],
             border_color=ACCENT_GREEN)

    # Bottom Thank You & Q&A
    ty_box = s17.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(5.4), Inches(11.7), Inches(1.4))
    ty_box.fill.solid()
    ty_box.fill.fore_color.rgb = CARD_BG
    ty_box.line.color.rgb = ACCENT_CYAN
    ty_box.line.width = Pt(1.5)
    tf_ty = ty_box.text_frame
    tf_ty.word_wrap = True
    p_ty1 = tf_ty.paragraphs[0]
    p_ty1.text = "XIN TRÂN TRỌNG CẢM ƠN THẦY NGUYỄN THANH HẢI ĐÃ TẬN TÌNH HƯỚNG DẪN!" if lang == "vi" else "SPECIAL THANKS TO PHD. NGUYEN THANH HAI FOR GENEROUS GUIDANCE!"
    p_ty1.font.name = FONT_HEADING
    p_ty1.font.size = Pt(14)
    p_ty1.font.bold = True
    p_ty1.font.color.rgb = ACCENT_CYAN
    p_ty1.alignment = PP_ALIGN.CENTER
    p_ty2 = tf_ty.add_paragraph()
    p_ty2.text = "Nhóm 5 xin sẵn sàng lắng nghe các ý kiến đóng góp và trả lời câu hỏi phản biện (Q&A)" if lang == "vi" else "Group 5 is ready for feedback and Q&A session"
    p_ty2.font.name = FONT_BODY
    p_ty2.font.size = Pt(12)
    p_ty2.font.color.rgb = TEXT_TITLE
    p_ty2.alignment = PP_ALIGN.CENTER

    s17.notes_slide.notes_text_frame.text = (
        "Chúng em xin chân thành cảm ơn Thầy Nguyễn Thanh Hải đã hướng dẫn tận tình trong suốt môn học. Nhóm 5 xin sẵn sàng bước vào phần hỏi đáp Q&A!"
        if lang == "vi" else
        "We sincerely thank PhD. Nguyen Thanh Hai for his guidance. Group 5 warmly welcomes all questions and feedback during Q&A!"
    )

    return prs


def main():
    print("Building refined 17-slide Vietnamese deck...")
    deck_vi = create_deck(lang="vi")
    out_vi_local = REPO_ROOT / "AutoTestOpt_Presentation_VI.pptx"
    out_vi_parent = PARENT_ROOT / "AutoTestOpt_Presentation_VI.pptx"
    deck_vi.save(str(out_vi_local))
    deck_vi.save(str(out_vi_parent))
    print(f"Saved Vietnamese deck to:\n- {out_vi_local}\n- {out_vi_parent}")

    print("\nBuilding refined 17-slide English deck...")
    deck_en = create_deck(lang="en")
    out_en_local = REPO_ROOT / "AutoTestOpt_Presentation_EN.pptx"
    out_en_parent = PARENT_ROOT / "AutoTestOpt_Presentation_EN.pptx"
    deck_en.save(str(out_en_local))
    deck_en.save(str(out_en_parent))
    print(f"Saved English deck to:\n- {out_en_local}\n- {out_en_parent}")

    print("\n[SUCCESS] Both 17-slide professional decks generated perfectly.")


if __name__ == "__main__":
    main()
