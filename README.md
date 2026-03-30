# Preprocessing Standalone — Ricette Cannabis

Modulo autonomo per il preprocessing delle ricette cannabis scannerizzate.  
**Non richiede OCR, LLM o connessione a Ollama.**

## Cosa fa

Per ogni PDF in `input/`:
1. **Caricamento pagine** (PDF → immagini numpy)
2. **Deskew** — corregge l'inclinazione della scansione
3. **Barcode scan** — localizza e legge il codice a barre (CNN + pyzbar)
4. **Label crop** — ritaglia l'etichetta del farmaco (CNN)
5. **Salvataggio** immagini PNG deskewate + label crop in `output/images/`
6. **Export PDF** delle immagini deskewate in `output/final_pdfs/`

## Struttura

```
preprocessing/
├── core/
│   ├── preprocessing.py     # PDFProcessor, ImageEnhancer, BarcodeScanner, LabelCropper
│   └── postprocessing.py    # PDFExporter
├── pipeline_only.py         # Logica del loop sui PDF
├── run_preprocessing.py     # Entry point CLI
├── requirements_preprocessing.txt
└── README.md
```

I file `barcode_model.pth` e `crop_model.pth` devono essere **nella stessa cartella da cui si lancia lo script** (oppure passati come argomento).

## Installazione

```bash
pip install -r requirements_preprocessing.txt
```

> **Nota**: Su Windows potrebbe essere necessario installare separatamente `zbar` per pyzbar.
> Scaricare da: https://github.com/NaturalHistoryMuseum/zbar/releases

## Uso

```bash
# Dalla cartella preprocessing/, con modelli nella stessa cartella:
python run_preprocessing.py

# Con path personalizzati:
python run_preprocessing.py --input C:\miei_pdf --output C:\output_preprocessing
python run_preprocessing.py --input input --output output --barcode-model barcode_model.pth --crop-model crop_model.pth
```

## Output

```
output/
├── images/
│   ├── 12345678901234_ricetta_p1.png        # pagina deskewata
│   ├── 12345678901234_ricetta_p1_label.png  # cropped label
│   └── ...
├── final_pdfs/
│   ├── 12345678901234_ricetta_p1.pdf
│   └── ...
└── preprocessing_log.txt
```

## Argomenti CLI

| Argomento | Default | Descrizione |
|---|---|---|
| `--input` / `-i` | `input` | Cartella PDF da processare |
| `--output` / `-o` | `output` | Cartella di output |
| `--barcode-model` | `barcode_model.pth` | Modello CNN per barcode |
| `--crop-model` | `crop_model.pth` | Modello CNN per crop etichetta |
