import importlib
import pkgutil

_INTERNAL = {"base", "registry"}


def load_all() -> None:
    for module in pkgutil.iter_modules(__path__):
        if module.name not in _INTERNAL:
            importlib.import_module(f"{__name__}.{module.name}")