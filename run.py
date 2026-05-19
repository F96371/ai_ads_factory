#!/usr/bin/env python3
"""AI Ads Factory — TikTok recruitment ad production machine.

Usage:
  python run.py nigeria video_tasks
  python run.py kenya remote_tasks --risk aggressive --count 20
  python run.py task.json
  python run.py '{"country":"nigeria","job_type":"video_tasks"}'
  python run.py --batch --countries all --jobs video_tasks
  python run.py --list-countries
  python run.py --list-styles
"""

import sys, json, time, argparse
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from config import PROJECT_ROOT, RUNS_DIR
from tools.data_loader import Database
from tools.template_engine import TemplateEngine
from tools.risk_manager import RiskManager
from tools.variant_expander import VariantExpander
from tools.run_manager import RunManager
from agents.copy_generator import CopyGenerator
from agents.image_prompt_generator import ImagePromptGenerator
from agents.landing_page_generator import LandingPageGenerator
from agents.upload_pack_generator import UploadPackGenerator

# ── tiny AB classifier ──────────────────────────────────────────────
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

# ── core pipeline ───────────────────────────────────────────────────
def run_pipeline(task: dict, db: Database | None = None) -> tuple[Path, dict]:
    """Execute full pipeline for a single task. Returns (run_path, result_dict)."""
    db = db or Database()
    t0 = time.time()

    if task["country"] not in db.list_countries():
        raise ValueError(f"Unknown country '{task['country']}'")
    if task.get("job_type") not in ("video_tasks", "remote_tasks"):
        raise ValueError(f"Unknown job_type '{task['job_type']}'")

    task.setdefault("goal", "whatsapp_leads")
    task.setdefault("risk_level", "medium")
    task.setdefault("variant_count", 10)

    tmpl = TemplateEngine()
    risk = RiskManager(db)
    expander = VariantExpander()
    run_mgr = RunManager()

    copy_gen = CopyGenerator(db, tmpl, expander, risk)
    image_gen = ImagePromptGenerator(db, tmpl)
    landing_gen = LandingPageGenerator(db, tmpl)
    upload_gen = UploadPackGenerator(db)

    run_id, run_path = run_mgr.create_run(task.get("task_id"))

    ab_strategy, ab_reason, recommended_style = _classify_ab(task)
    task["ab_strategy"] = ab_strategy
    if "creative_style" not in task:
        task["creative_style"] = recommended_style

    cd = db.country_data(task["country"])

    print(f"  {task['country']:15s} | {task['job_type']:13s} | "
          f"risk={task['risk_level']:5s} | {task['creative_style']:20s} | "
          f"{task['variant_count']}v | {ab_strategy}-strat")

    # Agent 1 — Copy
    t1 = time.time()
    copy_out = copy_gen.generate(task)
    run_mgr.write_json(run_path, "copy", "variants.json", copy_out)
    # Copy-paste ready ad copy
    ad_copy_lines = []
    for v in copy_out["variants"]:
        ad_copy_lines.append(f"--- {v['variant_id']} | {v.get('creative_id', '')} ---")
        ad_copy_lines.append(v["full_ad_text"])
        ad_copy_lines.append("")
    run_mgr.write_text(run_path, "copy", "ad_copy.txt", "\n".join(ad_copy_lines))

    # Agent 2 — Images
    t2 = time.time()
    image_out = image_gen.generate(copy_out, task)
    run_mgr.write_json(run_path, "images", "image_variants.json", image_out)
    run_mgr.write_text(run_path, "images", "image_prompts.txt", image_out.get("aggregated_prompt_file", ""))

    # Agent 3 — Landing Pages
    t3 = time.time()
    landing_out = landing_gen.generate(copy_out, task)
    run_mgr.write_json(run_path, "landing_page", "page_variants.json", landing_out)
    # Copy-paste ready landing pages
    lp_lines = []
    for lp in landing_out["page_variants"]:
        lp_lines.append(f"--- {lp['variant_id']} ---")
        lp_lines.append(lp["landing_copy"])
        lp_lines.append("")
    run_mgr.write_text(run_path, "landing_page", "landing_pages.txt", "\n".join(lp_lines))

    # Agent 4 — Upload Pack
    t4 = time.time()
    upload_out = upload_gen.generate(copy_out, image_out, landing_out, task)
    run_mgr.write_json(run_path, "upload", "campaign_structure.json", upload_out)

    n_variants = len(copy_out["variants"])
    n_creatives = len(upload_out["campaign_structure"]["creatives"])
    n_adgroups = len(upload_out["campaign_structure"]["ad_groups"])

    # Feedback template — lightweight
    feedback = {
        "run_id": run_id,
        "created_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "country": task["country"],
        "job_type": task["job_type"],
        "creative_style": task["creative_style"],
        "risk_level": task["risk_level"],
        "ab_strategy": task["ab_strategy"],
        "variant_count": task["variant_count"],
        "output": {
            "copy_variants": n_variants,
            "image_prompts": len(image_out["image_prompts"]),
            "landing_pages": len(landing_out["page_variants"]),
            "ad_groups": n_adgroups,
            "creatives": n_creatives,
        },
        "metrics": {"ctr": None, "cvr": None, "approved": 0, "rejected": 0, "notes": ""},
    }
    run_mgr.write_json(run_path, ".", "feedback.json", feedback)

    total_s = round(time.time() - t0, 2)

    print(f"    -> {n_variants} variants, {n_creatives} creatives, "
          f"{n_adgroups} ad groups ({total_s}s)")
    _print_output_guide(run_path)

    result = {
        "status": "ok", "run_id": run_id, "run_path": str(run_path),
        "country": task["country"],
        "job_type": task["job_type"], "risk_level": task["risk_level"],
        "creative_style": task["creative_style"], "ab_strategy": ab_strategy,
        "variants": n_variants, "creatives": n_creatives,
        "time_s": total_s,
    }
    return run_path, result


