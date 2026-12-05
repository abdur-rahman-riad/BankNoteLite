# BankNoteLite · Streamlit app

Upload (or photograph) one Bangladeshi taka note at a time. The app

1. classifies the denomination (100 / 200 / 500 / 1000 BDT, or "not a note"),
2. finds and reads the serial number (2 Bangla letters + 7 digits),
3. saves every scan (time in Asia/Dhaka, plus the photo's SHA-1 hash) to a log you can filter and download as CSV.

All inference runs on CPU through ONNX Runtime (about 0.3 to 0.7 s per photo). Photos are processed in memory and never stored.

## Run

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Open http://localhost:8501. On a phone on the same network use the "Network URL" Streamlit prints; the **Use camera** option takes the photo directly.

## Layout

```
app.py                  Streamlit UI (Scan tab, Log tab)
core/config.py          every model-specific setting: paths, sizes, vocab, thresholds
core/classifier.py      banknotelite.onnx  -> denomination + calibrated confidence
core/serial.py          serial_locator.onnx -> rotated crop -> serial_reader.onnx (CTC)
core/pipeline.py        one photo in, one ScanResult out
core/log_store.py       CSV log (data/scan_log.csv), atomic writes, UTF-8 export for Excel
ui/theme.py             design tokens + CSS (white theme, 8-pt spacing, mobile-first)
ui/components.py        HTML for header, result card, stat tiles
models/                 the three .onnx files
tools/evaluate.py       measure serial accuracy against your own labelled photos
tests/                  pytest suite
```

## How decisions are made

| Result | Rule |
|---|---|
| Note **Verified** | note (denomination) confidence >= 50% |
| Note **Re-Verify (Low Confidence)** | 25% to 49% |
| Note **Unclear (Human Verification Required)** | below 25% |
| Note **Not recognised** | the model's own "reject" class (the image is not a banknote) |
| Serial **Detected** | grammar is 2 Bangla letters + 7 digits **and** the lowest character confidence is >= 75%. Kept in the log. |
| Serial **Re-Verify** | grammar fits, lowest character confidence 50% to <75%. Kept in `serial_number`, flagged `Re-Verify` for a human check |
| Serial **Unclear (Human Verification Required)** | grammar fits, lowest character confidence < 50%. Shown on the scan page for a human to check, **not** saved to the log |
| Serial **Not detected** | locator found nothing, or the read does not fit the grammar |

The serial bands are fixed (no slider). Change them in `core/config.py` (`SERIAL_ACCEPT`, `SERIAL_REVIEW`); note bands are separate and use `CONF_HIGH` (0.50) and `CONF_REVIEW` (0.25).

## One note at a time

Only one note is in the pipeline. Uploading or photographing a new note replaces the previous result completely; removing the photo, switching input method or pressing **Scan another note** also clears it.

## Log columns

`scan_id, scanned_at, filename, denomination_bdt, denomination_confidence, decision, serial_number, serial_status, serial_confidence, scan_flag, image_hash, latency_ms`

`scan_flag` is set automatically: `New`, or `Already Scanned (ID:2)` / `Already Scanned (ID:2, ID:3)` naming the earlier scan(s) with the same photo (SHA-1) or the same serial number. Repeats are still stored, only flagged. The CSV is UTF-8 with a BOM so Excel shows the Bangla letters.

## Things to verify with your own photos

* **Serial pre-processing.** `serial_reader.onnx` has its normalisation built in, but `serial_locator.onnx` does not, and the training notebook for these two models was not part of the upload. The app uses ImageNet normalisation and a letterboxed 512x512 input (the same convention as the main model). If that read fails it tries a few alternatives (`ROBUST_SEARCH` in `core/config.py`). Run `tools/evaluate.py` on labelled photos; once you know which variant wins, set `ROBUST_SEARCH = False` and reorder `_VARIANTS` in `core/serial.py`.
* **Calibration.** Probabilities are plain softmax. If you have the notebook's `calibration.json`, put it in `models/`; the `denomination` temperature is picked up automatically.
* **Serial grammar.** `SERIAL_PREFIX_LEN` and `SERIAL_DIGIT_LEN` in `core/config.py` (2 and 7, from your notebook).

## Deploying

* **Streamlit Community Cloud**: push this folder to GitHub (models total about 44 MB), pick `app.py`. The log lives on ephemeral disk there, so download the CSV regularly.
* **Own server / Docker**: mount `data/` as a volume so the log survives restarts.
* The log is shared by everyone who opens the app. For per-user logs, change `LOG_PATH` in `core/config.py` to depend on a user id.

## Tests

```bash
pip install pytest && pytest -q tests
```

## Install on a phone (PWA)

The app ships a web-app manifest and icons (`static/`, served at `/app/static/`), so it can be installed from the browser:
Android/Chrome: menu, **Install app**. iPhone/Safari: Share, **Add to Home Screen**. It then opens full-screen like a native app.
It still needs a connection to the server (the models run there), and it must be hosted at the site root over HTTPS (e.g. `https://your-app.example.com/`).
