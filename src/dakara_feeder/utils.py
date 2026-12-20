"""Various utilities."""

from typing import Any, Iterable, Mapping


def divide_chunks(listing: list[Any], size: int) -> Iterable[list[Any]]:
    """Yield successive chunks from given listing.

    Args:
        listing: List of objects to slice.
        size: Maximum size of each chunk.

    Yield:
        List of objects of limited size.
    """
    # looping till length listing
    for i in range(0, len(listing), size):
        yield listing[i : i + size]


def clean_dict(target: Mapping[str, Any], keys: list[str]) -> Mapping[str, Any]:
    """Rebuild a new dictionary from requested keys.

    Args:
        target: Dictionary to extract keys from.
        keys: List of keys to extract. If one key cannot be found in
            target, it will be ignored.

    Returns:
        Dictionary with requested keys.
    """
    return {key: target[key] for key in keys if key in target}
