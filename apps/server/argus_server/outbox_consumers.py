"""Compose the domain services that subscribe to outbox events."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from argus_server.modules.outbox.service import OutboxConsumer


# Use a stable name for each subscription so stored deliveries can be replayed.
CONSUMERS: dict[str, OutboxConsumer] = {}
