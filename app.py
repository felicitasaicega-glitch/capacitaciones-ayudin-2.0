import streamlit as st
import pandas as pd
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from PIL import Image, ImageDraw
import re, zipfile, io, base64
from pathlib import Path

TEMPLATE_PATH  = Path(__file__).parent / "assets" / "template.png"
LOGO_PATH      = Path(__file__).parent / "assets" / "logo.png"
IMG_W, IMG_H   = 700, 1008
PAGE_W, PAGE_H = A4
sx = PAGE_W / IMG_W
sy = PAGE_H / IMG_H

TEAL   = "#2B9F83"
NAVY   = "#17375E"
TEAL_L = "#E8F7F4"

def px_to_pt(x, y):
    return x * sx, PAGE_H - y * sy

def img_to_b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()

@st.cache_resource
def get_clean_template():
    img  = Image.open(TEMPLATE_PATH).convert("RGBA")
    draw = ImageDraw.Draw(img)
    bg   = (242, 242, 242, 255)
    draw.rectangle([98,  407, 168, 428], fill=bg)
    draw.rectangle([477, 406, 549, 422], fill=bg)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf.getvalue()

def sanitize(name):
    return re.sub(r'[<>:"/\\|?*]', '', name)

def generate_pdf(nombre, dni, fecha_fin, template_bytes):
    date_part = fecha_fin.split(" ")[0]
    dd, mm, yyyy = date_part.split("/")
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.drawImage(ImageReader(io.BytesIO(template_bytes)), 0, 0, width=PAGE_W, height=PAGE_H)
    c.setFillColorRGB(0, 0, 0)
    c.setFont("Helvetica-Bold", 9)
    c.drawCentredString(*px_to_pt(549, 48), dd)
    c.drawCentredString(*px_to_pt(591, 48), mm)
    c.drawCentredString(*px_to_pt(631, 48), yyyy)
    c.setFont("Helvetica", 9)
    c.drawString(*px_to_pt(93, 419), nombre)
    c.drawString(*px_to_pt(477, 419), dni)
    c.save()
    buf.seek(0)
    return buf.getvalue()

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Registro de Capacitaciones · Grupo Ayudín",
    page_icon="📋",
    layout="centered"
)

# ── Password gate ─────────────────────────────────────────────────────────────
PASSWORD = "ayudin2025"

if "autenticado" not in st.session_state:
    st.session_state.autenticado = False

if not st.session_state.autenticado:
    st.markdown(f"""
    <style>
      html, body, [data-testid="stAppViewContainer"] {{ background: #F5F7FA; }}
      #MainMenu, footer, header {{ visibility: hidden; }}
      .login-box {{
          max-width: 360px; margin: 80px auto; background: white;
          border-radius: 12px; padding: 40px 36px;
          box-shadow: 0 4px 24px rgba(0,0,0,0.08);
          border-top: 4px solid {TEAL};
      }}
      .login-title {{ color: {NAVY}; font-size: 20px; font-weight: 700; margin-bottom: 4px; }}
      .login-sub {{ color: #718096; font-size: 13px; margin-bottom: 24px; }}
    </style>
    <div class="login-box">
      <div class="login-title">Grupo Ayudín</div>
      <div class="login-sub">Registro de Capacitaciones — acceso restringido</div>
    </div>
    """, unsafe_allow_html=True)
    pwd = st.text_input("Contraseña", type="password", label_visibility="collapsed",
                        placeholder="Ingresá la contraseña")
    if st.button("Ingresar", type="primary"):
        if pwd == PASSWORD:
            st.session_state.autenticado = True
            st.rerun()
        else:
            st.error("Contraseña incorrecta")
    st.stop()

