"""Agent 1: Ad Copy Compiler — generates 10+ ad copy variants from database variables."""

import time

from tools.data_loader import Database
from tools.template_engine import TemplateEngine
from tools.variant_expander import VariantExpander
from tools.risk_manager import RiskManager
from tools.naming import creative_id, variant_tags, campaign_name


def _classify_ab(task: dict) -> tuple[str, str, str]:
    """Returns (strategy_A_or_B, reason, recommended_style)."""
    if task.get("ab_strategy") in ("A", "B"):
        s = task["ab_strategy"]
        return ("A", "explicit", "task_style") if s == "A" else ("B", "explicit", "official_hr")
    style = task.get("creative_style", "")
    if style in ("task_style", "ugc_style"):
        return ("A", "style", style)
    if style in ("official_hr", "announcement_style"):
        return ("B", "style", style)
    if task.get("job_type") == "video_tasks":
        return ("A", "job default", "task_style")
    return ("B", "job default", "official_hr")


# Plain-text line break styles (no emoji)
LINE_BREAKS = [
    {"name": "bullet", "value": "\n- "},
    {"name": "double_space", "value": "\n\n"},
    {"name": "single_line", "value": " | "},
    {"name": "arrow", "value": "\n> "},
    {"name": "newline", "value": "\n"},
]

# Language-specific labels for template localization
LABELS = {
    "en": {"salary": "Salary", "position": "Position", "tasks": "Tasks",
           "benefits": "Benefits", "requirements": "Requirements",
           "recruitment": "Official Recruitment",
           "smartphone": "Smartphone or computer", "internet": "Internet connection",
           "years_old": "+ years old", "apply_whatsapp": "Apply via WhatsApp",
           "now_hiring_in": "NOW HIRING IN", "we_are_hiring": "WE ARE HIRING"},
    "de": {"salary": "Gehalt", "position": "Position", "tasks": "Aufgaben",
           "benefits": "Vorteile", "requirements": "Voraussetzungen",
           "recruitment": "Offizielle Stellenausschreibung",
           "smartphone": "Smartphone oder Computer", "internet": "Internetverbindung",
           "years_old": "+ Jahre alt", "apply_whatsapp": "Bewerbung via WhatsApp",
           "now_hiring_in": "WIR STELLEN EIN IN", "we_are_hiring": "WIR STELLEN EIN"},
    "fr": {"salary": "Salaire", "position": "Poste", "tasks": "Taches",
           "benefits": "Avantages", "requirements": "Prerequis",
           "recruitment": "Recrutement Officiel",
           "smartphone": "Smartphone ou ordinateur", "internet": "Connexion Internet",
           "years_old": "+ ans", "apply_whatsapp": "Postulez via WhatsApp",
           "now_hiring_in": "ON RECRUTE EN", "we_are_hiring": "ON RECRUTE"},
    "pt": {"salary": "Salario", "position": "Cargo", "tasks": "Tarefas",
           "benefits": "Beneficios", "requirements": "Requisitos",
           "recruitment": "Recrutamento Oficial",
           "smartphone": "Smartphone ou computador", "internet": "Conexao com Internet",
           "years_old": "+ anos", "apply_whatsapp": "Candidate-se via WhatsApp",
           "now_hiring_in": "CONTRATANDO EM", "we_are_hiring": "ESTAMOS CONTRATANDO"},
    "es": {"salary": "Salario", "position": "Puesto", "tasks": "Tareas",
           "benefits": "Beneficios", "requirements": "Requisitos",
           "recruitment": "Reclutamiento Oficial",
           "smartphone": "Smartphone o computadora", "internet": "Conexion a Internet",
           "years_old": "+ anos", "apply_whatsapp": "Aplica via WhatsApp",
           "now_hiring_in": "CONTRATANDO EN", "we_are_hiring": "ESTAMOS CONTRATANDO"},
}


