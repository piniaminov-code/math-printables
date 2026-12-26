# Half-year PDFs

Source for the eight files in `half-year/pdf/` (3 tests, workbook, and their answer keys).

- `content.py`: every question together with its answer and explanation
- `build.py`, `style.css`: layout (A4, Hebrew RTL), rendered with WeasyPrint
- `figures/`: diagrams lifted as vectors from the first published PDFs (commit `f9f93e4`).
  The adjacent-angle diagrams and the sample angle sketches are drawn by `build.py`.

The original generator was not in the repository. This source reconstructs those PDFs
from their text and geometry; it is not the original recipe.

## Build

Run from the repository root (needs Python, npm and the DejaVu system fonts):

```bash
pip install weasyprint==70.0
```

```bash
(cd /tmp && npm pack @fontsource/assistant@6.0.0 && tar xzf fontsource-assistant-6.0.0.tgz)
```

```bash
python3 tools/half-year-pdf/build.py --fonts /tmp/package/files
```

The build stops if a test's core score is not 100 or its bonus is not 10.
After changing page or question counts, update the labels in `half-year/index.html` (`pdfReady`).
