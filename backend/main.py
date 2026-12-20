import os
from typing import Optional

import httpx
from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_PUBLISHABLE_KEY = os.getenv("SUPABASE_PUBLISHABLE_KEY") or os.getenv("SUPABASE_ANON_KEY")
bearer_scheme = HTTPBearer(auto_error=False)

async def require_user(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)):
    """Validate the Supabase access token before allowing billable API operations."""
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Connexion requise. Veuillez vous reconnecter.")
    if not SUPABASE_URL or not SUPABASE_PUBLISHABLE_KEY:
        raise HTTPException(status_code=503, detail="La vérification des comptes n’est pas configurée sur le serveur.")
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(
                f"{SUPABASE_URL}/auth/v1/user",
                headers={
                    "apikey": SUPABASE_PUBLISHABLE_KEY,
                    "Authorization": f"Bearer {credentials.credentials}",
                },
            )
        if response.status_code != 200:
            raise HTTPException(status_code=401, detail="Session invalide ou expirée. Veuillez vous reconnecter.")
        user = response.json()
        if not user.get("id"):
            raise HTTPException(status_code=401, detail="Session invalide. Veuillez vous reconnecter.")
        return user
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Impossible de vérifier votre session. Réessayez dans un instant.")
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
async def generate_document(payload: GenerateRequest, current_user=Depends(require_user)):
    if not GROQ_API_KEY:
        raise HTTPException(status_code=503, detail="Le service IA n’est pas encore configuré. La variable GROQ_API_KEY doit être ajoutée aux variables secrètes du serveur.")
    document_type_key = payload.document_type.strip().casefold()
    structure_guidance = {
        "lettre administrative": (
            "Structure conseillée : objet précis ; formule d’appel adaptée ; contexte et motif ; "
            "demande ou information formulée clairement ; modalités ou échéance uniquement si fournies ; "
            "formule de courtoisie ; emplacement de signature si nécessaire. "
            "N’invente ni destinataire, ni fonction, ni référence, ni base légale."
        ),
        "rapport": (
            "Structure conseillée selon les éléments disponibles : titre ; contexte et objectifs ; "
            "méthodologie ou période ; activités réalisées ; résultats observés ; difficultés ; "
            "enseignements ; recommandations ; conclusion. "
            "N’ajoute une rubrique que si elle apporte réellement quelque chose au sujet."
        ),
        "compte rendu": (
            "Structure conseillée : titre de la réunion ou activité ; date, lieu et participants uniquement "
            "s’ils sont fournis ; ordre du jour ou objet ; points examinés ; échanges et constats ; "
            "décisions explicitement confirmées ; actions à suivre avec responsables et délais seulement "
            "s’ils sont connus. Sépare les décisions des simples propositions."
        ),
        "discours": (
            "Structure conseillée : accroche adaptée au public ; salutations protocolaires uniquement "
            "pour les personnes citées ; introduction ; idées principales organisées en progression ; "
            "illustrations tirées des informations fournies ; conclusion mémorable. "
            "Évite les formules grandiloquentes et les répétitions."
        ),
        "communiqué": (
            "Structure conseillée : titre informatif ; information essentielle dès le début ; "
            "faits vérifiés et contexte ; précisions utiles ; déclaration uniquement si elle est fournie ; "
            "coordonnées ou contact uniquement s’ils sont fournis."
        ),
        "projet": (
            "Structure conseillée selon les données disponibles : contexte et justification ; problème "
            "à résoudre ; objectifs ; bénéficiaires ; résultats attendus ; activités ; calendrier ; "
            "partenaires et gouvernance ; suivi-évaluation ; budget uniquement si des montants sont fournis ; "
            "risques et mesures d’atténuation. Distingue les acquis, les prévisions et les hypothèses."
        ),
        "synthèse": (
            "Présente d’abord l’idée centrale, puis les informations essentielles regroupées par thèmes, "
            "les constats majeurs et, si le contenu le permet, les conclusions. Reste fidèle à la source "
            "et ne transforme pas une possibilité en certitude."
        ),
        "cv": (
            "Organise les informations fournies en rubriques lisibles : profil ; expériences ; formation ; "
            "compétences ; langues ; certifications ou autres éléments pertinents. "
            "N’invente aucun diplôme, employeur, date, niveau ou compétence."
        ),
    }.get(
        document_type_key,
        "Choisis une structure sobre et adaptée au type de document, sans ajouter de rubriques artificielles."
    )
    prompt = (
        "Tu es le rédacteur professionnel de DOCU’IA, spécialisé dans les documents administratifs, "
        "institutionnels, associatifs et professionnels. Rédige en français un document précis, "
        "fluide, naturel, cohérent et directement exploitable après relecture. "
        "Respecte strictement les informations fournies : n’invente aucun nom, fait, chiffre, date, "
        "lieu, fonction, résultat, citation, référence juridique, décision, budget ou engagement. "
        "Ne présente jamais une hypothèse, une recommandation ou un objectif comme un fait accompli. "
        "En cas de contradiction dans les informations, ne tranche pas : signale le point à vérifier "
        "dans « Informations à compléter ». "
        "Adapte le niveau de langue au ton demandé et au destinataire. Évite les expressions creuses, "
        "les répétitions, les introductions interminables et les formulations artificiellement emphatiques. "
        "N’utilise jamais de tableau Markdown ni de lignes contenant des barres verticales. "
        "Privilégie des titres hiérarchisés, des paragraphes équilibrés et des listes à puces lorsque cela "
        "améliore la lecture. Ne produis pas un formulaire générique ni des rubriques vides. "
        "La structure spécifique à respecter est la suivante : " + structure_guidance + " "
        "Si des informations essentielles manquent, rédige les parties possibles et termine par une courte "
        "rubrique « Informations à compléter » avec les éléments précis à confirmer. "
        "Ne multiplie pas les champs entre crochets dans le corps du document. "
        "Pour les sujets juridiques, administratifs ou financiers, n’affirme une règle, une sanction, "
        "un pouvoir ou un montant que si son fondement ou sa source est fourni. "
        "Réponds directement par le document, sans commentaire préalable ni explication de ta méthode.\\n\\n"
        f"Type de document : {payload.document_type}\\n"
        f"Sujet : {payload.subject}\\n"
        f"Ton souhaité : {payload.tone}\\n"
        f"Informations et consignes fournies : {payload.instructions or 'Aucune information complémentaire.'}"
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
async def transcribe_audio(file: UploadFile = File(...), current_user=Depends(require_user)):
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
import base64
import re
from fastapi.responses import StreamingResponse

class ExportRequest(BaseModel):
    text: str = Field(min_length=1, max_length=100000)
    filename: str = Field(default="document-docu-ia", max_length=100)
    signature: str = Field(default="", max_length=60)
    show_signature: bool = True
    brand_image: Optional[str] = Field(default="", max_length=1500000)

def _brand_image_bytes(data_url: str) -> Optional[bytes]:
    if not data_url:
        return None
    match = re.fullmatch(r"data:image/(png|jpeg|webp);base64,([A-Za-z0-9+/=]+)", data_url)
    if not match:
        raise HTTPException(status_code=400, detail="Image invalide. Utilisez PNG, JPG ou WebP.")
    try:
        raw = base64.b64decode(match.group(2), validate=True)
        if len(raw) > 1024 * 1024:
            raise HTTPException(status_code=413, detail="L’image dépasse la limite de 1 Mo.")
        from PIL import Image
        image = Image.open(BytesIO(raw))
        image.load()
        if image.width > 3000 or image.height > 3000:
            raise HTTPException(status_code=400, detail="L’image est trop grande en dimensions.")
        output = BytesIO()
        image.convert("RGBA").save(output, format="PNG")
        return output.getvalue()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="Impossible de lire cette image. Essayez un fichier PNG ou JPG.")

