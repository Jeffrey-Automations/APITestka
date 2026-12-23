"""
``AT_add_package_to_executor`` / ``AT_add_package_to_callback_executor``: je_action_core's package manager with
APITestka's settings (members named ``<package>_<member>``, the package gate closed, errors logged).
"""
import os
from contextlib import contextmanager
from typing import Any, Iterator, List

from je_action_core import PackageManager as _CorePackageManager
from je_action_core import PackageManagerSettings

from je_api_testka.utils.exception.exceptions import APITesterExecuteException
from je_api_testka.utils.logging.loggin_instance import apitestka_logger

#: Comma-separated packages the person who starts the process allows; for runs without a Python host.
ALLOWED_PACKAGES_VARIABLE: str = "APITESTKA_ALLOWED_PACKAGES"

_SETTINGS = PackageManagerSettings(
    handled=(Exception,),  # loading a package's members logs what goes wrong instead of failing the action
    refused=APITesterExecuteException,
    log_info=apitestka_logger.info,
    log_error=apitestka_logger.error,
)


def packages_from_environment() -> List[str]:
    """Return the package names in ``APITESTKA_ALLOWED_PACKAGES``."""
    names = os.environ.get(ALLOWED_PACKAGES_VARIABLE, "").split(",")
    return [name.strip() for name in names if name.strip()]


@contextmanager
def _explained_refusal() -> Iterator[None]:
    """Add what someone who only runs action files can do to the core's advice for a Python host."""
    try:
        yield
    except APITesterExecuteException as error:
        raise APITesterExecuteException(
            f"{error}; without a Python host, use apitestka run --allow-package NAME or set "
            f"{ALLOWED_PACKAGES_VARIABLE}") from None


class PackageManager(_CorePackageManager):
    """
    Imports packages for ``AT_add_package_to_executor`` behind the package gate (see je_action_core).

    The gate starts closed: only packages on the allowlist load. The allowlist starts with the names in
    ``APITESTKA_ALLOWED_PACKAGES``.
    """

    def __init__(self) -> None:
        super().__init__(_SETTINGS)
        self.set_allow_arbitrary_packages(False)
        self.allow_packages(*packages_from_environment())

    def add_package_to_executor(self, package: Any) -> None:
        """Register ``package``'s members as executor commands, if the gate lets it through."""
        with _explained_refusal():
            super().add_package_to_executor(package)

    def add_package_to_callback_executor(self, package: Any) -> None:
        """Register ``package``'s members as callback commands, if the gate lets it through."""
        with _explained_refusal():
            super().add_package_to_callback_executor(package)


# 建立全域套件管理器實例
# Create global package manager instance
package_manager = PackageManager()
