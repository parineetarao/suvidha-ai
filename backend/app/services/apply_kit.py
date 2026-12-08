"""
The application-preparation kit (v2) and the readiness check for one scheme.

We prepare; the government portal receives the application. Nothing here submits anything.

Privacy rules this module keeps:
  - /readiness is stateless and accepts only the eligibility facts in the kit's `needs`; any other key is refused.
  - Request bodies are never logged, and no value the user entered is passed to the LLM or to a translation:
    every translated text comes from the scheme, the archetypes or the fixed sentences below.
"""
import ipaddress
import json
import logging
import re
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import HTTPException

from app.services import apply_archetypes as arch
from app.services.candidate_filter import STATES_UTS, canonical_state, scheme_state_scope
from app.services.document_types import DOCUMENT_TYPES
from app.services.lazy_translate import ensure_translated, translate_texts
from app.services.match_spec import evaluate, normalize_profile
from app.services.vocab import CATEGORIES, FIELDS, LEVELS, OCCUPATION_GROUPS

logger = logging.getLogger(__name__)
KIT_VERSION = 2
PORTAL_FORMS_DIR = Path(__file__).resolve().parents[2] / "data" / "portal_forms"
MYSCHEME_HOME = "https://www.myscheme.gov.in/search"

# ---- official portals ----
_GOV_SUFFIXES = (".gov.in", ".nic.in", ".gov")
# Official sites outside the government domains. Keep this list short; every entry needs a human check
# against a government source (see reports/task8.md) before it is added.
GOV_ALLOWLIST = frozenset({
    "mudra.org.in",          # Micro Units Development & Refinance Agency (PM MUDRA Yojana)
    "jansamarth.in",         # Government of India credit-linked schemes portal
    "udyamimitra.in",        # SIDBI portal used for MUDRA and Stand-Up India applications
})


def is_government_domain(host):
    """True only for a plain host name that ends in a government domain or is on the reviewed list."""
    host = (host or "").strip().lower().rstrip(".")
    if not host or not re.fullmatch(r"[a-z0-9]([a-z0-9.-]*[a-z0-9])?", host) or ".." in host:
        return False                                   # also refuses user@host, ports, spaces and non-ASCII
    if any(label.startswith("xn--") for label in host.split(".")):
        return False                                   # look-alike letters
    try:
        ipaddress.ip_address(host)
        return False
    except ValueError:
        pass
    bare = host[4:] if host.startswith("www.") else host
    if bare in GOV_ALLOWLIST:
        return True
    return any(host.endswith(suffix) and len(host) > len(suffix) for suffix in _GOV_SUFFIXES)


def _https_host(url):
    """The host of a plain https URL, else None."""
    try:
        parts = urlsplit((url or "").strip())
        if parts.scheme != "https" or parts.username or parts.password or parts.port not in (None, 443):
            return None
        return (parts.hostname or "").lower() or None
    except ValueError:
        return None


def portal_info(application_url, source_url):
    """Where to send the citizen. `url` is set only when its host is a government domain."""
    url = (application_url or "").strip()
    host = _https_host(url)
    official = bool(host) and is_government_domain(host)
    source = (source_url or "").strip()
    source_host = _https_host(source)
    myscheme = source if source_host and source_host.endswith("myscheme.gov.in") else MYSCHEME_HOME
    return {
        "url": url if official else None,
        "host": host if official else None,
        "is_government_domain": official,
        "is_document": official and bool(re.search(r"\.pdf(\b|$)", urlsplit(url).path, re.I)),
        "source_url": source if source_host and is_government_domain(source_host) else None,
        "myscheme_url": myscheme,
    }


