"""Parse metadata from song files."""

import json
import subprocess
import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any, Type

if sys.version_info >= (3, 11):
    from typing import Self

else:
    from typing import Any

    Self = Any  # type: ignore

from dakara_base.exceptions import DakaraError
from pymediainfo import MediaInfo


@dataclass
class MetadataParser(ABC):
    """Base class for metadata parser.

    Abstract class for the various metadata parsers available.
    """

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
    def parse(cls, filepath: Path) -> Self:
        """Parse metadata from file name.

        Args:
            filepath: Path of the file to parse.

        Returns:
            Instance of the parser.
        """
        raise NotImplementedError

    @abstractmethod
    def get_duration(self) -> timedelta:
        """Get duration as timedelta object.

        Returns:
            Duration or `timedelta(0)` if unable to get it.
        """
        raise NotImplementedError

    @abstractmethod
    def get_audio_tracks_count(self) -> int:
        """Get number of audio tracks.

        Returns:
            Number of audio tracks. 0 if unable to detect a track.
        """
        raise NotImplementedError

    @abstractmethod
    def get_subtitle_tracks_count(self) -> int:
        """Get number of subtitle tracks.

        Returns:
            Number of subtitle tracks. 0 if unable to detect a track.
        """
        raise NotImplementedError


@dataclass
class NullMetadataParser(MetadataParser):
    """Dummy metedata parser.

    This is a null parser that always returns a null duration.

    It can be used with:

    >>> from pathlib import Path
    >>> file_path = Path("path/to/file")
    >>> metadata = NullMetadataParser.parse(file_path)
    >>> metadata.get_duration()
    datetime.timedelta(0)
    """

    @staticmethod
    def is_available() -> bool:
        return True

    @classmethod
    def parse(cls, filepath: Path) -> Self:
        return cls()

    def get_duration(self) -> timedelta:
        return timedelta(0)

    def get_audio_tracks_count(self) -> int:
        return 0

    def get_subtitle_tracks_count(self) -> int:
        return 0


@dataclass
class MediainfoMetadataParser(MetadataParser):
    """Metadata parser based on PyMediaInfo (wrapper for MediaInfo).

    The class works as an interface for the MediaInfo class, provided by the
    pymediainfo module.

    It does not seem to work on Windows, as the mediainfo DLL cannot be found.

    It can be used with:

    >>> from pathlib import Path
    >>> file_path = Path("path/to/file")
    >>> metadata = MediainfoMetadataParser.parse(file_path)  # doctest: +SKIP
    >>> metadata.get_duration()  # doctest: +SKIP
    datetime.timedelta(seconds=42)
    """

    metadata: MediaInfo
    """Metadata in MediaInfo format."""

    @staticmethod
    def is_available() -> bool:
        return MediaInfo.can_parse()

    @classmethod
    def parse(cls, filepath: Path) -> Self:
        """Parse metadata from file name.

        Args:
            filepath: Path of the file to parse.

        Returns:
            Instance of the parser.

        Raises:
            MediainfoNotInstalledError: If Mediainfo is not installed.
            MediaNotFoundError: If the media cannot be found.
            MediaParseError: If the media cannot be parsed.
        """
        if not cls.is_available():
            raise MediainfoNotInstalledError("Mediainfo not installed")

        try:
            metadata = MediaInfo.parse(str(filepath))

        except FileNotFoundError as error:
            raise MediaNotFoundError(
                "Media file '{}' not found".format(filepath)
            ) from error

        except BaseException as error:
            raise MediaParseError(
                "Error when processing media file '{}': {}".format(filepath, error)
            ) from error

        return cls(metadata)

    def get_duration(self) -> timedelta:
        general_track = self.metadata.tracks[0]
        duration = getattr(general_track, "duration", 0) or 0
        return timedelta(milliseconds=int(duration))

    def get_audio_tracks_count(self) -> int:
        return len([t for t in self.metadata.tracks if t.track_type == "Audio"])

    def get_subtitle_tracks_count(self) -> int:
        return len([t for t in self.metadata.tracks if t.track_type == "Text"])


