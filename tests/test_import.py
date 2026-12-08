"""Kiểm tra pytest import được mã nguồn trong cấu trúc src/."""

import subprocess
import sys
from pathlib import Path

import vitox


def test_imports_local_package() -> None:
    """Đảm bảo kiểm thử dùng package trong repo thay vì bản cài ở nơi khác."""
    expected = Path(__file__).resolve().parents[1] / "src" / "vitox" / "__init__.py"
    assert vitox.__file__ is not None
    assert Path(vitox.__file__).resolve() == expected


def test_installed_stubs_import_outside_repository(tmp_path: Path) -> None:
    """Bản cài phải import được khi không có thư mục repo hay PYTHONPATH hỗ trợ."""
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-c",
            "from vitox.stubs import perturb, decode, predict_proba, tag_spans; "
            "from vitox.contracts import Decoded, Perturbed, Span; "
            "import vitox.stubs; print(vitox.stubs.__file__)",
        ],
        cwd=tmp_path,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    expected = Path(__file__).resolve().parents[1] / "src" / "vitox" / "stubs.py"
    assert Path(result.stdout.strip()).resolve() == expected
