"""Builds the in-browser demo: the unchanged LabTrack source plus its pure-Python
dependencies, packed into one archive that Pyodide unpacks in the visitor's browser.

    python3 demo/build_demo.py            # writes demo/dist/{index.html,labtrack-app.zip}
"""
import pathlib, shutil, subprocess, sys, zipfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
STAGE, DIST = HERE / "_stage", HERE / "dist"
# Pure-Python packages, listed with their own pure dependencies. The compiled ones
# (SQLAlchemy, bcrypt, Pillow, MarkupSafe) come with Pyodide.
PURE = ["flask>=3.0,<4.0", "werkzeug>=3.0", "jinja2>=3.1", "itsdangerous>=2.2", "click>=8.1", "blinker>=1.9", "qrcode>=8.0,<9.0"]
SOURCE = ["app", "database", "models", "patterns", "repositories", "services"]

shutil.rmtree(STAGE, ignore_errors=True); shutil.rmtree(DIST, ignore_errors=True)
(STAGE / "wheels").mkdir(parents=True); DIST.mkdir()
subprocess.run([sys.executable, "-m", "pip", "download", "-q", "--no-deps", "--only-binary=:all:", "--python-version", "3.13",
                "--platform", "any", "--implementation", "py", "--abi", "none", "-d", str(STAGE / "wheels"), *PURE], check=True)
for whl in sorted((STAGE / "wheels").glob("*.whl")):
    if whl.name.lower().startswith(("markupsafe", "colorama")):
        continue
    with zipfile.ZipFile(whl) as z:
        z.extractall(STAGE / "site")
for name in SOURCE:
    shutil.copytree(ROOT / name, STAGE / "src" / name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "uploads", ".DS_Store"))
(STAGE / "src" / "app" / "static" / "uploads").mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(DIST / "labtrack-app.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for top in ("site", "src"):
        for f in sorted((STAGE / top).rglob("*")):
            if f.is_file() and "__pycache__" not in f.parts:
                z.write(f, f.relative_to(STAGE).as_posix())
shutil.copy(HERE / "index.html", DIST / "index.html")
shutil.rmtree(STAGE)
print("demo/dist:", ", ".join(f"{p.name} {p.stat().st_size // 1024} KB" for p in sorted(DIST.iterdir())))
