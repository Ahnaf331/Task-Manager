"""
Abstract notification strategy.

OOP concepts demonstrated:
  - Strategy pattern: swap notification channels at runtime without
    changing the code that triggers notifications
  - Abstract Base Class (ABC): `BaseNotificationStrategy` declares the
    interface; concrete strategies implement `send()`
  - Polymorphism: `NotificationService` calls `strategy.send()` — it
    doesn't care which concrete strategy is in use
  - Dependency injection: the strategy is passed into NotificationService
    rather than hard-coded, making it trivially testable/mockable

Channel hierarchy:
    BaseNotificationStrategy  (ABC)
    ├── EmailNotificationStrategy
    ├── ConsoleNotificationStrategy   (dev/test)
    └── SilentNotificationStrategy    (disabled / testing)
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass

from django.core.mail import send_mail

logger = logging.getLogger(__name__)


@dataclass
class NotificationPayload:
    """
    Immutable value object carrying everything a notification needs.

    Using a dataclass instead of a plain dict gives us:
      - type-checked fields
      - auto-generated __repr__ for logging
      - easy construction without positional-arg confusion
    """

    recipient_email: str
    recipient_name: str
    subject: str
    body: str


class BaseNotificationStrategy(ABC):
    """
    Abstract strategy — defines the contract every channel must fulfil.
    """

    @abstractmethod
    def send(self, payload: NotificationPayload) -> bool:
        """
        Deliver the notification.
        Returns True on success, False on failure.
        Subclasses must not raise — log errors and return False instead.
        """

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}>"


class EmailNotificationStrategy(BaseNotificationStrategy):
    """
    Concrete strategy: delivers notifications via Django's email backend.

    In development the EMAIL_BACKEND setting routes this to the console,
    making it safe to use everywhere without extra configuration.
    """

    def send(self, payload: NotificationPayload) -> bool:
        try:
            send_mail(
                subject=payload.subject,
                message=payload.body,
                from_email=None,          # uses DEFAULT_FROM_EMAIL from settings
                recipient_list=[payload.recipient_email],
                fail_silently=False,
            )
            logger.info(
                "Email sent to %s | subject=%r",
                payload.recipient_email,
                payload.subject,
            )
            return True
        except Exception as exc:
            logger.error(
                "Email failed for %s: %s",
                payload.recipient_email,
                exc,
            )
            return False


class ConsoleNotificationStrategy(BaseNotificationStrategy):
    """
    Concrete strategy: prints to stdout instead of sending a real message.

    Useful in tests and CLI management commands where you want to see what
    *would* be sent without actually sending it.
    """

    def send(self, payload: NotificationPayload) -> bool:
        print(
            f"\n{'='*60}\n"
            f"[NOTIFICATION → {payload.recipient_email}]\n"
            f"Subject : {payload.subject}\n"
            f"Body    :\n{payload.body}\n"
            f"{'='*60}\n"
        )
        return True


class SilentNotificationStrategy(BaseNotificationStrategy):
    """
    Concrete strategy: swallows all notifications silently.

    Used in unit tests so no emails or console output pollutes test output.
    """

    def send(self, payload: NotificationPayload) -> bool:
        logger.debug("Silent strategy discarded notification to %s", payload.recipient_email)
        return True


class NotificationService:
    """
    Context class in the Strategy pattern.

    Holds a reference to whichever strategy is currently active and
    delegates `notify()` to it.  The strategy can be swapped at runtime
    via `set_strategy()` — useful for feature flags or A/B testing.

    Polymorphism in action: this class works identically regardless of
    which concrete strategy it holds.

    Usage:
        service = NotificationService(EmailNotificationStrategy())
        service.notify(payload)

        # Swap strategy without touching the caller
        service.set_strategy(ConsoleNotificationStrategy())
    """

    def __init__(self, strategy: BaseNotificationStrategy | None = None) -> None:
        self._strategy: BaseNotificationStrategy = strategy or EmailNotificationStrategy()

    def set_strategy(self, strategy: BaseNotificationStrategy) -> None:
        """Replace the active notification channel."""
        logger.debug(
            "Notification strategy changed: %r → %r",
            self._strategy,
            strategy,
        )
        self._strategy = strategy

    def notify(self, payload: NotificationPayload) -> bool:
        """Delegate to the current strategy."""
        return self._strategy.send(payload)

    @classmethod
    def for_environment(cls, debug: bool = False) -> "NotificationService":
        """
        Factory class method that picks the right strategy automatically.

        Demonstrates class methods as alternative constructors — a common
        OOP pattern for creating objects in different ways without overloading
        __init__.
        """
        strategy: BaseNotificationStrategy = (
            ConsoleNotificationStrategy() if debug else EmailNotificationStrategy()
        )
        return cls(strategy)