@dataclass
class FFProbeMetadataParser(MetadataParser):
    """Metadata parser based on ffprobe.

    The class works as a wrapper for the `ffprobe` command. The ffprobe3 module
    does not work, so we do our own here.

    The command is invoked through `subprocess`, so it should work on Windows
    as long as ffmpeg is installed and callable from the command line. Data are
    passed as a JSON string.

    Freely inspired from [this proposed
    wrapper](https://stackoverflow.com/a/36743499) and the [code of
    ffprobe3](https://github.com/DheerendraRathor/ffprobe3/blob/master/ffprobe3/ffprobe.py).

    It can be used with:

    >>> from pathlib import Path
    >>> file_path = Path("path/to/file")
    >>> metadata = FFProbeMetadataParser.parse(file_path)  # doctest: +SKIP
    >>> metadata.get_duration()  # doctest: +SKIP
    datetime.timedelta(seconds=42)
    """

    metadata: dict[str, Any]
    """Metadata stored as a dictionary."""

    @staticmethod
    def is_available() -> bool:
        try:
            subprocess.run(
                ["ffprobe", "-version"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True

        except FileNotFoundError:
            return False

    @classmethod
    def parse(cls, filepath: Path) -> Self:
        """Parse metadata from file name.

        Args:
            filepath: Path of the file to parse.

        Returns:
            Instance of the parser.

        Raises:
            FFProbeNotInstalledError: If FFProbe is not installed.
            MediaNotFoundError: If the media file cannot be found.
            MediaParseError: If the media file cannot be parsed.
        """
        if not cls.is_available():
            raise FFProbeNotInstalledError("FFProbe not installed")

        command = [
            "ffprobe",
            "-loglevel",
            "quiet",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(filepath),
        ]

        process = subprocess.run(
            command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
        )

        # check errors
        if process.returncode:
            # check the file exists
            if not filepath.exists():
                raise MediaNotFoundError("Media file '{}' not found".format(filepath))

            # otherwise
            raise MediaParseError(
                "Error when processing media file '{}'".format(filepath)
            )

        return cls(json.loads(process.stdout.decode(sys.stdout.encoding)))

    def get_duration(self) -> timedelta:
        # try in generic location
        if "format" in self.metadata:
            if "duration" in self.metadata["format"]:
                return timedelta(seconds=float(self.metadata["format"]["duration"]))

        # try in the streams
        if "streams" in self.metadata:
            # commonly stream 0 is the video
            for stream in self.metadata["streams"]:
                if "duration" in stream:
                    return timedelta(seconds=float(stream["duration"]))

        # if nothing is found
        return timedelta(0)

    def get_audio_tracks_count(self) -> int:
        if "streams" not in self.metadata:
            return 0

        return len(
            [s for s in self.metadata["streams"] if s.get("codec_type") == "audio"]
        )

    def get_subtitle_tracks_count(self) -> int:
        if "streams" not in self.metadata:
            return 0

        return len(
            [s for s in self.metadata["streams"] if s.get("codec_type") == "subtitle"]
        )


parsers: dict[str, Type[MetadataParser]] = {
    "null": NullMetadataParser,
    "mediainfo": MediainfoMetadataParser,
    "ffprobe": FFProbeMetadataParser,
}


def get_parser_class(name: str | None = None) -> Type[MetadataParser]:
    """Retrieve a metadata parser class on name.

    Args:
        name: Name of the metadata parser. It will be converted to lower case.
            If `None`, returns `FFProbeMetadataParser`.

    Returns:
        Metadata parser class.
    """
    if name is None:
        return FFProbeMetadataParser

    try:
        return parsers[name.lower()]

    except KeyError as key:
        raise UnknownMetadataParser(f"Unknown metadata parser {key}") from key


class UnknownMetadataParser(DakaraError):
    """Error if unknown metadata parser is requested."""


class MediaParseError(DakaraError):
    """Error if the metadata cannot be parsed."""


class MediaNotFoundError(DakaraError, FileNotFoundError):
    """Error if the metadata file does not exist."""


class MediainfoNotInstalledError(DakaraError):
    """Error if MediainfoMetadataParser is used when mediainfo is not installed."""


class FFProbeNotInstalledError(DakaraError):
    """Error if FFProbeMetadataParser is used when FFProbe is not installed."""