def load_portal_form(code):
    """The curated mapping in data/portal_forms/<code>.json, or None. A file that fails a check is ignored."""
    if not re.fullmatch(r"[a-z0-9_-]{1,50}", code or ""):
        return None
    path = PORTAL_FORMS_DIR / f"{code}.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    host = _https_host(data.get("portal_url")) if isinstance(data, dict) else None
    if not host or not is_government_domain(host) or not data.get("verified_on"):
        logger.warning("portal form for %s ignored: not a verified government portal", code)
        return None
    fields = [{"official_label": str(f["official_label"]), "maps_to": f.get("maps_to")}
              for f in data.get("fields") or [] if isinstance(f, dict) and f.get("official_label")]
    return {"portal_name": str(data.get("portal_name") or host), "portal_url": data["portal_url"], "host": host,
            "verified_on": str(data["verified_on"]), "steps": [str(x) for x in data.get("steps") or []],
            "fields": fields, "upload_specs": data.get("upload_specs") or []}


# ---- kit ----
def _scheme_kit():
    from app.api.v1 import scheme_kit          # late: that module imports this one
    return scheme_kit


def kit_english(s):
    """Everything the flow asks for one scheme, in English."""
    sk = _scheme_kit()
    base = sk._kit_english(s)
    spec = sk._spec(s)
    doc_types = [d["doc_type"] for d in base["documents"]]
    archetypes = arch.select_archetypes(spec, doc_types, s.name)
    documents = [{**d, "doc_type": d["doc_type"] if d["doc_type"] in DOCUMENT_TYPES else "other",
                  "prefills": list(arch.DOC_PREFILLS.get(d["doc_type"], []))} for d in base["documents"]]
    # facts the eligibility check compares but the older kit did not ask for
    needs = list(base["needs"])
    if scheme_state_scope(s) and "state" not in needs:
        needs.insert(0, "state")
    if spec.get("target_gender") and "gender" not in needs:
        needs.append("gender")
    if spec.get("levels"):
        needs.append("education_level")
    if spec.get("fields"):
        needs.append("field_of_study")
    profile_fields = [{**arch.PROFILE_FIELDS[k], "options": [dict(o) for o in arch.PROFILE_FIELDS[k]["options"]]}
                      for k in needs if k in arch.PROFILE_FIELDS]
    risks = [{"risk": str(r["risk"]), "fix": str(r["fix"])} for r in (s.rejection_risks or [])
             if isinstance(r, dict) and r.get("risk") and r.get("fix")]
    return {"archetypes": archetypes, "needs": [f["key"] for f in profile_fields], "documents": documents,
            "profile_fields": profile_fields, "scheme_questions": arch.questions_for(archetypes),
            "declarations": base["declarations"], "steps": base["steps"], "rejection_risks": risks}


