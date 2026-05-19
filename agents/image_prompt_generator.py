"""Agent 2: Image Prompt Compiler — generates Gemini-ready image prompts per variant."""

import time

from tools.data_loader import Database
from tools.template_engine import TemplateEngine


class ImagePromptGenerator:
    def __init__(self, database: Database, template_engine: TemplateEngine):
        self.db = database
        self.tmpl = template_engine

    def generate(self, copy_output: dict, task: dict) -> dict:
        t0 = time.time()

        country_key = task["country"]
        cd = copy_output.get("country_data", self.db.country_data(country_key))
        language = cd["language"]
        creative_style = copy_output["creative_style"]
        variants = copy_output["variants"]

        style_params = self.db.style_params(creative_style)
        color_theme = self.db.color_theme(creative_style, country_key)
        style_prompt_text = self.db.style_prompt_text(creative_style)
        image_defaults = self.db.styles.get("image_gen_defaults", {})

        image_prompts = []
        for v in variants:
            benefit_1 = v["benefits"][0] if len(v["benefits"]) > 0 else ""
            benefit_2 = v["benefits"][1] if len(v["benefits"]) > 1 else ""
            benefit_3 = v["benefits"][2] if len(v["benefits"]) > 2 else ""

            prompt = self._build_single_prompt(
                country_key, language, creative_style,
                color_theme, v["job_title"], v["salary_display"],
                v["cta_text"], [benefit_1, benefit_2, benefit_3],
                style_prompt_text, image_defaults
            )

            image_prompts.append({
                "variant_id": v["variant_id"],
                "gemini_prompt": prompt,
                "style_used": creative_style,
                "technical_params": {
                    "platform": image_defaults.get("platform", "TikTok"),
                    "ratio": image_defaults.get("ratio", "9:16"),
                    "resolution": image_defaults.get("resolution", "1080x1920"),
                    "format": image_defaults.get("format", "png"),
                },
            })

        aggregated = self._build_aggregated(
            country_key, language, creative_style, color_theme,
            image_prompts, style_prompt_text
        )

        duration_ms = int((time.time() - t0) * 1000)

        return {
            "run_metadata": {"agent": "image_prompt_generator", "duration_ms": duration_ms},
            "style_params": style_params,
            "color_theme": color_theme,
            "image_prompts": image_prompts,
            "aggregated_prompt_file": aggregated,
        }

    def _build_single_prompt(self, country, language, style, color_theme,
                             job_title, salary, cta, benefits, style_desc, defaults) -> str:
        color_str = " and ".join(color_theme)
        benefit_lines = "\n".join(f"   - {b}" for b in benefits if b)

        return f"""Generate a {defaults.get('ratio', '9:16')} TikTok recruitment poster.

Country: {country}
Style: {style_desc}
Color theme: {color_str}
Language: {language}

Background: Clean, mobile-first composition
Typography: Bold clean sans-serif, headline 56pt, body 28pt
Layout: Centered, top to bottom flow

Elements:
1. Top: Country label + recruitment notice in grey
2. Center-Top: "{job_title}" in bold
3. Center: Large highlighted box with "{salary}" in bold white
4. Center-Bottom: Benefits in clean list:
{benefit_lines}
5. Bottom: "{cta}" button, rounded, high contrast
6. Footer: WhatsApp link in small text

Composition: {style_desc}
Mobile-first: all text readable at arm's length
No photographs of people, pure typographic design
"""

    def _build_aggregated(self, country, language, style, color_theme,
                          image_prompts, style_desc) -> str:
        header = f"""=== GEMINI IMAGE PROMPTS — COPY-PASTE READY ===
Country: {country} | Language: {language}
Style: {style} | Colors: {', '.join(color_theme)}
Style guidance: {style_desc}
Total prompts: {len(image_prompts)}

PASTE EACH PROMPT BELOW INTO GEMINI IMAGE GENERATION:
======================================================

"""
        body = "\n---\n".join(
            f"[{p['variant_id']}]\n{p['gemini_prompt']}" for p in image_prompts
        )
        return header + body
