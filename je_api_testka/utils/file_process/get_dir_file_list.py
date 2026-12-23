from pathlib import Path
from typing import List, Optional

from je_action_core import get_dir_files_as_list as _get_dir_files_as_list

from je_api_testka.utils.logging.loggin_instance import apitestka_logger


def get_dir_files_as_list(dir_path: Optional[str] = None, default_search_file_extension: str = ".json") -> List[str]:
    """
    List the files below a folder, subfolders included, in the order of their paths.

    :param dir_path: the folder; the current one when it is left out.
    :param default_search_file_extension: what the names must end with.
    :return: absolute paths, or an empty list.
    """
    apitestka_logger.info(
        "get_dir_file_list.py get_dir_files_as_list "
        f"dir_path: {dir_path} "
        f"default_search_file_extension: {default_search_file_extension}"
    )
    # The file system decides the order otherwise, and files that run after each other share their variables.
    return sorted(_get_dir_files_as_list(dir_path, default_search_file_extension), key=lambda file: Path(file).parts)
