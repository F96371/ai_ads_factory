"""Variant expansion engine — generates 10+ controlled ad copy variants.

Rotates Level 1 (salary, hook), Level 2 (cta, job_title, benefits),
and Level 3 (line_breaks) variables while preserving core structure.
"""

import random


class VariantExpander:
    def __init__(self, seed: int | None = None):
        self.rng = random.Random(seed)

    def generate(self, variable_pools: dict, count: int = 10) -> list[dict]:
        count = max(count, 10)
        salary_pool = variable_pools.get("salary_pool", ["Competitive"])
        hook_pool = variable_pools.get("hook_pool", {})
        salary_hooks = hook_pool.get("salary_first", ["Earn {salary}"])
        question_hooks = hook_pool.get("question", ["Looking for a remote job?"])
        urgency_hooks = hook_pool.get("urgency", ["Limited positions available"])

        cta_pool = variable_pools.get("cta_pool", ["Apply Now"])
        benefit_pool = variable_pools.get("benefit_pool", ["Flexible hours"])
        job_title_pool = variable_pools.get("job_title_pool", ["Online Assistant"])
        line_breaks = variable_pools.get("line_break_styles", [{"name": "bullet", "value": "\n- "}])
        risk_level = variable_pools.get("risk_level", "medium")
        ab_strategy = variable_pools.get("ab_strategy", "A")

        variants = []
        for i in range(count):
            salary = salary_pool[i % len(salary_pool)]

            # Rotate hook types every 3 variants
            if i % 3 == 0:
                hook = salary_hooks[i % len(salary_hooks)].replace("{salary}", salary)
                impact = "L1"
            elif i % 3 == 1:
                hook = question_hooks[i % len(question_hooks)].replace("{salary}", salary)
                impact = "L1"
            else:
                hook = urgency_hooks[i % len(urgency_hooks)].replace("{salary}", salary)
                impact = "L2"

            cta = cta_pool[i % len(cta_pool)]
            job_title = job_title_pool[i % len(job_title_pool)]

            # Pick 4 benefits cycling
            benefit_start = (i * 3) % len(benefit_pool)
            num_benefits = min(4, len(benefit_pool))
            benefits = [benefit_pool[(benefit_start + j) % len(benefit_pool)] for j in range(num_benefits)]

            # L3 — line break style variation
            lb = line_breaks[i % len(line_breaks)]
            lb_char = lb.get("value", "\n- ") if isinstance(lb, dict) else str(lb)

            variants.append({
                "variant_id": f"v_{i+1:03d}",
                "impact_level": impact,
                "salary": salary,
                "hook": hook,
                "cta": cta,
                "job_title": job_title,
                "benefits": benefits,
                "line_break_style": lb_char,
                "risk_level": risk_level,
                "ab_strategy": ab_strategy,
            })

        # Ensure at least 2 L1 variants
        l1_count = sum(1 for v in variants if v["impact_level"] == "L1")
        if l1_count < 2:
            for v in variants:
                if v["impact_level"] == "L2":
                    v["impact_level"] = "L1"
                    l1_count += 1
                    if l1_count >= 2:
                        break

        return variants
