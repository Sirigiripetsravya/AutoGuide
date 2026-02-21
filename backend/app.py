import html
import os
import re
from datetime import datetime
from io import BytesIO

from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, send_file, url_for
from openai import OpenAI
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-key")

PROMPT_TEMPLATE = """You are a professional academic content writer.

Generate a well-structured, organized, and detailed document about the given topic.

Topic: {USER_TOPIC}

The document must follow this structure:

1. Title
2. Introduction
3. Background / History (if applicable)
4. Key Concepts / Main Explanation
5. Applications / Uses
6. Advantages
7. Disadvantages (if applicable)
8. Future Scope
9. Conclusion

Rules:
- Use clear headings.
- Use bullet points where necessary.
- Use simple but professional language.
- Make it detailed enough for a 5-8 page PDF.
- Avoid repeating information.
- Make it suitable for academic or presentation use.
- Proper spacing between sections.

Generate clean formatted text ready for PDF creation.

Output formatting constraints:
- Use Markdown-style headings (for example: ## Introduction).
- Use "-" for bullet points.
- Do not include code blocks."""


def generate_structured_content(topic: str) -> str:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set.")

    client = OpenAI(api_key=api_key)
    model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
    prompt = PROMPT_TEMPLATE.format(USER_TOPIC=topic)

    response = client.chat.completions.create(
        model=model,
        temperature=0.45,
        messages=[
            {
                "role": "system",
                "content": (
                    "You write polished, accurate, and structured academic documents "
                    "with clear headings and clean formatting."
                ),
            },
            {"role": "user", "content": prompt},
        ],
    )
    content = (response.choices[0].message.content or "").strip()
    if not content:
        raise RuntimeError("OpenAI returned an empty response.")
    return content


def build_styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="DocumentTitle",
            parent=styles["Title"],
            alignment=TA_CENTER,
            fontSize=24,
            leading=28,
            spaceAfter=10,
        )
    )
    styles.add(
        ParagraphStyle(
            name="DocumentMeta",
            parent=styles["Normal"],
            alignment=TA_CENTER,
            fontSize=10,
            leading=12,
            spaceAfter=16,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SectionHeading",
            parent=styles["Heading2"],
            fontSize=14,
            leading=18,
            spaceBefore=8,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="BodyTextCustom",
            parent=styles["BodyText"],
            fontSize=11,
            leading=16,
            spaceAfter=4,
        )
    )
    return styles


def content_to_story(content: str, styles):
    story = []
    bullets = []

    def flush_bullets():
        nonlocal bullets
        if not bullets:
            return
        list_items = [
            ListItem(Paragraph(html.escape(item), styles["BodyTextCustom"])) for item in bullets
        ]
        story.append(ListFlowable(list_items, bulletType="bullet", leftIndent=18))
        story.append(Spacer(1, 8))
        bullets = []

    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line:
            flush_bullets()
            story.append(Spacer(1, 6))
            continue

        if line.startswith("## "):
            flush_bullets()
            heading = line.removeprefix("## ").strip()
            story.append(Paragraph(html.escape(heading), styles["SectionHeading"]))
            continue

        if line.startswith("# "):
            flush_bullets()
            heading = line.removeprefix("# ").strip()
            story.append(Paragraph(html.escape(heading), styles["SectionHeading"]))
            continue

        if re.match(r"^\d+\.\s+", line):
            flush_bullets()
            story.append(Paragraph(html.escape(line), styles["SectionHeading"]))
            continue

        if line.startswith(("- ", "* ", "• ")):
            bullets.append(line[2:].strip())
            continue

        flush_bullets()
        story.append(Paragraph(html.escape(line), styles["BodyTextCustom"]))

    flush_bullets()
    return story


def create_pdf(topic: str, content: str) -> BytesIO:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=45,
        rightMargin=45,
        topMargin=45,
        bottomMargin=45,
        title=f"Academic Document - {topic}",
    )

    styles = build_styles()
    generated_on = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    story = [
        Paragraph(html.escape(topic), styles["DocumentTitle"]),
        Paragraph(f"Generated on {generated_on}", styles["DocumentMeta"]),
        Spacer(1, 10),
    ]
    story.extend(content_to_story(content, styles))

    doc.build(story)
    buffer.seek(0)
    return buffer


def safe_filename(topic: str) -> str:
    normalized = re.sub(r"[^a-zA-Z0-9]+", "_", topic).strip("_").lower()
    return f"{normalized or 'academic_document'}.pdf"


@app.route("/")
def index():
    return render_template("index.html", selected_model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"))


@app.route("/generate", methods=["POST"])
def generate_pdf():
    topic = request.form.get("topic", "").strip()
    if not topic:
        flash("Please enter a topic before generating the PDF.")
        return redirect(url_for("index"))

    try:
        content = generate_structured_content(topic)
        pdf_file = create_pdf(topic, content)
    except Exception as exc:
        flash(f"Unable to generate the PDF right now: {exc}")
        return redirect(url_for("index"))

    return send_file(
        pdf_file,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=safe_filename(topic),
    )


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=int(os.getenv("PORT", "5000")))