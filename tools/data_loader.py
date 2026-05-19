"""YAML database loader with cached accessors for all variable pools."""

import yaml
from pathlib import Path
from functools import cached_property

from config import DATABASE_DIR


LANG_CODE = {
    "english": "en", "german": "de", "french": "fr",
    "portuguese": "pt", "spanish": "es",
}

LANG_FULL = {v: k for k, v in LANG_CODE.items()}


class Database:
    def __init__(self, db_path: Path | None = None):
        self.db_path = db_path or DATABASE_DIR

    @staticmethod
    def lang_code(language: str) -> str:
        return LANG_CODE.get(language, language)

    @staticmethod
    def lang_full(code: str) -> str:
        return LANG_FULL.get(code, code)

    def _load(self, filename: str) -> dict:
        filepath = self.db_path / filename
        if not filepath.exists():
            raise FileNotFoundError(f"Database file not found: {filepath}")
        with open(filepath, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    @cached_property
    def countries(self) -> dict:
        return self._load("countries.yaml")

    @cached_property
    def salaries(self) -> dict:
        return self._load("salaries.yaml")

    @cached_property
    def benefits(self) -> dict:
        return self._load("benefits.yaml")

    @cached_property
    def ctas(self) -> dict:
        return self._load("ctas.yaml")

    @cached_property
    def jobs(self) -> dict:
        return self._load("jobs.yaml")

    @cached_property
    def prompts(self) -> dict:
        return self._load("prompts.yaml")

    @cached_property
    def review_risk(self) -> dict:
        return self._load("review_risk.yaml")

    @cached_property
    def styles(self) -> dict:
        return self._load("styles.yaml")

    # --- Accessors ---

    def country_data(self, country_key: str) -> dict:
        if country_key not in self.countries:
            raise KeyError(f"Unknown country '{country_key}'. Valid: {list(self.countries.keys())}")
        return self.countries[country_key]

    def language_for(self, country_key: str) -> str:
        return self.country_data(country_key).get("language", "english")

    def currency_for(self, country_key: str) -> str:
        return self.country_data(country_key).get("currency", "USD")

    def salary_style_for(self, country_key: str) -> str:
        return self.country_data(country_key).get("salary_style", "task_based")

    def salary_style_key(self, country_key: str) -> str:
        raw = self.salary_style_for(country_key)
        return "hourly" if raw == "hourly" else "task"

    def salary_pool(self, country_key: str, risk_level: str) -> list[str]:
        cd = self.country_data(country_key)
        style_key = self.salary_style_key(country_key)
        country_salaries = self.salaries.get(country_key, {})
        key = f"{country_key}_{style_key}_{risk_level}"
        pool = country_salaries.get(key, [])
        if not pool:
            fallback_key = f"{country_key}_{style_key}_mid"
            pool = country_salaries.get(fallback_key, ["Competitive"])
        return pool

    def salary_formats(self, country_key: str) -> dict:
        cd = self.country_data(country_key)
        salary_style = cd["salary_style"]
        country_salaries = self.salaries.get(country_key, {})
        fmt = country_salaries.get("format", "{amount}")
        fmt_alt = country_salaries.get("format_alt", "{amount}")
        if salary_style == "hourly":
            equiv = country_salaries.get("monthly_equivalent", "")
        else:
            equiv = country_salaries.get("daily_equivalent", "")
        return {"format": fmt, "format_alt": fmt_alt, "equivalent": equiv}

    def benefit_pool(self, language: str, risk_level: str) -> list[str]:
        lang_data = self.benefits.get(language, self.benefits.get("english", {}))
        pool = lang_data.get(risk_level, [])
        if not pool:
            pool = lang_data.get("medium", lang_data.get("safe", []))
        return pool

    def cta_pool(self, language: str, risk_level: str) -> list[str]:
        lang_data = self.ctas.get(language, self.ctas.get("english", {}))
        pool = lang_data.get(risk_level, [])
        if not pool:
            pool = lang_data.get("medium", lang_data.get("safe", []))
        return pool

    def job_title_pool(self, job_type: str, language: str, risk_level: str) -> list[str]:
        category = self.jobs.get(job_type, {})
        lang_data = category.get(language, category.get("english", {}))
        pool = lang_data.get(risk_level, [])
        if not pool:
            pool = lang_data.get("medium", lang_data.get("safe", []))
        return pool

    def hook_pool(self, language: str) -> dict:
        code = self.lang_code(language)
        hooks = self.prompts.get("hooks", {})
        salary_first = hooks.get("salary_first", {}).get(code, hooks.get("salary_first", {}).get("en", []))
        question = hooks.get("question", {}).get(code, hooks.get("question", {}).get("en", []))
        urgency = hooks.get("urgency", {}).get(code, hooks.get("urgency", {}).get("en", []))
        return {"salary_first": salary_first, "question": question, "urgency": urgency}

    def line_break_styles(self) -> list[dict]:
        return self.prompts.get("formatting", {}).get("line_break_styles", [])

    def forbidden_words(self, language: str) -> list[str]:
        return self.review_risk.get("forbidden_words", {}).get(language, [])

    def rewrite_map(self, language: str) -> dict:
        return self.review_risk.get("rewrite_map", {}).get(language, {})

    def style_params(self, style_name: str) -> dict:
        return self.styles.get(style_name, {})

    def style_prompt_text(self, style_name: str) -> str:
        prompts = self.styles.get("image_gen_defaults", {}).get("style_prompts", {})
        return prompts.get(style_name, "")

    def color_theme(self, style_name: str, country_key: str) -> list[str]:
        sp = self.style_params(style_name)
        themes = sp.get("color_themes", {})
        return themes.get(country_key, themes.get("default", ["#1A73E8", "#FFFFFF"]))

    def risk_profile(self, risk_level: str) -> dict:
        return self.review_risk.get("risk_levels", {}).get(risk_level, {})

    def list_countries(self) -> list[str]:
        return list(self.countries.keys())

    def list_styles(self) -> list[str]:
        return [k for k in self.styles.keys() if k != "image_gen_defaults"]
