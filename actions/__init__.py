import importlib
import pkgutil
from collections.abc import Callable

REGISTRY: dict[str, Callable] = {}


def action(func: Callable) -> Callable:
    """Register a Python function as an assistant action."""
    REGISTRY[func.__name__] = func
    return func


def get_all_actions() -> list[Callable]:
    return list(REGISTRY.values())


# Auto-import all modules inside actions/ so new files register automatically
for _, module_name, _ in pkgutil.iter_modules(__path__):
    importlib.import_module(f"{__name__}.{module_name}")
