"""Agent 3: Landing Page Compiler — generates landing page content per variant."""

import time

from tools.data_loader import Database
from tools.template_engine import TemplateEngine


class LandingPageGenerator:
    def __init__(self, database: Database, template_engine: TemplateEngine):
        self.db = database
        self.tmpl = template_engine

    def generate(self, copy_output: dict, task: dict) -> dict:
        t0 = time.time()

        country_key = task["country"]
        cd = copy_output.get("country_data", self.db.country_data(country_key))
        language = cd["language"]
        lang_code = self.db.lang_code(language)
        risk_level = copy_output["risk_level"]
        variants = copy_output["variants"]

        goal = task.get("goal", "whatsapp_leads")
        whatsapp_link = task.get("whatsapp_link", "[WhatsApp Link]")

        questions_map = {
            "whatsapp_leads": {
                "en": ["Ready to get started?", "Want to earn from home?", "Interested in this opportunity?"],
                "de": ["Bereit loszulegen?", "Willst du von zuhause verdienen?", "Interessiert an dieser Moglichkeit?"],
                "fr": ["Pret a commencer ?", "Envie de gagner depuis chez vous ?", "Interesse par cette opportunite ?"],
                "pt": ["Pronto para começar?", "Quer ganhar de casa?", "Interessado nesta oportunidade?"],
                "es": ["Listo para empezar?", "Quieres ganar desde casa?", "Interesado en esta oportunidad?"],
            },
            "conversions": {
                "en": ["Ready to join?", "Want to apply now?", "Ready for a new opportunity?"],
                "de": ["Bereit beizutreten?", "Jetzt bewerben?", "Bereit fur eine neue Chance?"],
            },
            "brand_awareness": {
                "en": ["Want to learn more?", "Curious about this?", "Want more details?"],
            },
        }
        questions = questions_map.get(goal, questions_map["whatsapp_leads"]).get(
            lang_code, questions_map["whatsapp_leads"]["en"])

        disclaimers = {
            "en": f"Remote position. Flexible hours. Apply via WhatsApp.",
            "de": f"Remote-Position. Flexible Arbeitszeiten. Bewerbung via WhatsApp.",
            "fr": f"Poste a distance. Horaires flexibles. Postulez via WhatsApp.",
            "pt": f"Vaga remota. Horarios flexiveis. Candidate-se via WhatsApp.",
            "es": f"Puesto remoto. Horarios flexibles. Aplica por WhatsApp.",
        }
        disclaimer = disclaimers.get(lang_code, disclaimers["en"])

        page_variants = []
        for i, v in enumerate(variants):
            question = questions[i % len(questions)]
            benefit_line = v["benefits"][0] if v["benefits"] else ""

            page = {
                "variant_id": v["variant_id"],
                "headline": f"{v['job_title']} — {cd['common_name']}",
                "income_hook": v["hook"],
                "question": question,
                "benefit_preview": benefit_line,
                "cta_button": f"{v['cta']} on WhatsApp",
                "whatsapp_redirect": whatsapp_link,
                "footer_disclaimer": disclaimer,
                "landing_copy": self._assemble_page(
                    v["job_title"], cd["common_name"],
                    v["hook"], question, benefit_line,
                    v["cta"], whatsapp_link, disclaimer
                ),
                "risk_level": risk_level,
            }
            page_variants.append(page)

        duration_ms = int((time.time() - t0) * 1000)

        return {
            "run_metadata": {"agent": "landing_page_generator", "duration_ms": duration_ms},
            "page_structure": {
                "headline": True, "income_hook": True, "question": True,
                "cta_button": True, "whatsapp_redirect": True, "footer_disclaimer": True,
            },
            "page_variants": page_variants,
        }

    def _assemble_page(self, job_title, country_name, hook, question,
                       benefit, cta, whatsapp_link, disclaimer) -> str:
        return f"""{job_title} — {country_name}

{hook}

{question}

{benefit}

{cta} on WhatsApp
{whatsapp_link}

{disclaimer}"""
