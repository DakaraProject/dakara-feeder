from typing import Any, type_check_only

@type_check_only
class Error(Exception):
    def __init__(
        self, message: str, stdout: bytes | None = None, stderr: bytes | None = None
    ) -> None: ...

def probe(
    filename: str, cmd: str = "ffprobe", timeout: float | None = None, **kwargs
) -> dict[str, Any]: ...
