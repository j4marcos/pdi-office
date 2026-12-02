"""Gera o executável do aplicativo com PyInstaller (um arquivo, sem console).

Uso: ``python scripts/build_exe.py``. Precisa do PyInstaller (``pip install pyinstaller``).
O resultado fica em ``dist/pdi-office`` (``dist/pdi-office.exe`` no Windows) e é conferido
com ``--smoke-test`` no final; o código de saída é o do teste.
"""

import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from pdi.gui.app import MODULOS_OPS  # noqa: E402

NOME = "pdi-office"


def main() -> int:
    """Roda o PyInstaller e o teste de fumaça do binário.

    Returns:
        0 se o executável foi gerado e passou no ``--smoke-test``.
    """
    cmd = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--windowed",
        "--name", NOME, "--paths", str(RAIZ / "src"),
        # amostras da aba inicial (separador do --add-data: ":" no Linux/macOS e ";" no Windows)
        "--add-data", f"{RAIZ / 'samples'}{os.pathsep}samples",
    ]
    for modulo in MODULOS_OPS:  # pdi.ops é pacote de namespace: o PyInstaller não o varre sozinho
        cmd += ["--hidden-import", f"pdi.ops.{modulo}"]
    cmd.append(str(RAIZ / "src" / "pdi" / "__main__.py"))
    subprocess.run(cmd, check=True, cwd=RAIZ)

    exe = RAIZ / "dist" / (NOME + (".exe" if os.name == "nt" else ""))
    return subprocess.run([str(exe), "--smoke-test"], check=False).returncode


if __name__ == "__main__":
    sys.exit(main())
