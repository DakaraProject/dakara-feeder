"""Parse subtitle file to extract lyrics."""

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Self

from dakara_base.exceptions import DakaraError
from pysubs2 import SSAFile, formats, load


def is_subtitle(filename: Path) -> bool:
    """Check if the provided file is a subtitle.

    Check the admissible file extensions for pysubs2.

    Args:
        filename (pathlib.Path): Path of the file to check.

    Returns:
        bool: `True` if the filename is a subtitle.
    """
    return filename.suffix in formats.FILE_EXTENSION_TO_FORMAT_IDENTIFIER


@dataclass
class SubtitleParser(ABC):
    """Abstract class for subtitle parser.

    Args:
        content (anything): Object containing the lyrics. Can be a complete
            object or the full text of the lyrics.
    """

    @classmethod
    @abstractmethod
    def parse(cls, filepath: Path) -> Self:
        """Read a subtitle file and store the lyrics.

        Args:
            filepath (pathlib.Path): Path of the file to extract lyrics from.

        Returns:
            SubtitleParser: Instance of the class for the given file.
        """
        raise NotImplementedError

    @classmethod
    @abstractmethod
    def parse_string(cls, filecontent: str) -> Self:
        """Read a subtitle stream and store the lyrics.

        Args:
            filecontent (str): Content of the file to extract lyrics from.

        Returns:
            SubtitleParser: Instance of the class for the given content.
        """
        raise NotImplementedError

    @abstractmethod
    def get_lyrics(self) -> str:
        """Extract lyrics.

        Returns:
            str: Text of the lyrics.
        """
        raise NotImplementedError


@dataclass
class TXTSubtitleParser(SubtitleParser):
    """Subtitle parser for plain txt files.

    Example:

    >>> from Pathlib import path
    >>> file_path = Path("path/to/file")
    >>> subtitle = TXTSubtitleParser.parse(file_path)
    >>> subtitle.get_lyrics()
    "Mary had a little lamb…"

    Args:
        content (text): Full text of the lyrics.
    """

    content: str

    @classmethod
    def parse(cls, filepath: Path) -> Self:
        """Read a subtitle file and store the lyrics.

        Args:
            filepath (pathlib.Path): Path of the file to extract lyrics from.

        Returns:
            TXTSubtitleParser: Instance of the class for the given file.
        """
        return cls(filepath.read_text())

    @classmethod
    def parse_string(cls, filecontent: str) -> Self:
        """Read a subtitle stream and store the lyrics.

        Args:
            filecontent (str): Content of the file to extract lyrics from.

        Returns:
            TXTSubtitleParser: Instance of the class for the given content.
        """
        return cls(filecontent)

    def get_lyrics(self) -> str:
        """Extract lyrics.

        Returns:
            str: Text of the lyrics.
        """
        return self.content


@dataclass
class Pysubs2SubtitleParser(SubtitleParser):
    """Subtitle parser for ASS, SSA and SRT files.

    This parser extracts cleaned lyrics from the provided subtitle file.

    It uses the `pysubs2` package to parse the ASS file.

    It can be used with:

    >>> from Pathlib import path
    >>> file_path = Path("path/to/file")
    >>> subtitle = Pysubs2SubtitleParser.parse(file_path)
    >>> subtitle.get_lyrics()
    "Mary had a little lamb…"

    Attributes:
        content (pysubs2.SSAFile): Parsed subtitle.
        override_sequence (re.Pattern): Regex that matches any tag and any
            drawing area.

    Args:
        content (pysubs2.SSAFile): Parsed subtitle.
    """

    override_sequence: ClassVar[re.Pattern[str]] = re.compile(
        r"""
                \{.*?\\p\d.*?\}     # look for drawing area start tag
                .*?                 # select draw instructions
                (?:                 # until...
                    \{.*?\\p0.*?\}  # draw area end tag
                    |
                    $               # or end of line
                )
                |
                \{.*?\}             # or simply select tags
            """,
        re.UNICODE | re.VERBOSE,
    )

    content: SSAFile

    @classmethod
    def parse(cls, filepath: Path) -> Self:
        """Read a subtitle file and store the lyrics.

        Args:
            filepath (pathlib.Path): Path of the file to extract lyrics from.

        Returns:
            Pysubs2SubtitleParser: Instance of the class for the given file.

        Raises:
            SubtitleNotFoundError: If the subtitle file does not exist.
            SubtitleParseError: If the subtitle file cannot be parsed.
        """
        try:
            return cls(load(filepath))

        except FileNotFoundError as error:
            raise SubtitleNotFoundError(
                "Subtitle file '{}' not found".format(filepath)
            ) from error

        except BaseException as error:
            raise SubtitleParseError(
                "Error when parsing subtitle file '{}': {}".format(filepath, error)
            ) from error

    @classmethod
    def parse_string(cls, filecontent: str) -> Self:
        """Read a subtitle stream and store the lyrics.

        Args:
            filecontent (str): Content of the file to extract lyrics from.

        Returns:
            Pysubs2SubtitleParser: Instance of the class for the given content.

        Raises:
            SubtitleParseError: If the subtitle stream cannot be parsed.
        """
        try:
            return cls(SSAFile.from_string(filecontent))

        except BaseException as error:
            raise SubtitleParseError(
                "Error when parsing subtitle content: {}".format(error)
            ) from error

    def get_lyrics(self) -> str:
        """Gives the cleaned text of the Event block.

        The text is cleaned in two ways:

            - All tags are removed;
            - Consecutive lines with the same content, the same start and end
                time are merged. This prevents from getting "extra effect
                lines" in the file.

        Returns:
            str: Cleaned lyrics.
        """
        lyrics = []

        # previous line object
        event_previous = None

        # loop over each dialog line
        for event in self.content:

            # Ignore comments
            if event.is_comment:
                continue

            # alter the cleaning regex
            event.OVERRIDE_SEQUENCE = self.override_sequence  # type: ignore

            # clean the line
            line = event.plaintext.strip()

            # Ignore empty lines
            if not line:
                continue

            # append the cleaned line conditionnaly
            # Don't append if the line is a duplicate of previous line
            if not (
                event_previous
                and event_previous.plaintext.strip() == line
                and event_previous.start == event.start
                and event_previous.end == event.end
            ):
                lyrics.append(line)

            # update previous line handles
            event_previous = event

        return "\n".join(lyrics)


class SubtitleParseError(DakaraError):
    """Error when the subtitle file cannot be parsed."""


class SubtitleNotFoundError(DakaraError):
    """Error when the subtitle file cannot be found."""
