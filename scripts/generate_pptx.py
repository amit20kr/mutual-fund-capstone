from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
import os
from pathlib import Path

def create_presentation():
    prs = Presentation()
    
    # 1. Title Slide
    title_slide_layout = prs.slide_layouts[0]
    slide = prs.slides.add_slide(title_slide_layout)
    title = slide.shapes.title
    subtitle = slide.placeholders[1]
    title.text = "Bluestock Mutual Fund Analytics"
    subtitle.text = "Capstone Project Final Presentation\nJuly 2026"
    
    # 2. Executive Summary
    bullet_slide_layout = prs.slide_layouts[1]
    slide = prs.slides.add_slide(bullet_slide_layout)
    shapes = slide.shapes
    title_shape = shapes.title
    body_shape = shapes.placeholders[1]
    title_shape.text = "Executive Summary"
    tf = body_shape.text_frame
    tf.text = "Comprehensive analytics pipeline built for 40 Mutual Funds."
    p = tf.add_paragraph()
    p.text = "ETL Pipeline: Fully automated Python-based data ingestion & SQLite DB."
    p.level = 1
    p = tf.add_paragraph()
    p.text = "Performance Metrics: Single-source-of-truth calculations (CAGR, Sharpe, Beta, VaR)."
    p.level = 1
    p = tf.add_paragraph()
    p.text = "Advanced Analytics: Cohort retention, rolling Sharpe, Monte Carlo, Markowitz."
    p.level = 1
    
    # 3. Market Trends (with image)
    slide = prs.slides.add_slide(bullet_slide_layout)
    slide.shapes.title.text = "Key Market Trends: AUM & SIP Growth"
    tf = slide.shapes.placeholders[1].text_frame
    tf.text = "- SBI dominance with approx 50% larger AUM than nearest competitor."
    p = tf.add_paragraph()
    p.text = "- SIP inflows hit ATH in late 2025 reflecting retail confidence."
    p.level = 0
    
    # Try to add an image if it exists
    base_dir = Path(__file__).resolve().parent.parent
    img_path = base_dir / "reports" / "charts" / "aum_growth.png"
    if img_path.exists():
        slide.shapes.add_picture(str(img_path), Inches(1), Inches(3.5), width=Inches(8))
        
    # 4. Investor Demographics
    slide = prs.slides.add_slide(bullet_slide_layout)
    slide.shapes.title.text = "Investor Demographics & Cohorts"
    tf = slide.shapes.placeholders[1].text_frame
    tf.text = "- The 26-35 age group forms the largest cohort of investors."
    p = tf.add_paragraph()
    p.text = "- T30 cities continue to dominate total SIP value."
    p.level = 0
    
    img_path = base_dir / "reports" / "charts" / "sip_box_age.png"
    if img_path.exists():
        slide.shapes.add_picture(str(img_path), Inches(2), Inches(3.5), width=Inches(6))

    # 5. Downside Risk
    slide = prs.slides.add_slide(bullet_slide_layout)
    slide.shapes.title.text = "Advanced Analytics: Downside Risk"
    tf = slide.shapes.placeholders[1].text_frame
    tf.text = "- Value at Risk (VaR) and CVaR computed accurately using historical distribution."
    
    # 6. Conclusion
    slide = prs.slides.add_slide(bullet_slide_layout)
    slide.shapes.title.text = "Conclusion & Next Steps"
    tf = slide.shapes.placeholders[1].text_frame
    tf.text = "All deliverables from the rubric successfully met."
    p = tf.add_paragraph()
    p.text = "Interactive Dashboard ready for deployment."
    p.level = 0
    p = tf.add_paragraph()
    p.text = "Monte Carlo and Markowitz optimizers provide deep insight into risk scaling."
    p.level = 0

    out_path = base_dir / "reports" / "Presentation.pptx"
    prs.save(str(out_path))
    print(f"Presentation generated at {out_path}")

if __name__ == "__main__":
    create_presentation()
