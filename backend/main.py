import os
from typing import Optional

import httpx
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_BASE_URL = "https://api.groq.com/openai/v1"
_configured_text_model = os.getenv("GROQ_TEXT_MODEL", "openai/gpt-oss-20b")
# Llama 3.3 70B was retired on Groq for standard developer accounts.
TEXT_MODEL = "openai/gpt-oss-20b" if _configured_text_model == "llama-3.3-70b-versatile" else _configured_text_model
AUDIO_MODEL = os.getenv("GROQ_AUDIO_MODEL", "whisper-large-v3-turbo")

app = FastAPI(title="DOCU’IA API", description="API sécurisée de l’assistant documentaire.", version="0.2.0")
origins = [item.strip() for item in os.getenv("FRONTEND_ORIGINS", "*").split(",") if item.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

class GenerateRequest(BaseModel):
    document_type: str = Field(min_length=2, max_length=80)
    subject: str = Field(min_length=3, max_length=500)
    instructions: Optional[str] = Field(default="", max_length=5000)
    tone: str = Field(default="Professionnel", max_length=50)

@app.get("/")
async def root():
    return {"message": "Bienvenue sur l’API DOCU’IA", "health": "/health"}

@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "docu-ia-api", "version": "0.2.0"}

@app.post("/api/generate")
async def generate_document(payload: GenerateRequest):
    if not GROQ_API_KEY:
        raise HTTPException(status_code=503, detail="Le service IA n’est pas encore configuré. La variable GROQ_API_KEY doit être ajoutée aux variables secrètes du serveur.")
    prompt = (
        "Tu es l’assistant rédactionnel de DOCU’IA. Rédige en français un document complet, "
        "clair, structuré et directement exploitable. N’invente pas de faits, de dates, de noms "
        "ou de chiffres qui ne sont pas fournis. Signale les informations manquantes entre crochets.\n\n"
        f"Type de document : {payload.document_type}\n"
        f"Sujet : {payload.subject}\n"
        f"Ton souhaité : {payload.tone}\n"
        f"Consignes complémentaires : {payload.instructions or 'Aucune'}"
    )
    try:
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(
                f"{GROQ_BASE_URL}/chat/completions",
                headers={"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"},
                json={"model": TEXT_MODEL, "messages": [{"role": "user", "content": prompt}], "temperature": 0.4},
            )
        if response.is_error:
            try:
                upstream = response.json().get("error", {})
                reason = upstream.get("message") or upstream.get("code") or upstream.get("type") or "Erreur fournisseur"
            except Exception:
                reason = "Réponse fournisseur illisible"
            raise HTTPException(
                status_code=502,
                detail=f"Erreur Groq ({response.status_code}) : {reason}. Vérifiez la clé Groq et le modèle configuré."
            )
        data = response.json()
        text = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        if not text:
            text = "\n".join(
                block.get("text", "")
                for item in data.get("output", [])
                for block in item.get("content", [])
                if block.get("type") == "output_text"
            )
        if not text:
            raise HTTPException(status_code=502, detail="Aucun texte n’a été retourné par le service IA.")
        return {"text": text}
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="La génération prend trop de temps. Réessayez.")
    except httpx.RequestError:
        raise HTTPException(status_code=502, detail="Impossible de joindre le service IA.")

@app.post("/api/transcribe")
async def transcribe_audio(file: UploadFile = File(...)):
    if not GROQ_API_KEY:
        raise HTTPException(status_code=503, detail="La transcription n’est pas encore configurée. La variable GROQ_API_KEY doit être ajoutée aux variables secrètes du serveur.")
    allowed = {".mp3", ".mp4", ".mpeg", ".mpga", ".m4a", ".wav", ".webm", ".ogg", ".flac"}
    filename = file.filename or "audio"
    ext = os.path.splitext(filename.lower())[1]
    if ext not in allowed:
        raise HTTPException(status_code=400, detail="Format audio non pris en charge. Utilisez MP3, M4A, WAV, MP4, OGG, FLAC ou WEBM.")
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Le fichier audio est vide.")
    if len(content) > 25 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Le fichier dépasse la limite de 25 Mo.")
    files = {"file": (filename, content, file.content_type or "application/octet-stream")}
    data = {"model": AUDIO_MODEL}
    try:
        async with httpx.AsyncClient(timeout=180) as client:
            response = await client.post(
                f"{GROQ_BASE_URL}/audio/transcriptions",
                headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
                data=data,
                files=files,
            )
        if response.is_error:
            try:
                upstream = response.json().get("error", {})
                reason = upstream.get("message") or upstream.get("code") or upstream.get("type") or "Erreur fournisseur"
            except Exception:
                reason = "Réponse fournisseur illisible"
            raise HTTPException(
                status_code=502,
                detail=f"Erreur Groq ({response.status_code}) : {reason}. Vérifiez la clé Groq et le modèle audio configuré."
            )
        result = response.json()
        transcript = result.get("text", "")
        if not transcript:
            raise HTTPException(status_code=502, detail="Aucun texte n’a été détecté dans cet enregistrement.")
        return {"text": transcript, "filename": filename}
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="La transcription prend trop de temps. Réessayez avec un fichier plus court.")
    except httpx.RequestError:
        raise HTTPException(status_code=502, detail="Impossible de joindre le service de transcription.")