st.markdown(f"""
<style>
  html, body, [data-testid="stAppViewContainer"] {{ background: #F5F7FA; }}
  [data-testid="stAppViewContainer"] > .main {{ padding-top: 0 !important; }}
  #MainMenu, footer, header {{ visibility: hidden; }}
  .ayudin-header {{
      background: {NAVY}; padding: 18px 36px;
      display: flex; align-items: center; justify-content: space-between;
      border-radius: 0 0 8px 8px; margin-bottom: 28px;
  }}
  .ayudin-header img {{ height: 52px; background: white; border-radius: 4px; padding: 4px 8px; }}
  .ayudin-header-title {{ color: white; font-size: 18px; font-weight: 600; }}
  .ayudin-header-sub {{ color: rgba(255,255,255,0.65); font-size: 13px; margin-top: 2px; }}
  .stat-card {{
      background: white; border: 1px solid #E2E8F0;
      border-left: 4px solid {TEAL}; border-radius: 8px; padding: 16px 20px; margin-bottom: 16px;
  }}
  .stat-card .label {{ color: #718096; font-size: 12px; text-transform: uppercase; letter-spacing: 0.5px; }}
  .stat-card .value {{ color: {NAVY}; font-size: 32px; font-weight: 700; line-height: 1.1; }}
  [data-testid="stFileUploader"] {{ background: white; border: 2px dashed #CBD5E0; border-radius: 10px; padding: 8px; }}
  [data-testid="stFileUploader"]:hover {{ border-color: {TEAL}; }}
  div.stButton > button[kind="primary"] {{
      background: {TEAL} !important; border: none !important; color: white !important;
      font-weight: 600 !important; border-radius: 6px !important; font-size: 15px !important; width: 100%;
  }}
  [data-testid="stDownloadButton"] button {{
      background: {NAVY} !important; border: none !important; color: white !important;
      font-weight: 600 !important; border-radius: 6px !important; font-size: 15px !important; width: 100%;
  }}
  .step {{ display: flex; align-items: center; gap: 10px; margin-bottom: 8px; }}
  .step-num {{
      background: {TEAL}; color: white; width: 24px; height: 24px;
      border-radius: 50%; display: inline-flex; align-items: center;
      justify-content: center; font-size: 12px; font-weight: 700; flex-shrink: 0;
  }}
  .step-text {{ color: #4A5568; font-size: 14px; }}
  .info-box {{
      background: {TEAL_L}; border-left: 4px solid {TEAL}; border-radius: 6px;
      padding: 12px 16px; color: #2D6A56; font-size: 13px; margin-top: 8px;
  }}
</style>
""", unsafe_allow_html=True)

logo_b64 = img_to_b64(LOGO_PATH)
st.markdown(f"""
<div class="ayudin-header">
  <img src="data:image/png;base64,{logo_b64}" />
  <div>
    <div class="ayudin-header-title">Registro de Capacitaciones</div>
    <div class="ayudin-header-sub">Grupo Ayudín Argentina S.A</div>
  </div>
</div>
""", unsafe_allow_html=True)

st.markdown("""
<div class="step"><span class="step-num">1</span><span class="step-text">Exportá el reporte del curso desde la plataforma en formato <strong>Excel (.xlsx)</strong></span></div>
<div class="step"><span class="step-num">2</span><span class="step-text">Subí el archivo usando el botón de abajo</span></div>
<div class="step"><span class="step-num">3</span><span class="step-text">Descargá el ZIP con los certificados PDF de todos los <strong>Aprobados</strong></span></div>
""", unsafe_allow_html=True)

st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

uploaded = st.file_uploader("Subir Excel", type=["xlsx"], label_visibility="collapsed")

if uploaded:
    try:
        df       = pd.read_excel(uploaded, header=0, dtype={"Usuario": str})
        approved = df[df.iloc[:, 6] == "Aprobado"].copy()

        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"""<div class="stat-card">
              <div class="label">Total en el reporte</div>
              <div class="value">{len(df)}</div>
            </div>""", unsafe_allow_html=True)
        with col2:
            st.markdown(f"""<div class="stat-card">
              <div class="label">Aprobados ✓</div>
              <div class="value">{len(approved)}</div>
            </div>""", unsafe_allow_html=True)

        with st.expander(f"Ver listado de aprobados ({len(approved)})"):
            display_df = approved.iloc[:, [0, 1, 3]].copy()
            display_df.columns = ["Usuario", "Nombre y Apellido", "Fecha fin"]
            st.dataframe(display_df, use_container_width=True, hide_index=True)

        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

        if st.button(f"⬇️  Generar {len(approved)} certificados PDF", type="primary"):
            template_bytes = get_clean_template()
            zip_buf        = io.BytesIO()
            progress       = st.progress(0, text="Generando certificados...")

            with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
                for i, (_, row) in enumerate(approved.iterrows()):
                    usuario   = str(row.iloc[0])
                    nombre    = str(row.iloc[1])
                    fecha_fin = str(row.iloc[3])
                    dni       = usuario[2:-1]
                    pdf_bytes = generate_pdf(nombre, dni, fecha_fin, template_bytes)
                    filename  = f"Seguridad e higiene | 12 reglas de oro - {sanitize(usuario)}.pdf"
                    zf.writestr(filename, pdf_bytes)
                    progress.progress((i + 1) / len(approved),
                                      text=f"Generando certificados... {i+1}/{len(approved)}")

            progress.empty()
            zip_buf.seek(0)
            st.markdown(f"""<div class="info-box">
              ✅ <strong>{len(approved)} certificados generados</strong> correctamente.
            </div>""", unsafe_allow_html=True)
            st.download_button(
                label=f"📦  Descargar {len(approved)} PDFs (.zip)",
                data=zip_buf,
                file_name="Certificados_Seguridad_Informatica.zip",
                mime="application/zip"
            )

    except Exception as e:
        st.error(f"Error al procesar el archivo: {e}")

st.markdown("""
<div style="margin-top:48px; text-align:center; color:#A0AEC0; font-size:12px;
            border-top:1px solid #E2E8F0; padding-top:16px;">
  Grupo Ayudín Argentina S.A &nbsp;·&nbsp; Higiene y Seguridad en el Trabajo
</div>
""", unsafe_allow_html=True)
