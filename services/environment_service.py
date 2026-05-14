import os
from pathlib import Path


def load_environment_file(environment_file_path=".env", environment=None):
    target_environment = environment or os.environ
    resolved_path = Path(environment_file_path)

    if not resolved_path.exists():
        return {}

    loaded_values = {}

    for raw_line in resolved_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = _clean_environment_value(value)

        if not key:
            continue

        loaded_values[key] = value
        target_environment.setdefault(key, value)

    return loaded_values


def _clean_environment_value(raw_value):
    value = raw_value.strip()

    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        return value[1:-1]

    return value