def _safe_filename(name: str):
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "-", name).strip("-_")
    return (cleaned or "document-docu-ia")[:80]

def _markdown_parts(line: str):
    return re.split(r"(\*\*.*?\*\*)", line)

def _clean_inline(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = text.replace("**", "").replace("__", "")
    return text.strip()

def _page_number(paragraph):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    run = paragraph.add_run()
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    run._r.addnext(field)

@app.post("/api/export/docx")
async def export_docx(payload: ExportRequest, current_user=Depends(require_user)):
    try:
        from docx import Document
        from docx.shared import Pt, Inches, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.enum.section import WD_SECTION
        from docx.shared import Inches as DocxInches
        doc = Document()
        section = doc.sections[0]
        section.top_margin = Inches(0.85)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.9)
        section.right_margin = Inches(0.9)
        normal = doc.styles["Normal"]
        normal.font.name = "Arial"
        normal.font.size = Pt(10.5)
        normal.font.color.rgb = RGBColor(38, 48, 65)
        normal.paragraph_format.space_after = Pt(7)
        normal.paragraph_format.line_spacing = 1.15
        for style_name, size in [("Title", 19), ("Heading 1", 15), ("Heading 2", 12)]:
            st = doc.styles[style_name]
            st.font.name = "Arial"
            st.font.size = Pt(size)
            st.font.bold = True
            st.font.color.rgb = RGBColor(79, 63, 126)
        image_bytes = _brand_image_bytes(payload.brand_image)
        if image_bytes:
            logo_p = section.header.paragraphs[0]
            logo_p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            logo_p.add_run().add_picture(BytesIO(image_bytes), width=Inches(0.85))
            header = section.header.add_paragraph()
        else:
            header = section.header.paragraphs[0]
        header.text = "DOCU’IA  |  STUDIO DOCUMENTAIRE"
        header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        for run in header.runs:
            run.font.name = "Arial"
            run.font.size = Pt(8)
            run.font.color.rgb = RGBColor(125, 133, 150)
        footer = section.footer.paragraphs[0]
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        footer_text = "Document préparé avec DOCU’IA"
        if payload.show_signature and payload.signature.strip():
            footer_text += "  •  " + payload.signature.strip()
        footer_text += "  •  Page "
        fr = footer.add_run(footer_text)
        fr.font.size = Pt(8)
        fr.font.color.rgb = RGBColor(125, 133, 150)
        _page_number(footer)
        first_heading = True
        for raw in payload.text.splitlines():
            line = raw.strip()
            if not line:
                continue
            if line in {"---", "***"}:
                continue
            heading = re.match(r"^(#{1,3})\s+(.*)$", line)
            bullet = re.match(r"^[-*]\s+(.*)$", line)
            numbered = re.match(r"^\d+[.)]\s+(.*)$", line)
            if heading:
                level = min(len(heading.group(1)), 2)
                clean = _clean_inline(heading.group(2))
                p = doc.add_paragraph(style="Title" if first_heading and level == 1 else f"Heading {level}")
                p.add_run(clean)
                first_heading = False
                continue
            if bullet:
                p = doc.add_paragraph(style="List Bullet")
                line = bullet.group(1)
            elif numbered:
                p = doc.add_paragraph(style="List Number")
                line = numbered.group(1)
            else:
                p = doc.add_paragraph()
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
async def export_pdf(payload: ExportRequest, current_user=Depends(require_user)):
    try:
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_CENTER
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable, KeepTogether
        from xml.sax.saxutils import escape
        output = BytesIO()
        styles = getSampleStyleSheet()
        ink = colors.HexColor("#263041")
        violet = colors.HexColor("#594987")
        muted = colors.HexColor("#8791A2")
        styles.add(ParagraphStyle(name="DocMainTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=19, leading=24, textColor=ink, alignment=TA_LEFT, spaceBefore=4, spaceAfter=16))
        styles.add(ParagraphStyle(name="DocSection", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=13, leading=17, textColor=violet, spaceBefore=13, spaceAfter=6, keepWithNext=True))
        styles.add(ParagraphStyle(name="DocSubsection", parent=styles["Heading3"], fontName="Helvetica-Bold", fontSize=11, leading=15, textColor=ink, spaceBefore=9, spaceAfter=4, keepWithNext=True))
        styles.add(ParagraphStyle(name="DocBody", parent=styles["BodyText"], fontName="Helvetica", fontSize=10.5, leading=16, textColor=ink, spaceAfter=7, alignment=TA_LEFT))
        styles.add(ParagraphStyle(name="DocList", parent=styles["BodyText"], fontName="Helvetica", fontSize=10.5, leading=15, textColor=ink, leftIndent=15, firstLineIndent=-9, spaceAfter=4))
        brand_bytes = _brand_image_bytes(payload.brand_image)
        def page_decor(canvas, document):
            canvas.saveState()
            width, height = A4
            if brand_bytes:
                from reportlab.lib.utils import ImageReader
                try:
                    canvas.drawImage(ImageReader(BytesIO(brand_bytes)), 2.1*cm, height-2.0*cm, width=1.2*cm, height=1.0*cm, preserveAspectRatio=True, mask="auto")
                except Exception:
                    pass
            canvas.setStrokeColor(colors.HexColor("#E1E4EB"))
            canvas.setLineWidth(.5)
            canvas.line(2.1*cm, height-1.35*cm, width-2.1*cm, height-1.35*cm)
            canvas.setFont("Helvetica", 8)
            canvas.setFillColor(muted)
            canvas.drawRightString(width-2.1*cm, height-1.05*cm, "DOCU’IA  |  STUDIO DOCUMENTAIRE")
            canvas.line(2.1*cm, 1.35*cm, width-2.1*cm, 1.35*cm)
            canvas.drawString(2.1*cm, .95*cm, "Document préparé avec DOCU’IA")
            if payload.show_signature and payload.signature.strip():
                canvas.drawCentredString(width/2, .95*cm, payload.signature.strip()[:60])
            canvas.drawRightString(width-2.1*cm, .95*cm, f"Page {document.page}")
            canvas.restoreState()
        pdf = SimpleDocTemplate(output, pagesize=A4, rightMargin=2.1*cm, leftMargin=2.1*cm, topMargin=2*cm, bottomMargin=2*cm, title=_safe_filename(payload.filename), author="DOCU’IA")
        story = []
        first_heading = True
        for raw in payload.text.splitlines():
            line = raw.strip()
            if not line:
                story.append(Spacer(1, 4))
                continue
            if line in {"---", "***"}:
                story.append(HRFlowable(width="100%", thickness=.6, color=colors.HexColor("#D8DCE5"), spaceBefore=5, spaceAfter=9))
                continue
            heading = re.match(r"^(#{1,3})\s+(.*)$", line)
            bullet = re.match(r"^[-*]\s+(.*)$", line)
            numbered = re.match(r"^(\d+)[.)]\s+(.*)$", line)
            if heading:
                level = len(heading.group(1))
                clean = escape(_clean_inline(heading.group(2)))
                style = styles["DocMainTitle"] if first_heading and level == 1 else (styles["DocSection"] if level <= 2 else styles["DocSubsection"])
                story.append(Paragraph(clean, style))
                first_heading = False
                continue
            if bullet:
                content = bullet.group(1)
                prefix = "•"
            elif numbered:
                content = numbered.group(2)
                prefix = numbered.group(1) + "."
            else:
                content = line
                prefix = ""
            safe = escape(content)
            safe = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", safe)
            safe = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<i>\1</i>", safe)
            paragraph = (prefix + "　" if prefix else "") + safe
            story.append(Paragraph(paragraph, styles["DocList"] if prefix else styles["DocBody"]))
        pdf.build(story, onFirstPage=page_decor, onLaterPages=page_decor)
        output.seek(0)
        filename = _safe_filename(payload.filename) + ".pdf"
        return StreamingResponse(output, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{filename}"'})
    except ImportError:
        raise HTTPException(status_code=503, detail="L’export PDF n’est pas encore installé sur le serveur.")
