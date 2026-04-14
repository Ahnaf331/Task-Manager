"""
Abstract base repository.

OOP concepts demonstrated:
  - Repository pattern: encapsulates all query logic in one class, keeping
    models thin and views completely free of ORM details
  - Abstract Base Class: BaseRepository[M] declares the query interface;
    concrete repos provide model-specific implementations
  - Generic typing: BaseRepository[M] is parameterised over the model type
  - Encapsulation: callers never write .filter() / .select_related() directly;
    they call intent-revealing methods like `get_for_user()` or `get_active()`
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from django.db.models import Model, QuerySet

M = TypeVar("M", bound=Model)


class BaseRepository(ABC, Generic[M]):
    """
    Abstract repository — declares the minimum interface every data-access
    class in this project must implement.

    Concrete repos inherit from this and add domain-specific query methods
    that read like English rather than ORM expressions.
    """

    @abstractmethod
    def get_all(self) -> QuerySet[M]:
        """Return all records (without soft-delete filtering)."""

    @abstractmethod
    def get_by_id(self, pk: int) -> M | None:
        """Return a single record by primary key, or None if not found."""

    @abstractmethod
    def get_active(self) -> QuerySet[M]:
        """Return only non-deleted records."""
