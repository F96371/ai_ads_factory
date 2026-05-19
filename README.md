# AI Ads Factory — Execution Compiler System

Production-grade TikTok Ads automation pipeline.

> TikTok Ads is NOT about making one perfect ad. It is a high-frequency creative variation system.

## Quick Start

```bash
pip install pyyaml

# From a JSON file:
python main.py task.json

# From stdin (pipe-friendly):
echo '{"country":"nigeria","job_type":"video_tasks","goal":"whatsapp_leads"}' | python main.py

# Interactive mode (enter JSON then Ctrl+Z / Ctrl+D):
python main.py
```

## Execution Flow

```
TASK JSON → AB Classification → Variable Selection → Copy Generation
→ Image Prompt Generation → Landing Page Generation → Upload Pack Assembly
→ /outputs/runs/{run_id}/
```

## Directory

```
ai_ads_factory/
├── main.py                   ← Entry point orchestrator
├── config.py                 ← Path constants
├── task_schema.json          ← TASK JSON input specification
├── README.md
│
├── database/                 ← YAML variable databases (8 files)
├── templates/                ← Creative style templates (4 files)
├── prompts/                  ← AI generation prompt templates (4 files)
│
├── agents/                   ← Agent execution layer
│   ├── copy_generator.py
│   ├── image_prompt_generator.py
│   ├── landing_page_generator.py
│   └── upload_pack_generator.py
│
├── tools/                    ← Utility modules
│   ├── data_loader.py        ← YAML database accessor
│   ├── template_engine.py    ← {variable} placeholder filler
│   ├── variant_expander.py   ← 10+ variant generator
│   ├── risk_manager.py       ← Risk level + forbidden word checker
│   ├── ab_classifier.py      ← A/B strategy auto-classification
│   ├── run_manager.py        ← run_id lifecycle + file I/O
│   └── feedback.py           ← feedback.json template + scoring
│
├── outputs/
│   └── runs/
│       └── {run_id}/         ← Per-run output
│           ├── copy/         ← variants.json + copy_prompts.txt
│           ├── images/       ← image_variants.json + image_prompts.txt
│           ├── landing_page/ ← page_variants.json
│           ├── upload/       ← campaign_structure.json
│           ├── logs/         ← execution_log.jsonl
│           └── feedback.json ← Metrics template (fill in after campaign)
│
├── uploads/                  ← Manual upload queue
└── analytics/                ← Performance tracking CSVs
```

## TASK JSON Format

```json
{
  "country": "nigeria",
  "job_type": "video_tasks",
  "goal": "whatsapp_leads",
  "creative_style": "task_style",
  "risk_level": "medium",
  "variant_count": 10
}
```

All optional fields have sensible defaults. See `task_schema.json` for full spec.

## Core Principle

**This is not a marketing template system.** It is an AI Ads Execution Compiler:

- Generate endlessly
- Test endlessly
- Evolve endlessly
- Reduce human thinking
- Increase output speed
- Scale creative production
