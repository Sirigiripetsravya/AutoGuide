# OpenAI Topic-to-PDF Flask App

This Flask app lets a user enter any topic, generates a detailed academic document using OpenAI, and automatically converts the generated content into a downloadable PDF via ReportLab.

## Features

- Topic input form (web UI)
- OpenAI content generation with a strict academic structure
- Automatic PDF generation with headings, paragraphs, and bullet lists
- Direct PDF download from the browser

## Prompt Structure Used

The app uses this instruction style for generation:

- Title
- Introduction
- Background / History
- Key Concepts / Main Explanation
- Applications / Uses
- Advantages
- Disadvantages
- Future Scope
- Conclusion

It also enforces clear headings, bullet points when needed, professional language, and enough detail for a 5-8 page PDF.

## Setup

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Configure environment variables:

```bash
cp .env.example .env
```

Set at least:

- `OPENAI_API_KEY`
- Optional: `OPENAI_MODEL` (default: `gpt-4.1-mini`)
- Optional: `PORT` (default: `5000`)

3. Run the app:

```bash
python3 app.py
```

4. Open in browser:

```text
http://localhost:5000
```

Enter a topic and click **Generate PDF**.
