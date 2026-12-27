"""
Gera o zip da Lambda da API (api-FMG) sem precisar de Docker.

Baixa as dependências já compiladas para Linux (manylinux) e junta com app/src.
numpy, pandas, pyarrow e boto3 NÃO entram: vêm da layer pública
AWSSDKPandas-Python314 anexada à função.

Uso:  python deploy/build_api_package.py [pasta_de_saida]
Saída: <pasta_de_saida>/api-FMG.zip   (padrão: deploy/build)
"""
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "app" / "src"
PYTHON_VERSION = "3.14"  # mesma versão do runtime da Lambda
DEPS = ["fastapi", "mangum", "google-genai", "python-dotenv"]
# Só o que a API usa; ingestão (main, pipeline, sources, genres) fica de fora.
MODULES = ["api.py", "config.py", "embeddings.py", "models.py", "recommender.py", "storage.py"]


def main() -> Path:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "deploy" / "build"
    pkg = out_dir / "pkg"
    if pkg.exists():
        shutil.rmtree(pkg)
    pkg.mkdir(parents=True)

    subprocess.run([
        sys.executable, "-m", "pip", "install", "--quiet", "--target", str(pkg),
        "--platform", "manylinux2014_x86_64", "--platform", "manylinux_2_28_x86_64",
        "--python-version", PYTHON_VERSION, "--implementation", "cp",
        "--only-binary=:all:", *DEPS,
    ], check=True)

    shutil.rmtree(pkg / "bin", ignore_errors=True)
    for cache in pkg.rglob("__pycache__"):
        shutil.rmtree(cache, ignore_errors=True)

    zip_path = out_dir / "api-FMG.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in pkg.rglob("*"):
            if f.is_file():
                z.write(f, f.relative_to(pkg).as_posix())  # sempre com "/"
        for name in MODULES:
            z.write(SRC / name, name)

    print(f"{zip_path}  ({zip_path.stat().st_size / 1_048_576:.1f} MB)")
    return zip_path


if __name__ == "__main__":
    main()
