"""Configuration service for managing config, glossary, and examples files."""

import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml
from pydantic import ValidationError

from ieeA.rules.config import Config, deep_merge
from ieeA.rules.glossary import GlossaryEntry


class ConfigService:
    """Service for reading and writing configuration files."""

    def __init__(self):
        self.config_dir = Path.home() / ".ieeA"
        self.config_path = self.config_dir / "config.yaml"
        self.glossary_path = self.config_dir / "glossary.yaml"
        self.examples_path = self.config_dir / "examples.yaml"

    def _ensure_config_dir(self) -> None:
        """Ensure the config directory exists."""
        self.config_dir.mkdir(parents=True, exist_ok=True)

    def _backup_file(self, path: Path) -> None:
        """Create a backup of the file before modifying."""
        if path.exists():
            backup_path = path.with_suffix(path.suffix + ".bak")
            shutil.copy2(path, backup_path)

    def _read_yaml(self, path: Path) -> Dict[str, Any]:
        """Read a YAML file and return its contents."""
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f) or {}
        return {}

    def _write_yaml(self, path: Path, data: Dict[str, Any]) -> None:
        """Write data to a YAML file with backup."""
        self._ensure_config_dir()
        self._backup_file(path)
        with open(path, "w", encoding="utf-8") as f:
            yaml.dump(
                data, f, allow_unicode=True, default_flow_style=False, sort_keys=False
            )

    # ========== Config ==========

    def get_config(self) -> Dict[str, Any]:
        """Get the current user configuration.

        Returns merged configuration (defaults + user overrides).
        """
        from ieeA.rules.config import load_defaults, load_user_config

        defaults = load_defaults()
        user_config = load_user_config()
        merged = deep_merge(defaults, user_config)
        return merged

    def get_user_config(self) -> Dict[str, Any]:
        """Get only the user configuration (without defaults)."""
        return self._read_yaml(self.config_path)

    def update_config(self, config_data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Update the user configuration.

        Args:
            config_data: New configuration data to save.

        Returns:
            Tuple of (success, errors).
        """
        valid, errors = self.validate_config(config_data)
        if not valid:
            return False, errors

        self._write_yaml(self.config_path, config_data)
        return True, []

    def validate_config(self, config_data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate configuration data against the Config model.

        Args:
            config_data: Configuration data to validate.

        Returns:
            Tuple of (valid, errors).
        """
        try:
            Config(**config_data)
            return True, []
        except ValidationError as e:
            errors = []
            for error in e.errors():
                loc = ".".join(str(x) for x in error["loc"])
                msg = error["msg"]
                errors.append(f"{loc}: {msg}")
            return False, errors

    # ========== Glossary ==========

    def get_glossary(self) -> Dict[str, Any]:
        """Get the current user glossary.

        Returns merged glossary (defaults + user overrides).
        """
        from ieeA.rules.glossary import load_default_glossary, load_user_glossary

        defaults = load_default_glossary()
        user_glossary = load_user_glossary()
        merged = {**defaults, **user_glossary}
        return merged

    def get_user_glossary(self) -> Dict[str, Any]:
        """Get only the user glossary (without defaults)."""
        return self._read_yaml(self.glossary_path)

    def update_glossary(self, glossary_data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Update the user glossary.

        Args:
            glossary_data: New glossary data to save.

        Returns:
            Tuple of (success, errors).
        """
        valid, errors = self.validate_glossary(glossary_data)
        if not valid:
            return False, errors

        self._write_yaml(self.glossary_path, glossary_data)
        return True, []

    def validate_glossary(
        self, glossary_data: Dict[str, Any]
    ) -> Tuple[bool, List[str]]:
        """Validate glossary data format.

        Args:
            glossary_data: Glossary data to validate.

        Returns:
            Tuple of (valid, errors).
        """
        errors = []
        for term, value in glossary_data.items():
            if isinstance(value, str):
                continue
            elif isinstance(value, dict):
                if "target" not in value:
                    errors.append(f"Term '{term}': missing 'target' key")
                try:
                    GlossaryEntry(**value)
                except ValidationError as e:
                    for error in e.errors():
                        loc = ".".join(str(x) for x in error["loc"])
                        msg = error["msg"]
                        errors.append(f"Term '{term}'.{loc}: {msg}")
            else:
                errors.append(f"Term '{term}': value must be string or object")

        return len(errors) == 0, errors

    # ========== Examples ==========

    def get_examples(self) -> Dict[str, Any]:
        """Get the current translation examples."""
        return self._read_yaml(self.examples_path)

    def update_examples(self, examples_data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Update the translation examples.

        Args:
            examples_data: New examples data to save.

        Returns:
            Tuple of (success, errors).
        """
        valid, errors = self.validate_examples(examples_data)
        if not valid:
            return False, errors

        self._write_yaml(self.examples_path, examples_data)
        return True, []

    def validate_examples(
        self, examples_data: Dict[str, Any]
    ) -> Tuple[bool, List[str]]:
        """Validate examples data format.

        Expected format:
        {
            "examples": [
                {"source": "...", "target": "..."},
                ...
            ]
        }

        Args:
            examples_data: Examples data to validate.

        Returns:
            Tuple of (valid, errors).
        """
        errors = []

        if "examples" not in examples_data:
            # Allow empty examples file
            if len(examples_data) == 0:
                return True, []
            errors.append("Missing 'examples' key")
            return False, errors

        examples = examples_data.get("examples", [])
        if not isinstance(examples, list):
            errors.append("'examples' must be a list")
            return False, errors

        for i, example in enumerate(examples):
            if not isinstance(example, dict):
                errors.append(f"Example {i}: must be an object")
                continue
            if "source" not in example:
                errors.append(f"Example {i}: missing 'source' key")
            if "target" not in example:
                errors.append(f"Example {i}: missing 'target' key")

        return len(errors) == 0, errors


_config_service: Optional[ConfigService] = None


def get_config_service() -> ConfigService:
    """Get the singleton ConfigService instance."""
    global _config_service
    if _config_service is None:
        _config_service = ConfigService()
    return _config_service
