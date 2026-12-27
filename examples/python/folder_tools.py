"""Two read-only tools an AI model may call, limited to one folder.

The model chooses the arguments, so treat them like input from a stranger:
check every path here, not in the prompt.
"""
from pathlib import Path

MAX_CHARS = 20_000
PRIVATE_NAMES = {".git", ".ssh", ".aws", ".kube", ".netrc", ".npmrc"}
PRIVATE_ENDINGS = {".pem", ".key", ".p12", ".pfx", ".tfstate"}


class Folder:
    def __init__(self, root: str) -> None:
        self.root = Path(root).resolve(strict=True)

    def _is_private(self, path: Path) -> bool:
        return any(
            part in PRIVATE_NAMES or part.startswith((".env", "id_rsa", "id_ed25519"))
            for part in path.relative_to(self.root).parts
        ) or path.suffix in PRIVATE_ENDINGS

    def _safe(self, name: str) -> Path:
        # resolve() follows ".." and links, so the check sees the real location.
        path = (self.root / name).resolve()
        if not path.is_relative_to(self.root) or self._is_private(path):
            raise ValueError(f"Not allowed: {name}")
        return path

    def list_files(self, folder: str) -> str:
        path = self._safe(folder)
        if not path.is_dir():
            raise ValueError(f"Not a folder: {folder}")
        entries = [p for p in sorted(path.iterdir()) if not self._is_private(p)]
        return "\n".join(p.name + ("/" if p.is_dir() else "") for p in entries) or "(empty)"

    def read_file(self, file: str) -> str:
        path = self._safe(file)
        if not path.is_file():
            raise ValueError(f"Not a file: {file}")
        text = path.read_text(encoding="utf-8", errors="replace")
        if len(text) > MAX_CHARS:
            # Say so, or the model will think it saw the whole file.
            return text[:MAX_CHARS] + f"\n[Cut: showing {MAX_CHARS} of {len(text)} characters]"
        return text
