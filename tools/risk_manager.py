"""Risk management — risk level resolution, forbidden word checking, rewrite suggestions."""

from tools.data_loader import Database


class RiskManager:
    VALID_LEVELS = {"safe", "medium", "aggressive", "extreme"}

    def __init__(self, database: Database):
        self.db = database

    def resolve(self, task_risk: str | None) -> str:
        if task_risk and task_risk in self.VALID_LEVELS:
            return task_risk
        return "medium"

    def profile(self, risk_level: str) -> dict:
        return self.db.risk_profile(risk_level)

    def intensity_for(self, risk_level: str) -> str:
        mapping = {"extreme": "aggressive"}
        return mapping.get(risk_level, risk_level)

    def check_forbidden(self, text: str, language: str) -> list[str]:
        forbidden = self.db.forbidden_words(language)
        found = []
        text_lower = text.lower()
        for word in forbidden:
            if word.lower() in text_lower:
                found.append(word)
        return found

    def suggest_safe(self, text: str, language: str) -> dict:
        rewrite_map = self.db.rewrite_map(language)
        suggestions = {}
        text_lower = text.lower()
        for risky, safe in rewrite_map.items():
            if risky.lower() in text_lower:
                suggestions[risky] = safe
        return suggestions

    def apply_rewrite(self, text: str, language: str) -> str:
        result = text
        for risky, safe in self.db.rewrite_map(language).items():
            pattern = risky
            result = result.replace(pattern, safe)
        return result

    def survival_strategies(self) -> dict:
        return self.db.review_risk.get("survival_strategies", {})
