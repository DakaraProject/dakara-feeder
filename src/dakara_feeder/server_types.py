from pathlib import Path
from typing import NotRequired, TypedDict


class SongTag(TypedDict):
    name: str
    color_hue: int
    disabled: bool


class Artist(TypedDict):
    name: str


class AlternativeTitle(TypedDict):
    title: str


class WorkType(TypedDict):
    name: NotRequired[str]
    name_plural: NotRequired[str]
    query_name: str
    icon_name: NotRequired[str]


class Work(TypedDict):
    title: str
    subtitle: str | None
    alternative_titles: list[AlternativeTitle]
    work_type: WorkType


class WorkRetrieved(Work):
    id: int


class WorkLink(TypedDict):
    work: Work
    link_type: str
    link_type_number: int | None
    episodes: str | None


class Song(TypedDict):
    id: NotRequired[int]
    title: str
    filename: str
    directory: str
    duration: float
    version: str | None
    detail: str | None
    detail_video: str | None
    tags: list[SongTag]
    artists: list[Artist]
    works: list[WorkLink]
    lyrics: str | None
    instrumental_file: str | None
    instrumental_track: int | None


class SongRetrieved(TypedDict):
    id: int
    path: Path


class WorkPrune(TypedDict):
    deleted_count: int


class ArtistPrune(TypedDict):
    deleted_count: int