class CopyGenerator:
    def __init__(self, database: Database, template_engine: TemplateEngine,
                 variant_expander: VariantExpander, risk_manager: RiskManager):
        self.db = database
        self.tmpl = template_engine
        self.expander = variant_expander
        self.risk = risk_manager

    def generate(self, task: dict) -> dict:
        t0 = time.time()

        country_key = task["country"]
        cd = self.db.country_data(country_key)
        language = cd["language"]
        currency = cd["currency"]

        risk_level = self.risk.resolve(task.get("risk_level"))
        intensity = self.risk.intensity_for(risk_level)

        ab_strategy, ab_reason, recommended_style = _classify_ab(task)
        creative_style = task.get("creative_style") or recommended_style

        # Build variable pools
        salary_pool = self.db.salary_pool(country_key, intensity)
        salary_fmts = self.db.salary_formats(country_key)
        benefit_pool = self.db.benefit_pool(language, intensity)
        cta_pool = self.db.cta_pool(language, intensity)
        job_title_pool = self.db.job_title_pool(task["job_type"], language, intensity)
        hook_pool = self.db.hook_pool(language)

        variant_count = task.get("variant_count", 10)
        variants = self.expander.generate(
            {
                "salary_pool": salary_pool,
                "hook_pool": hook_pool,
                "cta_pool": cta_pool,
                "benefit_pool": benefit_pool,
                "job_title_pool": job_title_pool,
                "line_break_styles": LINE_BREAKS,
                "risk_level": risk_level,
                "ab_strategy": ab_strategy,
            },
            count=variant_count,
        )

        lang_code = self.db.lang_code(language)
        lb = LABELS.get(lang_code, LABELS["en"])

        task_descs = self.db.prompts.get("body_templates", {}).get("task_desc", {}).get(
            lang_code, ["Simple online tasks", "Review content from your phone"])

        date_str = time.strftime("%Y%m%d")
        filled_variants = []
        for i, v in enumerate(variants):
            salary_fmt = salary_fmts.get("format", "{amount}")
            salary_display = salary_fmt.replace("{amount}", v["salary"])

            benefits = v["benefits"]
            template_vars = {
                "job_title": v["job_title"],
                "country_common_name": cd.get("common_name", country_key),
                "country_common_name_upper": cd.get("common_name", country_key).upper(),
                "salary_display": salary_display,
                "large_salary_display": salary_display.upper(),
                "task_1": task_descs[i % len(task_descs)],
                "task_2": task_descs[(i + 1) % len(task_descs)],
                "task_3": task_descs[(i + 2) % len(task_descs)],
                "task_4": task_descs[(i + 3) % len(task_descs)],
                "task_summary": task_descs[i % len(task_descs)],
                "benefit_1": benefits[0] if len(benefits) > 0 else "",
                "benefit_2": benefits[1] if len(benefits) > 1 else "",
                "benefit_3": benefits[2] if len(benefits) > 2 else "",
                "benefit_4": benefits[3] if len(benefits) > 3 else "",
                "language": language,
                "age_requirement": "18",
                "cta_button": v["cta"],
                "cta_button_large": v["cta"].upper(),
                "whatsapp_link": task.get("whatsapp_link", "[WhatsApp Link]"),
                "urgency_text": v["hook"],
                "label_salary": lb["salary"],
                "label_position": lb["position"],
                "label_tasks": lb["tasks"],
                "label_benefits": lb["benefits"],
                "label_requirements": lb["requirements"],
                "label_recruitment": lb["recruitment"],
                "label_smartphone": lb["smartphone"],
                "label_internet": lb["internet"],
                "label_years_old": lb["years_old"],
                "label_apply_whatsapp": lb["apply_whatsapp"],
                "label_now_hiring_in": lb["now_hiring_in"],
                "label_we_are_hiring": lb["we_are_hiring"],
            }

            filled_text = self.tmpl.fill_from_style(creative_style, template_vars)
            found_forbidden = self.risk.check_forbidden(filled_text, language)

            vid = v["variant_id"]
            fv = {
                **v,
                "creative_id": creative_id(country_key, creative_style, risk_level, vid, date_str),
                "tags": variant_tags(country_key, creative_style, risk_level, vid,
                                     task["job_type"], ab_strategy, date_str),
                "headline": v["hook"],
                "body_copy": filled_text,
                "salary_display": salary_display,
                "cta_text": v["cta"],
                "full_ad_text": filled_text,
                "forbidden_words_found": found_forbidden,
            }
            filled_variants.append(fv)

        # LLM prompt text
        variant_specs = "\n".join(
            f"  {v['variant_id']}: {v['headline']} | {v['salary_display']} | {v['cta_text']}"
            for v in filled_variants[:5]
        )
        llm_prompt = f"""=== AD COPY GENERATION ===
COUNTRY: {country_key} | LANGUAGE: {language} | CURRENCY: {currency}
STYLE: {creative_style} | JOB TYPE: {task['job_type']} | RISK: {risk_level}

VARIANTS (first 5 of {len(filled_variants)}):
{variant_specs}

Paste these specs into Claude/Gemini with: prompts/copy_generation.txt
Output full ad copy in {language} for each variant as structured YAML.
"""

        duration_ms = int((time.time() - t0) * 1000)

        return {
            "run_metadata": {"agent": "copy_generator", "duration_ms": duration_ms},
            "task": task,
            "ab_strategy": ab_strategy,
            "ab_reason": ab_reason,
            "risk_level": risk_level,
            "creative_style": creative_style,
            "country_data": cd,
            "campaign_name": campaign_name(country_key, task["job_type"], creative_style, date_str),
            "country_code": creative_id(country_key, creative_style, risk_level, "v001", date_str).split("_")[0],
            "style_code": creative_id(country_key, creative_style, risk_level, "v001", date_str).split("_")[1],
            "risk_code": creative_id(country_key, creative_style, risk_level, "v001", date_str).split("_")[2],
            "variants": filled_variants,
            "llm_prompt_text": llm_prompt,
        }
