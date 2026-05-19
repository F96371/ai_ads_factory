"""Lightweight creative ID functions — no classes, just string formatting."""

from datetime import datetime

COUNTRY_CODE = {
    "switzerland": "ch", "germany": "de", "austria": "at",
    "nigeria": "ng", "kenya": "ke", "ghana": "gh",
    "south_africa": "za", "philippines": "ph", "india": "in",
    "brazil": "br", "mexico": "mx",
    "france": "fr", "uk": "gb", "usa": "us",
}

STYLE_CODE = {
    "official_hr": "hr", "task_style": "task",
    "ugc_style": "ugc", "announcement_style": "ann",
}

RISK_CODE = {"safe": "s", "medium": "m", "aggressive": "agg", "extreme": "x"}

JOB_CODE = {"video_tasks": "vt", "remote_tasks": "rt"}


def creative_id(country: str, style: str, risk: str, variant_id: str,
                date_str: str | None = None) -> str:
    """Short machine-readable ID: ng_task_m_v001_20260519"""
    date_str = date_str or datetime.now().strftime("%Y%m%d")
    cc = COUNTRY_CODE.get(country, country[:2].lower())
    sc = STYLE_CODE.get(style, style[:4].lower())
    rc = RISK_CODE.get(risk, risk[0].lower())
    return f"{cc}_{sc}_{rc}_{variant_id}_{date_str}"


def variant_tags(country: str, style: str, risk: str, variant_id: str,
                 job_type: str = "", ab_strategy: str = "",
                 date_str: str | None = None) -> dict:
    """Flat tag dict for one variant."""
    date_str = date_str or datetime.now().strftime("%Y%m%d")
    cc = COUNTRY_CODE.get(country, country[:2].lower())
    sc = STYLE_CODE.get(style, style[:4].lower())
    rc = RISK_CODE.get(risk, risk[0].lower())
    tags = {
        "creative_id": creative_id(country, style, risk, variant_id, date_str),
        "country_code": cc, "country": country,
        "style_code": sc, "style": style,
        "risk_code": rc, "risk": risk,
        "variant": variant_id, "date": date_str,
    }
    if job_type:
        tags["job_type_code"] = JOB_CODE.get(job_type, "")
        tags["job_type"] = job_type
    if ab_strategy:
        tags["ab_strategy"] = ab_strategy.upper()
    return tags


def campaign_name(country: str, job_type: str, style: str,
                  date_str: str | None = None) -> str:
    """Campaign-level name: NG_VT_TASK_20260519"""
    date_str = date_str or datetime.now().strftime("%Y%m%d")
    cc = COUNTRY_CODE.get(country, country[:2].lower()).upper()
    jc = JOB_CODE.get(job_type, "").upper()
    sc = STYLE_CODE.get(style, style[:4].lower()).upper()
    return "_".join(p for p in [cc, jc, sc, date_str] if p)


def ad_group_name(country: str, risk: str, first_id: str, last_id: str) -> str:
    """Ad group name: AG_ng_m_v001_v005"""
    cc = COUNTRY_CODE.get(country, country[:2].lower())
    rc = RISK_CODE.get(risk, risk[0])
    return f"AG_{cc}_{rc}_{first_id}_{last_id}"
