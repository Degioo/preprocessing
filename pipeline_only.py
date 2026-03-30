"""
pipeline_only.py
----------------
Pipeline di solo preprocessing per ricette cannabis.
Esegue: caricamento PDF -> deskew -> barcode scan -> label crop -> salvataggio immagini -> export PDF.
Aggiunge: lookup Excel esistente, aggiunta colonne, salvataggio Excel singolo per ricetta.
Nessuna dipendenza da OCR o LLM.
"""

import os
import time
import logging
import cv2
from pathlib import Path
from typing import Union, Optional

from core.preprocessing import PDFProcessor, ImageEnhancer, BarcodeScanner, LabelCropper
from core.postprocessing import PDFExporter
from core.excel_formatter import ExcelFormatter

logger = logging.getLogger("PreprocessingPipeline")


def run_preprocessing(
    input_dir: Union[str, Path],
    output_dir: Union[str, Path],
    barcode_model_path: str = "barcode_model.pth",
    crop_model_path: str = "crop_model.pth",
    excel_path: Optional[Union[str, Path]] = None,
):
    """
    Esegue il preprocessing su tutti i PDF in `input_dir`.

    Args:
        input_dir:          Cartella contenente i PDF da processare.
        output_dir:         Cartella di output (verrà creata se non esiste).
        barcode_model_path: Path al file .pth del modello barcode CNN.
        crop_model_path:    Path al file .pth del modello crop CNN.
        excel_path:         Path al file Excel esistente da formattare e arricchire.

    Returns:
        Lista dei Path delle immagini PNG salvate.
    """
    start_time = time.time()

    input_dir = Path(input_dir)
    output_dir = Path(output_dir)
    images_dir = output_dir / "images"
    final_pdfs_dir = output_dir / "final_pdfs"
    excel_out_dir = output_dir / "excel"

    for d in [input_dir, images_dir, final_pdfs_dir, excel_out_dir]:
        d.mkdir(parents=True, exist_ok=True)

    # --- Inizializzazione modelli ---
    logger.info("[*] Inizializzazione moduli preprocessing...")

    enhancer = ImageEnhancer()
    barcode_scanner = BarcodeScanner(model_path=barcode_model_path)
    cropper = LabelCropper(model_path=crop_model_path)
    pdf_exporter = PDFExporter()

    # --- Caricamento Excel ---
    excel_formatter = ExcelFormatter(excel_path)
    logger.info(f"[*] Excel caricato da: {Path(excel_path).resolve()}")

    # --- Raccolta PDF ---
    pdf_files = list(input_dir.rglob("*.pdf"))
    if not pdf_files:
        logger.warning(f"[!] Nessun PDF trovato in {input_dir}")
        return []

    logger.info(f"[*] Trovati {len(pdf_files)} PDF da processare.")

    saved_images = []
    total = len(pdf_files)

    for i, pdf_path in enumerate(pdf_files):
        logger.info(f"\n[>>>] ({i+1}/{total}) Elaborazione: {pdf_path.name}")
        try:
            with open(pdf_path, "rb") as f:
                pdf_bytes = f.read()

            pages = PDFProcessor.extract_images(pdf_bytes)
            logger.info(f"      Caricate {len(pages)} pagine.")

            for p_idx, page_img in enumerate(pages):
                page_num = p_idx + 1
                logger.info(f"      --- Pagina {page_num} ---")

                # 1. Deskew
                angle = enhancer.get_deskew_angle(page_img)
                deskewed = enhancer.apply_deskew(page_img, angle)
                logger.info(
                    f"          Angolo deskew: {angle:.2f}°"
                    if angle
                    else "          Deskew: non necessario"
                )

                # 2. Barcode scan
                b_code = barcode_scanner.scan(deskewed)
                barcode_str = b_code if b_code else "undefined"
                logger.info(f"          Barcode: {barcode_str}")

                # 3. Salvataggio immagine deskewata
                img_name = f"{barcode_str}_{pdf_path.stem}_p{page_num}.png"
                img_path = images_dir / img_name
                bgr_deskewed = cv2.cvtColor(deskewed, cv2.COLOR_RGB2BGR)
                cv2.imwrite(str(img_path), bgr_deskewed, [cv2.IMWRITE_PNG_COMPRESSION, 1])
                saved_images.append(img_path)
                logger.info(f"          Immagine salvata: {img_name}")

                # 4. Label crop (ritaglia l'etichetta, salvata a parte)
                cropped = cropper.crop(deskewed)
                crop_name = f"{barcode_str}_{pdf_path.stem}_p{page_num}_label.png"
                crop_path = images_dir / crop_name
                bgr_cropped = cv2.cvtColor(cropped, cv2.COLOR_RGB2BGR)
                cv2.imwrite(str(crop_path), bgr_cropped, [cv2.IMWRITE_PNG_COMPRESSION, 1])
                logger.info(f"          Label crop salvato: {crop_name}")

                # 5. Excel: aggiorna solo il campo LINK nel master in-memory
                if barcode_str != "undefined" and excel_formatter:
                    single_pdf_path = final_pdfs_dir / f"{barcode_str}_{pdf_path.stem}_p{page_num}.pdf"
                    pdf_link = str(single_pdf_path.resolve())
                    excel_formatter.update_row_field(barcode_str, "LINK", pdf_link)
                    logger.info(f"          LINK aggiornato nel master per barcode {barcode_str}")
                else:
                    logger.warning(
                        f"          [!] Barcode non trovato per {pdf_path.name} p{page_num}."
                    )

        except Exception as e:
            logger.error(f"[!] Errore su {pdf_path.name}: {e}", exc_info=True)

    # --- Export PDF batch residui (immagini non ancora convertite) ---
    logger.info("\n[*] Conversione immagini in PDF finali...")
    pdf_exporter.images_to_pdfs(saved_images, final_pdfs_dir)

    # --- Salva Excel master aggiornato ---
    master_path = excel_out_dir / "master.xlsx"
    excel_formatter.save_master(master_path)
    logger.info(f"[+] Excel master salvato: {master_path}")

    total_time = time.time() - start_time
    logger.info(f"\n[DONE] Preprocessing completato in {total_time:.1f}s")
    logger.info(f"       Immagini salvate: {len(saved_images)}")
    logger.info(f"       Output: {output_dir.resolve()}")

    return saved_images
