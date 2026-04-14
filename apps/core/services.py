"""
Abstract base service class.

OOP concepts demonstrated:
  - Abstract Base Class (ABC) via Python's `abc` module: enforces a contract
    without providing an implementation
  - Template Method pattern: `execute()` defines the algorithm skeleton,
    subclasses fill in `_validate()` and `_run()`
  - Generic typing: BaseService[T] parameterised over the return type
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any, Generic, TypeVar

logger = logging.getLogger(__name__)

# Generic type variable — each concrete service declares what it returns
T = TypeVar("T")


class BaseService(ABC, Generic[T]):
    """
    Abstract base for all service classes.

    Enforces a Template Method pattern:
      1. `execute(**kwargs)` is the public entry point.
      2. It calls `_validate()` first, then `_run()`.
      3. Concrete subclasses implement `_validate` and `_run`.

    This guarantees that validation always runs before business logic
    across every service in the system — without each subclass having
    to remember to call super().validate() or handle it themselves.

    Example:
        class CreateProjectService(BaseService[Project]):
            def _validate(self) -> None:
                if not self.owner.is_active:
                    raise ValueError("Inactive users cannot create projects.")

            def _run(self) -> Project:
                return Project.objects.create(owner=self.owner, **self.data)
    """

    def execute(self, **kwargs: Any) -> T:
        """
        Public entry point — calls validate then run.
        Logs the service execution for observability.
        """
        service_name = self.__class__.__name__
        logger.info("[%s] executing", service_name)
        self._validate()
        result = self._run(**kwargs)
        logger.info("[%s] completed successfully", service_name)
        return result

    @abstractmethod
    def _validate(self) -> None:
        """
        Pre-condition checks. Raise ValueError or DRF ValidationError
        if anything is wrong before _run is called.
        """

    @abstractmethod
    def _run(self, **kwargs: Any) -> T:
        """The core business logic. Only called after _validate() passes."""
