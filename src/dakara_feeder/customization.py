"""Customize the Song class."""

import importlib
import inspect
import logging
import sys
from contextlib import contextmanager
from pathlib import Path
from types import ModuleType
from typing import Iterator, Type

from dakara_base.exceptions import DakaraError

from dakara_feeder.song import BaseSong

logger = logging.getLogger(__name__)


def get_custom_song(
    string: str, default_class_name: str | None = None
) -> Type[BaseSong]:
    """Get the customized Song class.

    See also:
        `split_path_object` for the syntax of `string`.

    Args:
        string: Either name of a module or path to a file, containing a
            subclass of `dakara_feeder.song.BaseSong`. If the name of the class
            is not provided, then fallback to `default_class_name`.
        default_class_name: Default song class name to use.

    Returns:
        Customized Song class.

    Raises:
        InvalidObjectTypeError: If the designated object is not a class, or if
            it does not inherit from Song.
    """
    if default_class_name is None:
        default_class_name = "Song"

    # import a file or a module
    file_path, module_name = split_path_object(string)
    if file_path is not None:
        custom_module = import_from_file(file_path)
        class_name = module_name or default_class_name
        separator = "::"

    elif module_name is not None:
        custom_module = import_from_module(module_name)
        class_name = default_class_name
        separator = "."

    else:
        raise InvalidSongClassConfigError("No song class file or module provided")

    # if the custom object is a module, get the song class
    if inspect.ismodule(custom_module):
        try:
            custom_class = getattr(custom_module, class_name)

        except AttributeError as error:
            raise InvalidObjectModuleNameError(
                "Cannot find class {} in module {}".format(
                    class_name, custom_module.__name__
                )
            ) from error

        # append song class name to the string
        string += separator + class_name

    else:
        custom_class = custom_module

    # check the custom class is a class
    if not inspect.isclass(custom_class):
        raise InvalidObjectTypeError("{} is not a class".format(string))

    # check the custom Song inherits from BaseSong
    if not issubclass(custom_class, BaseSong):
        raise InvalidObjectTypeError("{} is not a BaseSong subclass".format(string))

    logger.info("Using custom Song class: {}".format(string))

    return custom_class


def split_path_object(string: str) -> tuple[Path | None, str | None]:
    """Split string containnig a path and an object.

    The string is in the form `path::object`, each part is optional. The
    function splits the path from the object:

    >>> file, obj = split_path_object("path/to/file.py::my.object")
    >>> file.as_posix()
    'path/to/file.py'
    >>> obj
    'my.object'
    >>> file, obj = split_path_object("path/to/file.py")
    >>> file.as_posix()
    'path/to/file.py'
    >>> obj
    >>> file, obj = split_path_object("my.object")
    >>> file
    >>> obj
    'my.object'

    Note that the type of path depends on the platform.

    Args:
        string: Path and object separated by `::`.

    Returns:
        Contains:

        0. The path of the file;
        1. The object name.
    """
    # if nothing is given
    if not string:
        return None, None

    # both path and object given
    if "::" in string:
        path, obj = string.split("::")

        # if no object is provided, pass None
        return Path(path), obj or None

    # only path given
    if ".py" in string:
        return Path(string), None

    # assume only object given
    return None, string


@contextmanager
def dir_in_path(directory: Path) -> Iterator[None]:
    """Temporarily add a directory to the top of the Python path.

    Python path is reseted to its initial state when leaving the context
    manager.

    Args:
        directory: Directory to add.

    Yields:
        Nothing.
    """
    # get copy of system path
    old_path_list = sys.path.copy()

    try:
        # prepend the directory in path
        sys.path.insert(0, str(directory.expanduser()))
        yield None

    finally:
        # restore system path
        sys.path = old_path_list


def import_from_file(file_path: Path) -> ModuleType:
    """Import a custom file as a module.

    Args:
        file_path: Path to a Python file to import.

    Returns:
        Imported module.

    Raises:
        InvalidObjectModuleNameError: If the given module name cannot be found.
    """
    directory = file_path.parent
    module_name = file_path.stem

    try:
        with dir_in_path(directory):
            return importlib.import_module(module_name)

    except ImportError as error:
        raise InvalidObjectModuleNameError(
            "No module found from file {}".format(file_path)
        ) from error


def import_from_module(object_module_name: str) -> ModuleType:
    """Import a custom object from a given module name.

    Args:
        object_module_name: Python name of the custom object to import.
            It can designate a module, a class, a function or anything.

    Returns:
        Imported object.

    Raises:
        InvalidObjectModuleNameError: If the given module name cannot be found.
    """
    object_module_name_list = object_module_name.split(".")

    # let's try to find module in object module name
    for length in range(len(object_module_name_list), 0, -1):
        module_name = ".".join(object_module_name_list[:length])

        # try to import the module
        try:
            module = importlib.import_module(module_name)

        # if not continue with parent module
        except ImportError:
            continue

        # if found
        break

    # if no module was found
    else:
        raise InvalidObjectModuleNameError("No module {} found".format(module_name))

    # get the custom object
    custom_object = module
    try:
        for attr in object_module_name_list[length:]:
            custom_object = getattr(custom_object, attr)
            module_name += ".{}".format(attr)

    except AttributeError as error:
        raise InvalidObjectModuleNameError(
            "No module or object {} found in {}".format(attr, module_name)
        ) from error

    return custom_object


class InvalidObjectModuleNameError(DakaraError):
    """Error when the object requested does not exist."""


class InvalidObjectTypeError(DakaraError):
    """Error when the object type is unexpected."""


class InvalidSongClassConfigError(DakaraError):
    """Error when the config to get the Song file is wrong."""