def kit_response(db, s, lang):
    sk = _scheme_kit()
    if lang != "en":
        ensure_translated(db, [s], lang, fields=("name", "warning"))
    kit = kit_english(s)
    questions = kit["profile_fields"] + kit["scheme_questions"]
    groups = list(dict.fromkeys(q["group"] for q in kit["scheme_questions"]))
    # English first, then one translation call (cached) and the same order back
    texts = ([d["label"] for d in kit["documents"]]
             + [t for q in questions for t in (q["label_en"], q["why_en"])]
             + [o["label_en"] for q in questions for o in q["options"]]
             + [x["label"] for x in kit["declarations"]] + kit["steps"]
             + [t for r in kit["rejection_risks"] for t in (r["risk"], r["fix"])]
             + [arch.GROUP_LABELS_EN[g] for g in groups] + arch.NEVER_SENT_EN)
    out = iter(translate_texts(texts, lang))
    for d in kit["documents"]:
        d["label_en"], d["label"] = d["label"], next(out)
    for q in questions:
        q["label"], q["why"] = next(out), next(out)
    for q in questions:
        for o in q["options"]:
            o["label"] = next(out)
    for x in kit["declarations"]:
        x["label_en"], x["label"] = x["label"], next(out)
    steps = [next(out) for _ in kit["steps"]]
    risks = [{"risk": next(out), "fix": next(out)} for _ in kit["rejection_risks"]]
    group_labels = {g: next(out) for g in groups}
    never_sent = [next(out) for _ in arch.NEVER_SENT_EN]
    for q in kit["profile_fields"]:
        if q["key"] == "state":              # names of states stay as they are; /readiness expects them in English
            q["options"] = [{"value": name, "label_en": name, "label": name} for name in sorted(STATES_UTS)]
    return {
        "kit_version": KIT_VERSION, "scheme_code": s.scheme_code, "scheme_id": str(s.id),
        "name": sk._pick(s, lang, "name"), "name_en": s.name, "language": lang,
        "archetypes": kit["archetypes"], "needs": kit["needs"], "documents": kit["documents"],
        "profile_fields": kit["profile_fields"], "scheme_questions": kit["scheme_questions"],
        "groups": group_labels, "declarations": kit["declarations"], "steps": steps,
        "warning": sk._pick(s, lang, "warning"), "rejection_risks": risks,
        "portal": portal_info(s.application_url, s.source_url),
        "portal_form": load_portal_form(s.scheme_code),
        "privacy": {
            "sent": [{"field": "scheme_code", "purpose": "to load this scheme", "sensitivity": "normal"},
                     {"field": "language", "purpose": "to answer in your language", "sensitivity": "normal"}]
                    + [{"field": f["key"], "label": f["label"], "purpose": f["why"], "sensitivity": f["sensitivity"]}
                       for f in kit["profile_fields"]],
            "never_sent": never_sent,
            "stored_on_server": False,
        },
    }


# ---- readiness ----
_GENDERS = ("female", "male", "other")


