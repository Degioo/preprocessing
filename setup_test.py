"""
setup_test.py
-------------
Script one-shot per creare la struttura di test:
  - input/pdfs/         (cartella dove mettere i PDF da elaborare)
  - input/ricette.xlsx  (file Excel template con tutte le colonne richieste)

Uso:
    python setup_test.py

Dopo averlo eseguito:
  1. Copia i tuoi PDF in  input/pdfs/
  2. Se hai già un Excel, sostituisci input/ricette.xlsx con il tuo file
  3. Lancia:  python run_preprocessing.py
"""

import sys
from pathlib import Path
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

BASE_DIR = Path(__file__).parent

# Colonne che l'Excel di ATS potrebbe già avere (colonne "base" di sistema)
EXISTING_COLUMNS_EXAMPLE = [
    "id_ricetta",
    "data_ricezione",
    "operatore",
    "note_interne",
]

# Colonne da aggiungere (richieste dal task)
NEW_COLUMNS = [
    "cognome_nome_assistito",
    "barcode",
    "codice_fiscale",
    "codice_esenzione",
    "codice_atc",
    "testo_prescrizione",
    "metodo_estrattivo_olio",
    "forma_farmaceutica",
    "data_etichetta_preparazione",
    "data_prescrizione",
    "data_invio",
    "timbro_medico",
    "firma_medico",
    "etichetta_avvertenze",
    "etichetta_data_scadenza",
    "etichetta_nome_cognome_medico",
    "etichetta_nome_cognome_paziente",
    "etichetta_prezzo_sost",
    "etichetta_prezzo_on",
    "etichetta_prezzo_rec",
    "etichetta_prezzo_iva",
    "etichetta_prezzo_tot",
    "totale_prescrizione",
    "etichetta_THC",
    "nome_farmacia",
    "LINK",
    "Difformità",
]

BOOL_COLS = {"timbro_medico", "firma_medico"}
NUMERIC_COLS = {
    "etichetta_prezzo_sost", "etichetta_prezzo_on", "etichetta_prezzo_rec",
    "etichetta_prezzo_iva", "etichetta_prezzo_tot", "totale_prescrizione",
}

ALL_COLUMNS = EXISTING_COLUMNS_EXAMPLE + NEW_COLUMNS


def create_input_structure():
    input_dir = BASE_DIR / "input"
    input_dir.mkdir(parents=True, exist_ok=True)
    print(f"[OK] Cartella input creata: {input_dir}")

    excel_path = BASE_DIR / "input" / "ricette.xlsx"
    if excel_path.exists():
        print(f"[i]  Excel già esistente: {excel_path}  (non sovrascritto)")
        return

    # Crea template Excel con 3 righe di esempio (vuote)
    rows = []
    for ridx in range(1, 4):
        row = {}
        for col in ALL_COLUMNS:
            if col in BOOL_COLS:
                row[col] = False
            elif col in NUMERIC_COLS:
                row[col] = None
            elif col == "id_ricetta":
                row[col] = f"RIC_{ridx:04d}"
            else:
                row[col] = ""
        rows.append(row)

    df = pd.DataFrame(rows, columns=ALL_COLUMNS)

    with pd.ExcelWriter(str(excel_path), engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Ricette")
        ws = writer.sheets["Ricette"]
        _format_header(ws, df)

    print(f"[OK] Excel template creato:  {excel_path}")
    print(f"     Colonne: {len(ALL_COLUMNS)}")
    print(f"     (Il file Excel non verrà sovrascritto se già esiste)")


def _format_header(ws, df):
    header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=10, name="Calibri")
    thin_border = Border(
        left=Side(style="thin"), right=Side(style="thin"),
        top=Side(style="thin"), bottom=Side(style="thin"),
    )
    center = Alignment(horizontal="center", vertical="center", wrap_text=True)

    # Colonne "nuove" in azzurro
    new_fill = PatternFill(start_color="D6E4F0", end_color="D6E4F0", fill_type="solid")
    new_font = Font(bold=True, color="1F4E79", size=10, name="Calibri")

    for i, col in enumerate(df.columns, start=1):
        cell = ws.cell(row=1, column=i)
        if col in NEW_COLUMNS:
            cell.fill = new_fill
            cell.font = new_font
        else:
            cell.fill = header_fill
            cell.font = header_font
        cell.alignment = center
        cell.border = thin_border
        ws.column_dimensions[get_column_letter(i)].width = min(len(col) + 4, 38)

    ws.row_dimensions[1].height = 32
    ws.freeze_panes = "A2"

    # Crea Tabella Excel denominata Tabella_r
    n_rows = ws.max_row
    n_cols = ws.max_column
    table_ref = f"A1:{get_column_letter(n_cols)}{n_rows}"
    tabla = Table(displayName="Tabella_r", ref=table_ref)
    tabla.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium9",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )
    ws.add_table(tabla)


def main():
    print("=" * 55)
    print("  Setup Test - Preprocessing Ricette Cannabis")
    print("=" * 55)

    create_input_structure()

    print()
    print("=" * 55)
    print("  Struttura creata:")
    print(f"    input/                <- Metti qui PDF e/o Excel (qualsiasi struttura)")
    print()
    print("  Prossimo step:")
    print("    python run_preprocessing.py")
    print("="*55)


if __name__ == "__main__":
    main()
