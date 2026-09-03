"""Compute similarities."""

from difflib import SequenceMatcher
from pathlib import Path


def calculate_file_path_similarity(
    path1: Path, path2: Path, weight_dirname: float = 1, weight_basename: float = 8
) -> float:
    """Calculate file path similarity, according more value to file name.

    Use a simple weighted sum formula.

    Args:
        path1 (pathlib.Path): Path to compare.
        path2 (pathlib.Path): Path to compare.
        weight_dirname (float): Importance of the directory name in similarity
            calculation. Result is divided by the sum of all weights.
        weight_basename (float): Importance of the base name in similarity
            calculation. Result is divided by the sum of all weights.

    Returns:
        float: Similarity value beetween the two paths. Value is between 0
        and 1. 1 representing high similarity.
    """
    basename_similarity = compute_symmetric_gestalt_pattern_matching(
        path1.name, path2.name
    )
    dirname_similarity = compute_symmetric_gestalt_pattern_matching(
        str(path1.parent), str(path2.parent)
    )

    return (
        dirname_similarity * weight_dirname + basename_similarity * weight_basename
    ) / (weight_dirname + weight_basename)


def compute_symmetric_gestalt_pattern_matching(val1: str, val2: str) -> float:
    """Compute a symmetric ratio using `SequenceMatcher`.

    Use two `SequenceMatcher` instances with reversed arguments position.
    Compute the mean ratio of the two.

    Args:
        val1 (str): Value to compare.
        val2 (str): Value to compare.

    Returns:
        float: Symmetric ratio of similarity.
    """
    return 0.5 * (
        SequenceMatcher(None, val1, val2).ratio()
        + SequenceMatcher(None, val2, val1).ratio()
    )
