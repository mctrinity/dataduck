"""Registry of supported deduplication strategies."""

from collections.abc import Callable
from types import MappingProxyType

from backend.deduplication.exceptions import UnknownStrategyError
from backend.deduplication.strategies import keep_first, keep_last

type SurvivorStrategy = Callable[[tuple[int, ...]], int]


STRATEGY_REGISTRY = MappingProxyType(
    {
        "keep_first": keep_first,
        "keep_last": keep_last,
    }
)


def get_strategy(strategy: str) -> SurvivorStrategy:
    """Return a registered survivor selection strategy."""

    if not isinstance(strategy, str):
        raise UnknownStrategyError("Deduplication strategy must be a string.")

    if strategy not in STRATEGY_REGISTRY:
        raise UnknownStrategyError(f"Unsupported deduplication strategy: {strategy!r}")

    return STRATEGY_REGISTRY[strategy]


def list_strategies() -> tuple[str, ...]:
    """Return the names of supported deduplication strategies."""

    return tuple(STRATEGY_REGISTRY)
