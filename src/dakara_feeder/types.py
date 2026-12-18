from typing import Any, Iterable, Protocol


class Bar(Protocol):
    def __call__(
        self, iterator: Iterable[Any], *args: Any, text: str | None, **kwargs: Any
    ) -> Iterable[Any]: ...
