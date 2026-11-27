# Study notes: build sources

`docs/STUDY_NOTES.pdf` and `docs/STUDY_NOTES.html` are generated from these files.

- `content.html`: the text, with math written as `\( ... \)` (inline) and `\[ ... \]` (display)
- `style.css`: layout and colours
- `build.py`: draws the SVG figures (the circuits, block diagram and chart) and assembles the page
- `render.js`: renders the math with KaTeX
- `fonts.css`: embedded fonts (Red Hat Text, Rubik, KaTeX; all under open font licenses)

Rebuild (from this folder):
```
npm install katex@0.16
python3 build.py && node render.js study_notes_src.html ../STUDY_NOTES.html
google-chrome --headless=new --no-pdf-header-footer --print-to-pdf=../STUDY_NOTES.pdf ../STUDY_NOTES.html
```
`build.py` reads and writes in `/tmp/notesbuild/`; change those paths if you build elsewhere.
