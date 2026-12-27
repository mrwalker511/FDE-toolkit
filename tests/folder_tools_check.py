"""Checks examples/python/folder_tools.py. Run by tests/run.sh."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "examples" / "python"))
from folder_tools import MAX_CHARS, Folder  # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp) / "project"
    (root / "src").mkdir(parents=True)
    (root / "src" / "app.py").write_text("hello")
    (root / "big.txt").write_text("x" * (MAX_CHARS + 1))
    (root / ".env").write_text("SECRET=1")
    (root / "server.key").write_text("k")
    (Path(tmp) / "outside.txt").write_text("private")
    (root / "link.txt").symlink_to(Path(tmp) / "outside.txt")
    folder = Folder(str(root))

    assert folder.read_file("src/app.py") == "hello"
    assert folder.list_files(".") == "big.txt\nlink.txt\nsrc/"
    assert ".env" not in folder.list_files(".")
    assert "server.key" not in folder.list_files(".")
    assert "[Cut:" in folder.read_file("big.txt")
    for bad in ("../outside.txt", str(Path(tmp) / "outside.txt"), "link.txt", ".env", "server.key", "src/../.env", "missing", "src"):
        try:
            folder.read_file(bad)
        except ValueError:
            continue
        raise SystemExit(f"should be refused: {bad}")
print("ok")
