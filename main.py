import os
import sys

# --- CONFIGURAZIONE AMBIENTE (DA METTERE IN CIMA A TUTTO) ---
os.environ['FLAGS_use_onednn'] = '0'
os.environ['KMP_DUPLICATE_LIB_OK'] = 'True'
os.environ['PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK'] = 'True'

import fitz  # PyMuPDF
import cv2
import numpy as np
import pandas as pd
from paddleocr import PaddleOCR
from openpyxl.utils import get_column_letter
import warnings

# Silenziamo i warning
warnings.filterwarnings("ignore", category=DeprecationWarning)
# -----------------------------------------------------------

# =========================================
# INIZIALIZZAZIONE INTELLIGENZA ARTIFICIALE
# =========================================
print("Caricamento della IA in corso... (Versione Stabile 2.6.2)")

# Con la versione 2.6.2 usiamo i parametri classici
ocr_ai = PaddleOCR(
    use_angle_cls=True,  # Ora possiamo riattivarlo se serve
    lang='it',
    show_log=False
)
print("AI caricata con successo!\n")


# ... (Le tue funzioni e_un_fronte, raddrizza_immagine, ecc. rimangono uguali) ...

def correggi_orientamento_con_ai(gray_img):
    """Versione compatibile con Paddle 2.6.2"""
    img_corretta = gray_img.copy()

    # Analisi assi
    _, thresh = cv2.threshold(img_corretta, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    if np.var(np.sum(thresh, axis=0)) > np.var(np.sum(thresh, axis=1)):
        img_corretta = cv2.rotate(img_corretta, cv2.ROTATE_90_CLOCKWISE)

    h, w = img_corretta.shape
    crop_centro = img_corretta[int(h * 0.3):int(h * 0.8), int(w * 0.1):int(w * 0.9)]
    crop_rgb = cv2.cvtColor(crop_centro, cv2.COLOR_GRAY2RGB)
    crop_180_rgb = cv2.rotate(crop_rgb, cv2.ROTATE_180)

    # In 2.6.2 'cls' è supportato correttamente
    res_0 = ocr_ai.ocr(crop_rgb, cls=False)
    res_180 = ocr_ai.ocr(crop_180_rgb, cls=False)

    def calcola_punti(risultato):
        if not risultato or not risultato[0]: return 0.0
        return sum(linea[1][1] * len(linea[1][0]) for linea in risultato[0])

    punti_0 = calcola_punti(res_0)
    punti_180 = calcola_punti(res_180)

    if max(punti_0, punti_180) < 5.0:
        return img_corretta, False

    if punti_180 > punti_0:
        img_corretta = cv2.rotate(img_corretta, cv2.ROTATE_180)

    return img_corretta, True

def raddrizza_immagine(image):
    """Corregge inclinazioni lievi dello scanner."""
    _, thresh = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    coords = np.column_stack(np.where(thresh > 0))
    if len(coords) == 0: return image
    angle = cv2.minAreaRect(coords)[-1]
    angle = -(90 - angle) if angle > 45 else -angle
    if abs(angle) > 15: return image

    (h, w) = image.shape[:2]
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    cos, sin = np.abs(M[0, 0]), np.abs(M[0, 1])
    nW, nH = int((h * sin) + (w * cos)), int((h * cos) + (w * sin))
    M[0, 2] += (nW / 2) - center[0]
    M[1, 2] += (nH / 2) - center[1]
    return cv2.warpAffine(image, M, (nW, nH), flags=cv2.INTER_CUBIC, borderValue=(255, 255, 255))


# ==================================
# GESTIONE DATABASE E SALVATAGGIO
# ==================================

def inizializza_database(percorso_file):
    """Carica CSV/Excel e aggiunge colonne con prefisso OCR."""
    ext = os.path.splitext(percorso_file)[1].lower()
    try:
        if ext == '.csv':
            with open(percorso_file, 'r', encoding='utf-8') as f:
                line = f.readline()
                sep = ';' if ';' in line else ','
            df = pd.read_csv(percorso_file, sep=sep)
        else:
            df = pd.read_excel(percorso_file)
    except Exception as e:
        print(f"Errore caricamento dati: {e}")
        return pd.DataFrame()

    campi = [
        "nome_cognome_assistito", "barcode", "codice_fiscale", "codice_esenzione",
        "codice_atc", "prescrizione", "metodo_estrattivo_oli", "forma_farmaceutica",
        "data_emissione", "timbro", "firma", "data_preparazione", "avvertenze",
        "data_scadenza", "dottore", "assistito", "sost", "on", "rec", "iva",
        "tot", "THC", "nome_farmacia", "URL_File"
    ]

    for c in campi:
        col_name = f"OCR_{c}"
        if col_name not in df.columns:
            df[col_name] = False if c in ["timbro", "firma"] else ""
    return df


def salva_risultato_finale(df, percorso_output):
    """Salva in Excel con foglio Tabella1 e colonne formattate."""
    try:
        with pd.ExcelWriter(percorso_output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Tabella1')
            ws = writer.sheets['Tabella1']
            for i, col in enumerate(df.columns):
                ws.column_dimensions[get_column_letter(i + 1)].width = max(len(str(col)) + 4, 20)
        print(f"\n[OK] Database salvato: {percorso_output}")
    except Exception as e:
        print(f"Errore salvataggio Excel: {e}")


# ==================================
# ELABORAZIONE PDF
# ==================================

def processa_pdf(pdf_path, output_folder, nome_base):
    doc = fitz.open(pdf_path)
    count = 1
    for i in range(len(doc)):
        pix = doc[i].get_pixmap(matrix=fitz.Matrix(300 / 72, 300 / 72))
        img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
        gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY) if pix.n >= 3 else img

        is_fronte, _ = e_un_fronte(gray)
        if not is_fronte: continue

        img_orientata, ok = correggi_orientamento_con_ai(gray)
        if not ok: continue

        final = raddrizza_immagine(img_orientata)
        nome_img = f"{nome_base}_fronte_{count}.png"
        cv2.imwrite(os.path.join(output_folder, nome_img), final)
        print(f"  + Salvata pagina {i + 1} come {nome_img}")
        count += 1
    doc.close()


def elabora_tutto(cartella_in, cartella_out, file_dati):
    df = inizializza_database(file_dati)
    if not os.path.exists(cartella_out): os.makedirs(cartella_out)

    files = [f for f in os.listdir(cartella_in) if f.lower().endswith('.pdf')]
    print(f"Trovati {len(files)} PDF da elaborare.\n")

    for f in files:
        print(f"In elaborazione: {f}")
        processa_pdf(os.path.join(cartella_in, f), cartella_out, os.path.splitext(f)[0])

    salva_risultato_finale(df, os.path.join(cartella_out, "Risultato_Preprocessing.xlsx"))


# ==================================
# CONFIGURAZIONE PERCORSI
# ==================================
PERCORSO_PDF = r"C:\Users\loren\Desktop\Uni\Insubria\ATS\Cannabis\test preprocessing\03_MARZO"
PERCORSO_OUT = r"C:\Users\loren\Desktop\Uni\Insubria\ATS\Cannabis\test preprocessing\03_MARZO_DIVISE"
PERCORSO_DATI = r"C:\Users\loren\Desktop\Uni\Insubria\ATS\Cannabis\test preprocessing\mar_2025.xlsx"

if __name__ == "__main__":
    elabora_tutto(PERCORSO_PDF, PERCORSO_OUT, PERCORSO_DATI)