"""Agent 4: Upload Pack Assembler — builds campaign structure and ad groups."""

import time

from tools.data_loader import Database
from tools.naming import creative_id, campaign_name, ad_group_name, RISK_CODE


class UploadPackGenerator:
    def __init__(self, database: Database):
        self.db = database

    def generate(self, copy_output: dict, image_output: dict, landing_output: dict, task: dict) -> dict:
        t0 = time.time()

        country_key = task["country"]
        cd = copy_output.get("country_data", self.db.country_data(country_key))
        creative_style = copy_output["creative_style"]
        ab_strategy = copy_output["ab_strategy"]
        risk_level = copy_output["risk_level"]

        copy_variants = copy_output["variants"]
        image_prompts = image_output["image_prompts"]
        page_variants = landing_output["page_variants"]

        cname = campaign_name(country_key, task["job_type"], creative_style)

        # Segment variants by risk_level into ad groups
        ad_groups_map: dict[str, list[str]] = {}
        for v in copy_variants:
            rl = v.get("risk_level", risk_level)
            ad_groups_map.setdefault(rl, []).append(v["variant_id"])

        account_map = {
            "safe": "main_account", "medium": "test_account",
            "aggressive": "aggressive_account", "extreme": "burner_account",
        }

        ad_group_list = []
        for rl, variant_ids in ad_groups_map.items():
            ag_name = ad_group_name(country_key, rl, variant_ids[0], variant_ids[-1])
            ad_group_list.append({
                "ad_group_name": ag_name,
                "risk_level": rl,
                "risk_code": RISK_CODE.get(rl, rl[0]),
                "variant_ids": variant_ids,
                "variant_count": len(variant_ids),
                "target_account": account_map.get(rl, "test_account"),
            })

        # Build creatives
        creatives = []
        for i, v in enumerate(copy_variants):
            img_prompt = image_prompts[i] if i < len(image_prompts) else None
            lp = page_variants[i] if i < len(page_variants) else None
            cid = v.get("creative_id", creative_id(
                country_key, creative_style, risk_level, v["variant_id"]))

            creatives.append({
                "creative_id": cid,
                "variant_id": v["variant_id"],
                "tags": v.get("tags", {}),
                "copy_text": v.get("full_ad_text", ""),
                "headline": v.get("headline", ""),
                "cta": v.get("cta_text", v.get("cta", "")),
                "image_prompt_ref": img_prompt["gemini_prompt"][:200] + "..." if img_prompt else "",
                "landing_page_ref": lp["headline"] if lp else "",
                "risk_level": v.get("risk_level", risk_level),
                "ab_strategy": v.get("ab_strategy", ab_strategy),
            })

        duration_ms = int((time.time() - t0) * 1000)

        return {
            "run_metadata": {"agent": "upload_pack_generator", "duration_ms": duration_ms},
            "campaign_name": cname,
            "campaign_structure": {
                "campaign": {
                    "name": cname,
                    "objective": task.get("goal", "whatsapp_leads"),
                    "country": country_key,
                    "language": cd["language"],
                },
                "ad_groups": ad_group_list,
                "creatives": creatives,
            },
            "upload_instructions": {
                "creative_count": len(creatives),
                "ad_group_count": len(ad_group_list),
                "grouping": "by risk_level",
                "account_allocation": account_map,
                "steps": [
                    f"1. Create campaign: {cname}",
                    "2. Create ad groups per risk level",
                    "3. Upload creatives to corresponding ad groups",
                    "4. Set WhatsApp redirect for each creative",
                    "5. Review and submit",
                ],
            },
        }