# Export professionnel DOCX et PDF
from io import BytesIO
import re
from fastapi.responses import StreamingResponse

class ExportRequest(BaseModel):
    text: str = Field(min_length=1, max_length=100000)
    filename: str = Field(default="document-docu-ia", max_length=100)

def _safe_filename(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "-", name).strip("-_")
    return (cleaned or "document-docu-ia")[:80]

def _markdown_parts(line: str):
    return re.split(r"(\\*\\*.*?\\*\\*)", line)

@app.post("/api/export/docx")
async def export_docx(payload: ExportRequest):
    try:
        from docx import Document
        from docx.shared import Pt, Inches, RGBColor
        doc = Document()
        section = doc.sections[0]
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        style = doc.styles["Normal"]
        style.font.name = "Arial"
        style.font.size = Pt(11)
        style.font.color.rgb = RGBColor(38, 48, 65)
        for raw in payload.text.splitlines():
            line = raw.strip()
            if not line:
                doc.add_paragraph()
                continue
            if line in {"---", "***"}:
                continue
            heading = re.match(r"^(#{1,3})\\s+(.*)$", line)
            bullet = re.match(r"^[-*]\\s+(.*)$", line)
            numbered = re.match(r"^\\d+[.)]\\s+(.*)$", line)
            if heading:
                p = doc.add_heading(heading.group(2).replace("**", ""), level=min(len(heading.group(1)), 3))
            elif bullet:
                p = doc.add_paragraph(style="List Bullet")
                line = bullet.group(1)
            elif numbered:
                p = doc.add_paragraph(style="List Number")
                line = numbered.group(1)
            else:
                p = doc.add_paragraph()
            if not heading:
                for part in _markdown_parts(line):
                    bold = part.startswith("**") and part.endswith("**")
                    run = p.add_run(part[2:-2] if bold else part)
                    run.bold = bold
        output = BytesIO()
        doc.save(output)
        output.seek(0)
        filename = _safe_filename(payload.filename) + ".docx"
        return StreamingResponse(output, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document", headers={"Content-Disposition": f'attachment; filename="{filename}"'})
    except ImportError:
        raise HTTPException(status_code=503, detail="L’export Word n’est pas encore installé sur le serveur.")

@app.post("/api/export/pdf")
async def export_pdf(payload: ExportRequest):
    try:
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_LEFT
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, ListFlowable, ListItem, HRFlowable
        from xml.sax.saxutils import escape
        output = BytesIO()
        pdf = SimpleDocTemplate(output, pagesize=A4, rightMargin=2.1*cm, leftMargin=2.1*cm, topMargin=2*cm, bottomMargin=2*cm, title=payload.filename)
        styles = getSampleStyleSheet()
        styles.add(ParagraphStyle(name="DocTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=18, leading=23, textColor=colors.HexColor("#263041"), alignment=TA_LEFT, spaceAfter=14))
        styles.add(ParagraphStyle(name="DocHeading", parent=styles["Heading2"], fontSize=13, leading=17, textColor=colors.HexColor("#5D4C91"), spaceBefore=12, spaceAfter=6))
        styles.add(ParagraphStyle(name="DocBody", parent=styles["BodyText"], fontName="Helvetica", fontSize=10.5, leading=16, textColor=colors.HexColor("#263041"), spaceAfter=7))
        story = []
        for raw in payload.text.splitlines():
            line = raw.strip()
            if not line:
                story.append(Spacer(1, 5))
                continue
            if line in {"---", "***"}:
                story.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#D8DCE5"), spaceBefore=5, spaceAfter=9))
                continue
            heading = re.match(r"^(#{1,3})\\s+(.*)$", line)
            bullet = re.match(r"^[-*]\\s+(.*)$", line)
            numbered = re.match(r"^\\d+[.)]\\s+(.*)$", line)
            safe = escape(line)
            safe = re.sub(r"\\*\\*(.*?)\\*\\*", r"<b>\\1</b>", safe)
            safe = re.sub(r"\\*(.*?)\\*", r"<i>\\1</i>", safe)
            if heading:
                story.append(Paragraph(escape(heading.group(2).replace("**", "")), styles["DocTitle"] if len(heading.group(1)) == 1 else styles["DocHeading"]))
            elif bullet:
                story.append(Paragraph("•　" + re.sub(r"\\*\\*(.*?)\\*\\*", r"<b>\\1</b>", escape(bullet.group(1))), styles["DocBody"]))
            elif numbered:
                story.append(Paragraph(escape(line), styles["DocBody"]))
            else:
                story.append(Paragraph(safe, styles["DocBody"]))
        pdf.build(story)
        output.seek(0)
        filename = _safe_filename(payload.filename) + ".pdf"
        return StreamingResponse(output, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{filename}"'})
    except ImportError:
        raise HTTPException(status_code=503, detail="L’export PDF n’est pas encore installé sur le serveur.")
