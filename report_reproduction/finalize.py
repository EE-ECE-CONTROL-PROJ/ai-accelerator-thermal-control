"""Validate and package a regenerated report.

Use --rebuild to run the supplementary simulations and render the PDF first.
The public reproduction PDF intentionally omits student IDs unless build_report.py
was called separately with a private roster. The package stays local.
"""
import argparse
import hashlib
import pathlib
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

from pypdf import PdfReader
from report_reproduction.run_experiments import ROOT, REPO, OUTPUT, load_data, verify_reference

PDF = ROOT / "results" / "AI_Accelerator_Thermal_Control_Research_Report.pdf"
ARCHIVE = ROOT / "results" / "AI_Accelerator_Report_Reproduction.zip"

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild",action="store_true")
    args=parser.parse_args()
    if args.rebuild:
        for mod in ("run_experiments","long_protection","build_report"):
            subprocess.run([sys.executable,"-m","report_reproduction."+mod],cwd=REPO,check=True)
    d=load_data(OUTPUT)
    verify_reference(d,include_long=True)
    reader=PdfReader(PDF)
    assert len(reader.pages)==21
    text=" ".join(page.extract_text() for page in reader.pages)
    for n in range(1,13):
        assert f"Figure {n}." in text, n
    for val in ("4.009","0.837","92.14","75.10","81.22","81.18"):
        assert val in text, val
    # A private roster must stay in local files, never included as source.
    with ZipFile(ARCHIVE,"w",compression=ZIP_DEFLATED,compresslevel=7) as z:
        for path in sorted(ROOT.glob("*.py")):
            z.write(path,"report_reproduction/"+path.name)
        for name in ("README.md","requirements.txt","experiment_data.json"):
            z.write(ROOT/name,"report_reproduction/"+name)
        # Include the existing simulation code and small tables so the local ZIP
        # can be extracted and replayed without fetching another source tree.
        z.write(REPO/"params.py","params.py")
        z.write(REPO/"requirements.txt","requirements.txt")
        for folder in ("role1_thermal_model","role2_classical_control","role3_state_space",
                       "role4_fault_detection","role6_validation","simulator"):
            base=REPO/folder
            for src in sorted(base.rglob("*")):
                if src.is_file() and src.suffix in (".py",".csv") and "__pycache__" not in src.parts:
                    z.write(src,src.relative_to(REPO).as_posix())
        z.write(OUTPUT, "report_reproduction/results/experiment_data.json")
        z.write(PDF, "report_reproduction/results/"+PDF.name)
        z.writestr("PROVENANCE.txt",f"Report baseline: {d['commit']}\nExecution commit: {d.get('execution_commit')}\nPDF SHA256: {hashlib.sha256(PDF.read_bytes()).hexdigest()}\n")
    with ZipFile(ARCHIVE) as z:
        assert z.testzip() is None
    print(f"Verified 21 pages, 12 figure captions, reference metrics and ZIP: {ARCHIVE}")

if __name__=="__main__":
    main()