def _number(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not lo <= value <= hi:
        raise ValueError
    return float(value)


def _choice(allowed):
    def check(value):
        if value not in allowed:
            raise ValueError
        return value
    return check


def _state(value):
    state = canonical_state(value) if isinstance(value, str) else None
    if not state:
        raise ValueError
    return state


def _flag(value):
    if not isinstance(value, bool):
        raise ValueError
    return value


_VALUE_CHECKS = {
    "state": _state, "age": lambda v: _number(v, 0, 120), "gender": _choice(_GENDERS),
    "annual_income": lambda v: _number(v, 0, 10 ** 9), "category": _choice(CATEGORIES),
    "is_widow": _flag, "is_bpl": _flag, "disability_percentage": lambda v: _number(v, 0, 100),
    "occupation_group": _choice(OCCUPATION_GROUPS),
    "education_level": _choice(LEVELS), "field_of_study": _choice(FIELDS),
}


def _refuse(what, count):
    # the message names neither the keys nor the values: both come from the request
    raise HTTPException(status_code=422, detail={"error": what, "count": count})


def clean_profile(profile, needs):
    """Only the kit's needs, with closed values. A missing or null field means "prefer not to say"."""
    extra = [k for k in profile if k not in needs]
    if extra:
        _refuse("fields_not_needed_for_this_scheme", len(extra))
    clean = {}
    for key, value in profile.items():
        if value is None:
            continue
        try:
            clean[key] = _VALUE_CHECKS[key](value)
        except (ValueError, KeyError, TypeError):
            _refuse("invalid_value", 1)
    return clean


def _matcher_profile(p):
    og = p.get("occupation_group")
    return {
        "age": p.get("age"), "state": p.get("state"), "gender": p.get("gender"),
        "income_annual_inr": p.get("annual_income"), "categories": [p["category"]] if p.get("category") else [],
        "disability_percentage": p.get("disability_percentage"),
        "is_bpl": p.get("is_bpl"), "is_widow": p.get("is_widow"), "occupation_group": og,
        "education_level": p.get("education_level"), "field_of_study": p.get("field_of_study"),
        "is_student": (og == "student") if og else None, "is_farmer": (og == "farmer") if og else None,
    }


FIX_EN = {
    "eligibility": "Read the official rules before you spend time on this. You can still continue.",
    "profile": "Add this in the profile step, or check the rule with the office.",
    "document_missing": "Scan it in the documents step, or see where to get it.",
    "document_unclear": "Scan it again in good light, flat and without glare.",
    "question": "Answer it in the scheme questions step so that it is on your answer sheet.",
    "declaration": "Tick it in the scheme questions step if it is true for you.",
}


def readiness_response(s, body, lang):
    """Score from the eligibility facts, the document statuses and the counts of what was answered."""
    sk = _scheme_kit()
    kit = kit_english(s)
    spec = sk._spec(s)
    doc_keys = {d["key"] for d in kit["documents"]}
    question_keys = {q["key"] for q in kit["scheme_questions"]}
    decl_keys = {x["key"] for x in kit["declarations"]}
    profile = clean_profile(body.profile, kit["needs"])
    for given, allowed in ((body.documents, doc_keys), (body.answered, question_keys), (body.confirmations, decl_keys)):
        extra = [k for k in given if k not in allowed]
        if extra:
            _refuse("unknown_keys", len(extra))

    ev = (evaluate(spec, normalize_profile(_matcher_profile(profile)), scheme_state_scope(s))
          if spec else dict(sk._BLANK_EV))
    unknown = [u for u in dict.fromkeys(ev["core_unknown"] + ev["sec_unknown"])
               if u not in ev.get("group_labels", ())]

    scores = {d["key"]: max(0.0, min(100.0, float(body.documents.get(d["key"]) or 0))) for d in kit["documents"]}
    docs_avg = (sum(scores.values()) / len(scores) / 100.0) if scores else 1.0
    answered = set(body.answered)
    unanswered = [q for q in kit["scheme_questions"] if q["key"] not in answered]
    unticked = [x for x in kit["declarations"] if not body.confirmations.get(x["key"])]
    total = len(kit["scheme_questions"]) + len(kit["declarations"])
    details_share = ((total - len(unanswered) - len(unticked)) / total) if total else 1.0

    if ev["excluded"]:
        factor, status = 0.0, "not_eligible"
    elif unknown:
        factor, status = 0.6, "check_eligibility"
    else:
        factor = 1.0
        status = "likely_match" if (spec and not unticked) else "check_eligibility"
    score = round(50 * docs_avg + 30 * factor + 20 * details_share)
    if ev["excluded"]:
        score = min(score, 30)
    level = "not_eligible" if ev["excluded"] else ("ready" if score >= 80 else ("almost" if score >= 50 else "not_ready"))

    issues = [("eligibility", None, f"You may not be eligible: {v}", "eligibility") for v in ev["violations"]]
    issues += [("profile", None, f"Not known yet: {u}", "profile") for u in unknown]
    for d in kit["documents"]:
        if scores[d["key"]] <= 0:
            issues.append(("document", d["key"], f"Not checked yet: {d['label']}", "document_missing"))
        elif scores[d["key"]] < 60:
            issues.append(("document", d["key"], f"Unclear scan: {d['label']}", "document_unclear"))
    issues += [("question", q["key"], f"Not answered: {q['label_en']}", "question") for q in unanswered]
    issues += [("declaration", x["key"], f"Not confirmed: {x['label']}", "declaration") for x in unticked]

    fixes = list(dict.fromkeys(i[3] for i in issues))
    out = iter(translate_texts([i[2] for i in issues] + [FIX_EN[f] for f in fixes], lang))
    texts = [next(out) for _ in issues]
    fix_text = {f: next(out) for f in fixes}
    return {
        "score": score, "level": level, "status": status,
        "breakdown": {"documents": round(docs_avg * 100), "eligibility": round(factor * 100),
                      "details": round(details_share * 100)},
        "eligibility": {"matched_count": len(ev["matched"]), "unknown_count": len(unknown),
                        "violation_count": len(ev["violations"])},
        "issues": [{"kind": kind, "key": key, "text": text, "fix": fix_text[fix]}
                   for (kind, key, _, fix), text in zip(issues, texts)],
    }
