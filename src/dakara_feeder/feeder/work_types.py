"""Feeder for work types."""

import logging
from dataclasses import InitVar, dataclass, field
from pathlib import Path
from typing import Any, cast

from dakara_base.config import Config
from dakara_base.exceptions import DakaraError
from dakara_base.progress_bar import null_bar, progress_bar

from dakara_feeder.server_types import WorkType
from dakara_feeder.types import Bar
from dakara_feeder.utils import clean_dict
from dakara_feeder.web_client import HTTPClientDakara, WorkTypeAlreadyExistsError
from dakara_feeder.yaml import get_yaml_file_content

logger = logging.getLogger(__name__)


@dataclass
class WorkTypesFeeder:
    """Class to feed the Dakara server database with work types."""

    config: InitVar[Config | dict[str, Any]]
    """Dictionary of config."""

    work_types_file_path: Path
    """Path to the work types file."""

    progress: InitVar[bool] = True
    """If `True`, a progress bar is displayed during long tasks."""

    http_client: HTTPClientDakara = field(init=False)
    """Client for the Dakara server."""

    bar: Bar = field(init=False)
    """Progress bar to use."""

    def __post_init__(self, config: Config | dict[str, Any], progress: bool) -> None:
        # create objects
        self.http_client = HTTPClientDakara(config["server"], endpoint_prefix="api")
        self.bar = progress_bar if progress else null_bar

    def load(self) -> None:
        """Execute side-effect initialization tasks."""
        # authenticate to server
        self.http_client.load()
        self.http_client.authenticate()

    def feed(self) -> None:
        """Execute the feeding action.

        Raises:
            WorkTypeInvalidError: If the work type has either no query name, no
                name or plural name.
        """
        # load file and get the key
        work_types = get_yaml_file_content(self.work_types_file_path, "worktypes")
        logger.info("Found %i work types to create", len(work_types))

        for index, work_type in enumerate(
            self.bar(work_types, text="WorkTypes to create")
        ):
            # check expected fields are present
            if "query_name" not in work_type:
                raise WorkTypeInvalidError(
                    "Work type #{} must have a query name".format(index)
                )

            if "name" not in work_type:
                raise WorkTypeInvalidError(
                    "Work type #{} must have a name".format(index)
                )

            if "name_plural" not in work_type:
                raise WorkTypeInvalidError(
                    "Work type #{} must have a plural name".format(index)
                )

            # create corret work type (remove unnecessary keys)
            work_type_correct = cast(
                WorkType,
                clean_dict(
                    work_type, ["query_name", "name", "name_plural", "icon_name"]
                ),
            )

            # try to create work type on server
            try:
                self.http_client.post_work_type(work_type_correct)

            except WorkTypeAlreadyExistsError:
                logger.info(
                    "Work type %s already exists on server and will not be updated",
                    work_type["query_name"],
                )


class WorkTypeInvalidError(DakaraError):
    """Exception raised if a work type is invalid."""
