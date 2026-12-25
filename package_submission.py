"""Package source, original data and completed artifacts without the virtual environment."""
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent


def package():
    target = ROOT / "AI_Marketing_Submission.zip"
    directories = ["src", "tests", "docs", "artifacts", "data", ".streamlit"]
    files = ["README.md", "requirements.txt", "requirements-lock.txt", "app.py", "run_pipeline.py",
             "launch.ps1", "package_submission.py", ".gitignore"]
    required = [ROOT / "artifacts" / "metadata.json", ROOT / "docs" / "assignment_report.md"]
    if not all(path.exists() for path in required):
        raise RuntimeError("Run python run_pipeline.py before packaging.")
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in files:
            path = ROOT / name
            if path.exists():
                archive.write(path, path.relative_to(ROOT))
        for directory in directories:
            for path in sorted((ROOT / directory).rglob("*")):
                if path.is_file() and "__pycache__" not in path.parts and path.suffix not in {".pyc", ".zip", ".download"}:
                    archive.write(path, path.relative_to(ROOT))
    with zipfile.ZipFile(target) as archive:
        if archive.testzip() is not None:
            raise RuntimeError("Submission archive integrity check failed.")
        print(f"Packaged {len(archive.namelist())} files: {target}")
    return target


if __name__ == "__main__":
    package()