def _print_output_guide(run_path: Path):
    """Print copy-paste workflow guide."""
    print(f"\n  Copy-paste ready files:")
    print(f"    {run_path}/copy/ad_copy.txt          → paste into TikTok")
    print(f"    {run_path}/images/image_prompts.txt  → paste into Gemini")
    print(f"    {run_path}/landing_page/landing_pages.txt → paste into LP builder")
    print(f"    {run_path}/feedback.json             → fill in after campaign")

# ── CLI ─────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="AI Ads Factory — TikTok recruitment ad production")
    parser.add_argument("input", nargs="*", help="country+job_type, JSON file, or inline JSON string")
    parser.add_argument("--batch", action="store_true", help="Batch mode: multiple countries/jobs")
    parser.add_argument("--countries", nargs="+", default=["nigeria"], help="Countries for batch (or 'all')")
    parser.add_argument("--jobs", nargs="+", default=["video_tasks"], help="Job types for batch (or 'all')")
    parser.add_argument("--risk", nargs="+", default=["medium"], help="Risk levels: safe medium aggressive extreme")
    parser.add_argument("--style", default="", help="Creative style override")
    parser.add_argument("--count", type=int, default=10, help="Variants per task (min 10)")
    parser.add_argument("--goal", default="whatsapp_leads", help="Campaign goal")
    parser.add_argument("--whatsapp", default="", help="WhatsApp link")
    parser.add_argument("--workers", type=int, default=4, help="Parallel workers for batch")
    parser.add_argument("--sequential", action="store_true", help="Run batch sequentially")
    parser.add_argument("--dry-run", action="store_true", help="Preview batch matrix without executing")
    parser.add_argument("--list-countries", action="store_true", help="List available countries")
    parser.add_argument("--list-jobs", action="store_true", help="List available job types")
    parser.add_argument("--list-styles", action="store_true", help="List available creative styles")

    args = parser.parse_args()
    db = Database()

    # ── list modes ──
    if args.list_countries:
        print("Available countries:")
        for c in db.list_countries():
            cd = db.country_data(c)
            print(f"  {c:20s}  {cd['language']:10s} {cd.get('currency',''):5s} {cd.get('salary_style','')}")
        return

    if args.list_jobs:
        print("Job types:\n  video_tasks   — Video Reviewer, Content Moderator\n  remote_tasks  — Online Assistant, Data Entry")
        return

    if args.list_styles:
        print("Creative styles:")
        for s in db.list_styles():
            sp = db.style_params(s)
            print(f"  {s:25s} — {sp.get('description', sp.get('name', ''))}")
        return

    # ── batch mode ──
    if args.batch:
        all_countries = db.list_countries()
        all_jobs = ["video_tasks", "remote_tasks"]
        countries = all_countries if args.countries == ["all"] else args.countries
        jobs = all_jobs if args.jobs == ["all"] else args.jobs

        for c in countries:
            if c not in all_countries:
                print(f"Unknown country: {c}. Valid: {all_countries}")
                sys.exit(1)

        risks = args.risk
        tasks_list = [(c, j, r) for c in countries for j in jobs for r in risks]

        print(f"BATCH — {len(tasks_list)} tasks ({len(countries)}×{len(jobs)}×{len(risks)})")

        if args.dry_run:
            for c, j, r in tasks_list:
                cd = db.country_data(c)
                print(f"  {c:15s} | {j:13s} | risk={r:5s}")
            print(f"\n{len(tasks_list)} tasks (dry run — not executed)")
            return

        results = []
        t0 = time.time()

        if args.sequential or len(tasks_list) == 1:
            for i, (c, j, r) in enumerate(tasks_list, 1):
                task = {"country": c, "job_type": j, "risk_level": r, "goal": args.goal,
                        "variant_count": args.count, "creative_style": args.style}
                if args.whatsapp:
                    task["whatsapp_link"] = args.whatsapp
                try:
                    _, result = run_pipeline(task, db)
                    results.append(result)
                except Exception as e:
                    results.append({"status": "error", "country": c, "job_type": j,
                                    "risk_level": r, "error": str(e)})
                    print(f"  [{i}/{len(tasks_list)}] {c} | {j} | ERROR: {e}")
        else:
            def _run_one(c, j, r):
                task = {"country": c, "job_type": j, "risk_level": r, "goal": args.goal,
                        "variant_count": args.count, "creative_style": args.style}
                if args.whatsapp:
                    task["whatsapp_link"] = args.whatsapp
                try:
                    _, result = run_pipeline(task, db)
                    return result
                except Exception as e:
                    return {"status": "error", "country": c, "job_type": j,
                            "risk_level": r, "error": str(e)}

            with ThreadPoolExecutor(max_workers=min(args.workers, len(tasks_list))) as ex:
                futures = {ex.submit(_run_one, c, j, r): (c, j, r) for c, j, r in tasks_list}
                for future in as_completed(futures):
                    result = future.result()
                    results.append(result)

        total_s = round(time.time() - t0, 1)
        ok = sum(1 for r in results if r["status"] == "ok")
        err = sum(1 for r in results if r["status"] == "error")
        print(f"\nBATCH DONE — {total_s}s | {ok} ok, {err} errors, {len(results)} total")
        return

    # ── single task mode ──
    if not args.input:
        # Try reading from stdin
        if not sys.stdin.isatty():
            raw = sys.stdin.read().strip()
            if raw:
                task = json.loads(raw)
                run_pipeline(task, db)
                return
        parser.print_help()
        sys.exit(1)

    raw = args.input[0]

    # JSON file?
    path = Path(raw)
    if path.exists() and path.suffix == ".json":
        with open(path, "r", encoding="utf-8") as f:
            task = json.load(f)
    # Inline JSON?
    elif raw.startswith("{"):
        task = json.loads(raw)
    # Country + job_type positional args
    elif len(args.input) >= 2:
        task = {
            "country": args.input[0],
            "job_type": args.input[1],
            "risk_level": args.risk[0] if args.risk else "medium",
            "goal": args.goal,
            "variant_count": args.count,
        }
        if args.style:
            task["creative_style"] = args.style
        if args.whatsapp:
            task["whatsapp_link"] = args.whatsapp
    else:
        print("Usage: python run.py <country> <job_type>")
        print("       python run.py <task.json>")
        print("       python run.py '{\"country\":\"nigeria\",...}'")
        print("       python run.py --batch --countries all --jobs all")
        sys.exit(1)

    run_pipeline(task, db)


if __name__ == "__main__":
    main()
