"""Types coming from the server."""

from pathlib import Path
from typing import NotRequired, TypedDict


class SongTagType(TypedDict):
    name: str
    color_hue: NotRequired[int]
    disabled: NotRequired[bool]


class ArtistType(TypedDict):
    name: str


class WorkAlternativeTitleType(TypedDict):
    title: str


class WorkTypeType(TypedDict):
    name: NotRequired[str]
    name_plural: NotRequired[str]
    query_name: str
    icon_name: NotRequired[str]


class WorkType(TypedDict):
    title: str
    subtitle: NotRequired[str | None]
    alternative_titles: list[WorkAlternativeTitleType]
    work_type: WorkTypeType


class WorkRetrievedType(WorkType):
    id: int


class SongWorkLinkType(TypedDict):
    work: WorkType
    link_type: str
    link_type_number: NotRequired[int | None]
    episodes: NotRequired[str | None]


class SongType(TypedDict):
    title: str
    filename: str
    directory: str
    duration: float
    version: NotRequired[str | None]
    detail: NotRequired[str | None]
    detail_video: NotRequired[str | None]
    tags: list[SongTagType]
    artists: list[ArtistType]
    works: list[SongWorkLinkType]
    lyrics: NotRequired[str | None]
    instrumental_file: NotRequired[str | None]
    instrumental_track: NotRequired[int | None]


class SongRetrievedType(TypedDict):
    id: int
    filename: str
    directory: str


class SongRetrievedPathType(TypedDict):
    id: int
    path: Path


class PruneType(TypedDict):
    deleted_count: int
