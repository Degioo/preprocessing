"""
run_preprocessing.py
--------------------
Entry point for the preprocessing standalone script.

Usage:
    python run_preprocessing.py [--input INPUT_DIR] [--output OUTPUT_DIR]
    [--barcode-model BARCODE_MODEL] [--crop-model CROP_MODEL]

The script processes all PDFs found recursively under the input directory,
applies deskew, barcode scanning and label cropping, and writes the
resulting images and PDFs to the output directory.
"""

import argparse
import logging
import sys
from pathlib import Path

# Configure logging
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

def parse_args():
    parser = argparse.ArgumentParser(
        description="Preprocessing ricette cannabis: struttura input libera."
    )
    parser.add_argument(
        "--input", "-i",
        default="input",
        help="Cartella di input (default: input/)"
    )
    parser.add_argument(
        "--output", "-o",
        default="output",
        help="Cartella di output (default: output/)"
    )
    parser.add_argument(
        "--barcode-model",
        default="barcode_model.pth",
        help="Path al modello CNN barcode (default: barcode_model.pth)"
    )
    parser.add_argument(
        "--crop-model",
        default="crop_model.pth",
        help="Path al modello CNN crop (default: crop_model.pth)"
    )
    return parser.parse_args()


def main():
    args = parse_args()
    input_dir = Path(args.input)

    logger.info("=" * 60)
    logger.info("  Preprocessing Ricette Cannabis - Modalità Standalone")
    logger.info("=" * 60)
    logger.info(f"  Input:  {input_dir.resolve()}")
    logger.info(f"  Output: {Path(args.output).resolve()}")
    logger.info(f"  Barcode model: {args.barcode_model}")
    logger.info(f"  Crop model: {args.crop_model}")
    logger.info("=" * 60)

    from pipeline_only import run_preprocessing

    saved = run_preprocessing(
        input_dir=input_dir,
        output_dir=args.output,
        barcode_model_path=args.barcode_model,
        crop_model_path=args.crop_model,
    )

    if saved:
        logger.info(f"\n[OK] {len(saved)} immagini elaborate.")
        logger.info(f"     Output images: {Path(args.output) / 'images'}")
    else:
        logger.warning("\n[!] Nessuna immagine prodotta. Controlla la cartella input.")

if __name__ == "__main__":
    main()
