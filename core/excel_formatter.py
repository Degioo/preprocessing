"""
excel_formatter.py
------------------
Gestisce il caricamento del file Excel esistente, l'aggiunta delle colonne
mancanti e il salvataggio di file Excel singoli formattati per ogni ricetta.
"""

import logging
import re
from pathlib import Path
from typing import Union, Optional
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

logger = logging.getLogger("ExcelFormatter")

# Colonne da garantire nel file Excel (aggiunte se mancanti)
REQUIRED_COLUMNS = [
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

# Colonne booleane (timbro/firma)
BOOL_COLUMNS = {"timbro_medico", "firma_medico"}

# Colonne numeriche (prezzi)
NUMERIC_COLUMNS = {
    "etichetta_prezzo_sost", "etichetta_prezzo_on", "etichetta_prezzo_rec",
    "etichetta_prezzo_iva", "etichetta_prezzo_tot", "totale_prescrizione",
}


def _normalize_barcode(value: str) -> str:
    """Rimuove spazi e caratteri speciali per confronto barcode."""
    if not value:
        return ""
    return re.sub(r"[^0-9A-Za-z]", "", str(value)).strip()


class ExcelFormatter:
    """
    Gestisce il file Excel di input: carica, aggiunge colonne mancanti,
    permette la ricerca per barcode e il salvataggio di file singoli.
    """

    def __init__(self, excel_path: Union[str, Path]):
        self.excel_path = Path(excel_path)
        self.df: pd.DataFrame = pd.DataFrame()
        self._load()

    # ------------------------------------------------------------------
    # Caricamento e preparazione
    # ------------------------------------------------------------------

    def _load(self):
        """Carica l'Excel e aggiunge le colonne mancanti."""
        if self.excel_path.exists():
            try:
                self.df = pd.read_excel(self.excel_path, dtype=str)
                logger.info(f"[+] Excel caricato: {self.excel_path.name} ({len(self.df)} righe)")
            except Exception as e:
                logger.error(f"[!] Errore lettura Excel: {e}")
                self.df = pd.DataFrame()
        else:
            logger.warning(f"[!] File Excel non trovato: {self.excel_path}. Creato DataFrame vuoto.")
            self.df = pd.DataFrame()

        self._ensure_columns()

    def _ensure_columns(self):
        """Aggiunge le colonne richieste se non presenti."""
        added = []
        for col in REQUIRED_COLUMNS:
            if col not in self.df.columns:
                if col in BOOL_COLUMNS:
                    self.df[col] = False
                elif col in NUMERIC_COLUMNS:
                    self.df[col] = None
                else:
                    self.df[col] = ""
                added.append(col)
        if added:
            logger.info(f"[+] Colonne aggiunte: {added}")

    # ------------------------------------------------------------------
    # Ricerca per barcode
    # ------------------------------------------------------------------

    def get_row_by_barcode(self, barcode: str) -> Optional[dict]:
        """
        Cerca la riga corrispondente al barcode nell'Excel.
        Ritorna un dict con i dati della riga, oppure None se non trovata.
        """
        if self.df.empty or "barcode" not in self.df.columns:
            return None

        norm_target = _normalize_barcode(barcode)
        for idx, row in self.df.iterrows():
            if _normalize_barcode(str(row.get("barcode", ""))) == norm_target:
                return dict(row)
        return None

    def get_or_create_row(self, barcode: str) -> dict:
        """
        Ritorna la riga per il barcode se esiste, altrimenti crea una riga
        vuota con il barcode già compilato.
        """
        row = self.get_row_by_barcode(barcode)
        if row is None:
            row = {col: False if col in BOOL_COLUMNS else "" for col in REQUIRED_COLUMNS}
            row["barcode"] = barcode
            logger.info(f"    [i] Barcode {barcode} non trovato nell'Excel. Riga vuota creata.")
        return row

    def update_row_field(self, barcode: str, field: str, value):
        """Aggiorna un campo specifico per la riga corrispondente al barcode."""
        if "barcode" not in self.df.columns:
            return
        norm_target = _normalize_barcode(barcode)
        mask = self.df["barcode"].apply(lambda x: _normalize_barcode(str(x)) == norm_target)
        if mask.any():
            self.df.loc[mask, field] = value
        else:
            # Riga non esiste: aggiungi
            new_row = {col: False if col in BOOL_COLUMNS else "" for col in self.df.columns}
            new_row["barcode"] = barcode
            new_row[field] = value
            self.df = pd.concat([self.df, pd.DataFrame([new_row])], ignore_index=True)

    # ------------------------------------------------------------------
    # Salvataggio
    # ------------------------------------------------------------------

    def save_master(self, output_path: Union[str, Path]):
        """Salva l'Excel master completo con formattazione."""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with pd.ExcelWriter(str(output_path), engine="openpyxl") as writer:
                self.df.to_excel(writer, index=False, sheet_name="Ricette")
                _format_worksheet(writer.sheets["Ricette"], self.df)
            logger.info(f"[+] Excel master salvato: {output_path}")
        except Exception as e:
            logger.error(f"[!] Errore salvataggio master: {e}")

    def save_single_recipe(self, row_data: dict, output_path: Union[str, Path], pdf_link: str = ""):
        """
        Salva un file Excel singolo formattato per una singola ricetta.
        
        Args:
            row_data: dict con le colonne della ricetta.
            output_path: Path completo del file .xlsx da creare.
            pdf_link: Path del PDF finale associato, scritto nella colonna LINK.
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Garantisci tutte le colonne nell'ordine corretto
        ordered_row = {}
        all_cols = list(row_data.keys())
        # Prima le colonne preesistenti non required, poi le required
        required_set = set(REQUIRED_COLUMNS)
        extra_cols = [c for c in all_cols if c not in required_set]
        final_cols = extra_cols + REQUIRED_COLUMNS

        for col in final_cols:
            ordered_row[col] = row_data.get(col, False if col in BOOL_COLUMNS else "")

        if pdf_link:
            ordered_row["LINK"] = pdf_link

        df_single = pd.DataFrame([ordered_row])

        try:
            with pd.ExcelWriter(str(output_path), engine="openpyxl") as writer:
                df_single.to_excel(writer, index=False, sheet_name="Ricetta")
                _format_worksheet(writer.sheets["Ricetta"], df_single)
            logger.info(f"    [+] Excel singolo salvato: {output_path.name}")
        except Exception as e:
            logger.error(f"    [!] Errore salvataggio Excel singolo: {e}")


# ------------------------------------------------------------------
# Helpers di formattazione openpyxl
# ------------------------------------------------------------------

def _format_worksheet(ws, df: pd.DataFrame):
    """Applica formattazione base al foglio Excel."""
    header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=10, name="Calibri")
    data_font = Font(size=10, name="Calibri")
    center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left_align = Alignment(horizontal="left", vertical="center", wrap_text=True)
    thin_border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )

    # Header row
    for cell in ws[1]:
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        cell.border = thin_border

    # Righe dati
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.font = data_font
            cell.alignment = left_align
            cell.border = thin_border

    # Larghezza colonne automatica
    for i, col_name in enumerate(df.columns, start=1):
        col_letter = get_column_letter(i)
        max_len = max(len(str(col_name)), 12)
        ws.column_dimensions[col_letter].width = min(max_len + 4, 40)

    # Altezza header
    ws.row_dimensions[1].height = 28
    # Freeze header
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
