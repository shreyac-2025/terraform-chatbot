from pathlib import Path

import yaml


def load_config() -> dict:
    yaml_path = Path(__file__).parent / "CONFIG.yaml"
    with open(yaml_path, "r") as f:
        return yaml.safe_load(f)


config = load_config()
