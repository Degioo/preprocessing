"""
run_preprocessing.py
--------------------
Entry point da riga di comando per il modulo di preprocessing standalone.

La cartella --input può avere QUALSIASI struttura e qualsiasi nome di file:
  - Tutti i PDF trovati ricorsivamente vengono processati.
  - Il primo file .xlsx/.xls trovato viene usato come Excel di riferimento.

Uso:
    python run_preprocessing.py
    python run_preprocessing.py --input mia_cartella_input --output output
    python run_preprocessing.py --input input --excel percorso/specifico.xlsx

Output:
    - output/images/      -> PNG deskewati + label crop
    - output/final_pdfs/  -> PDF ricostruiti
    - output/excel/       -> <barcode>.xlsx per ogni ricetta + master.xlsx
"""

import argparse
import logging
import sys
from pathlib import Path
from typing import Optional

# Configura logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

output_log_dir = Path("output")
output_log_dir.mkdir(parents=True, exist_ok=True)
file_handler = logging.FileHandler(
    output_log_dir / "preprocessing_log.txt", mode="a", encoding="utf-8"
)
file_handler.setFormatter(
    logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
)
logging.getLogger().addHandler(file_handler)

logger = logging.getLogger("run_preprocessing")


def find_excel_in_dir(folder: Path) -> Optional[Path]:
    """Cerca ricorsivamente il primo .xlsx/.xls nella cartella (qualsiasi nome)."""
    for ext in ("*.xlsx", "*.xls"):
        found = sorted(folder.rglob(ext))
        if found:
            return found[0]
    return None


def parse_args():
    parser = argparse.ArgumentParser(
        description="Preprocessing ricette cannabis: struttura input libera."
    )
    parser.add_argument(
        "--input", "-i",
        default="input",
        help="Cartella di input (qualsiasi struttura/nomi, default: input/)",
    )
    parser.add_argument(
        "--output", "-o",
        default="output",
        help="Cartella di output (default: output/)",
    )
    parser.add_argument(
        "--excel", "-e",
        default=None,
        help="Path esplicito al file Excel. Se omesso, viene trovato automaticamente.",
    )
    parser.add_argument(
        "--barcode-model",
        default="barcode_model.pth",
        help="Path al modello CNN barcode (default: barcode_model.pth)",
    )
    parser.add_argument(
        "--crop-model",
        default="crop_model.pth",
        help="Path al modello CNN crop (default: crop_model.pth)",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    input_dir = Path(args.input)

    # Auto-rilevamento Excel
    if args.excel:
        excel_path = Path(args.excel)
    else:
        excel_path = find_excel_in_dir(input_dir)
        if excel_path:
            logger.info(f"[Auto] Excel trovato: {excel_path}")
        else:
            logger.warning("[!] Nessun file Excel trovato in input. Procedo senza Excel.")

    logger.info("=" * 60)
    logger.info("  Preprocessing Ricette Cannabis - Modalità Standalone")
    logger.info("=" * 60)
    logger.info(f"  Input:         {input_dir.resolve()}")
    logger.info(f"  Output:        {Path(args.output).resolve()}")
    logger.info(f"  Excel input:   {excel_path.resolve() if excel_path else 'nessuno'}")
    logger.info(f"  Barcode model: {args.barcode_model}")
    logger.info(f"  Crop model:    {args.crop_model}")
    logger.info("=" * 60)

    from pipeline_only import run_preprocessing

    saved = run_preprocessing(
        input_dir=input_dir,
        output_dir=args.output,
        barcode_model_path=args.barcode_model,
        crop_model_path=args.crop_model,
        excel_path=excel_path,
    )

    if saved:
        logger.info(f"\n[OK] {len(saved)} immagini elaborate.")
        logger.info(f"     Excel in: {Path(args.output) / 'excel'}")
    else:
        logger.warning("\n[!] Nessuna immagine prodotta. Controlla la cartella input.")


if __name__ == "__main__":
    main()
