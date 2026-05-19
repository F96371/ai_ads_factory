"""Template engine — loads .txt templates and fills {placeholders}."""

from pathlib import Path
import re

from config import TEMPLATES_DIR


class TemplateEngine:
    def __init__(self, templates_path: Path | None = None):
        self.templates_path = templates_path or TEMPLATES_DIR

    def load(self, style_name: str) -> str:
        filepath = self.templates_path / f"{style_name}.txt"
        if not filepath.exists():
            raise FileNotFoundError(f"Template not found: {filepath}")
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()

    def fill(self, template: str, variables: dict) -> str:
        result = template
        for key, value in variables.items():
            placeholder = "{" + key + "}"
            if isinstance(value, list):
                value = "\n".join(str(v) for v in value)
            elif not isinstance(value, str):
                value = str(value)
            result = result.replace(placeholder, value)
        # Clean any remaining unfilled placeholders
        result = re.sub(r"\{[^}]+\}", "", result)
        return result.strip()

    def fill_from_style(self, style_name: str, variables: dict) -> str:
        template = self.load(style_name)
        return self.fill(template, variables)

    def load_prompt(self, prompt_name: str) -> str:
        from config import PROMPTS_DIR
        filepath = PROMPTS_DIR / f"{prompt_name}.txt"
        if not filepath.exists():
            raise FileNotFoundError(f"Prompt file not found: {filepath}")
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()

    def fill_prompt(self, prompt_name: str, variables: dict) -> str:
        template = self.load_prompt(prompt_name)
        # Use {{ }} for literal braces in prompts, { } for fill
        for key, value in variables.items():
            placeholder = "{" + key + "}"
            if isinstance(value, list):
                value = "\n".join(str(v) for v in value)
            elif not isinstance(value, str):
                value = str(value)
            template = template.replace(placeholder, value)
        return template
