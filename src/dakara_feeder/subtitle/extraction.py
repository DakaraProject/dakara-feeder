"""Extrac subtitle from media file."""

import logging
import subprocess
import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from tempfile import TemporaryDirectory

if sys.version_info >= (3, 11):
    from typing import Self

else:
    from typing import Any

    Self = Any  # type: ignore

from dakara_base.exceptions import DakaraError

logger = logging.getLogger(__name__)


@dataclass
class SubtitleExtractor(ABC):
    """Abstract class for subtitle extractor."""

    @staticmethod
    @abstractmethod
    def is_available() -> bool:
        """Check if the parser is callable.

        Returns:
            `True` if the parser can be called.
        """
        raise NotImplementedError

    @classmethod
    @abstractmethod
    def extract(cls, filepath: Path) -> Self:
        """Extract lyrics form a file.

        Args:
            input_file_path: Path to the input file.
        """
        raise NotImplementedError

    @abstractmethod
    def get_subtitle(self) -> str:
        """Retrieve lyrics.

        Returns:
            Lyrics.
        """
        raise NotImplementedError


@dataclass
class FFmpegSubtitleExtractor(SubtitleExtractor):
    """Subtitle extractor using FFmpeg."""

    content: str = field(default_factory=str)
    """Extracted lyrics."""

    @staticmethod
    def is_available() -> bool:
        try:
            subprocess.run(
                ["ffmpeg", "-version"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True

        except FileNotFoundError:
            return False

    @classmethod
    def extract(cls, input_file_path: Path) -> Self:
        """Extract lyrics form a file.

        Try to extract the first subtitle of the given input file into the
        output file given.

        Args:
            input_file_path: Path to the input file.

        Raises:
            FFmpegNotInstalledError: If FFmpeg is not installed.
        """
        if not cls.is_available():
            raise FFmpegNotInstalledError("FFmpeg not installed")

        with TemporaryDirectory() as directory:
            output_file_path = Path(directory) / "output.ass"

            process = subprocess.run(
                [
                    "ffmpeg",
                    "-i",
                    str(input_file_path),
                    "-map",
                    "0:s:0",
                    str(output_file_path),
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

            # if call failed, return empty string
            if process.returncode:
                return cls()

            # otherwise extract content
            return cls(output_file_path.read_text())

    def get_subtitle(self) -> str:
        return self.content


class FFmpegNotInstalledError(DakaraError):
    """Error when FFmpegSubtitleExtractor is used if FFmpeg is not installed."""
