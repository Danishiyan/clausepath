"""Web pages for non-developers: the same assessment and law search as the API, as plain HTML.

Answers travel in the page link (GET), so a result can be shared or bookmarked and
nothing is stored. The questionnaire has no text boxes, so no personal data can be entered there.
The search page has one. It uses POST, so a question never appears in a link or the access log.
"""

import re
from collections import OrderedDict
from pathlib import Path
from urllib.parse import parse_qs, urlencode

from fastapi import APIRouter, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from src.corpus import Passage
from src.rules.models import Answer, Finding, ResultState
from src.service import QUESTION_LENGTH, knowledge, run_assessment, search_law

router = APIRouter(include_in_schema=False)
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")

JURISDICTIONS = OrderedDict([("EU", "EU AI Act"), ("LK", "Sri Lanka PDPA")])

STATE_LABELS = {
    ResultState.APPLIES: "Applies",
    ResultState.REQUIRES_HUMAN_REVIEW: "Needs a human review",
    ResultState.INSUFFICIENT_INFORMATION: "Need more information",
    ResultState.NOT_COVERED: "Not covered by ClausePath yet",
    ResultState.DOES_NOT_APPLY: "Does not apply",
}
# Most important first: what the user must act on, then open questions, then the rest.
STATE_ORDER = list(STATE_LABELS)
STAGES = ["design", "build", "deploy", "monitor"]
LAW_NAMES = {
    "eu-aia": "EU AI Act",
    "lk-pdpa": "PDPA",
    "lk-pdpa-amd-2025": "PDPA Amendment Act (No. 22 of 2025)",
}
# A numbered item that follows ":", ";", a dash or a full stop starts a new line on screen.
LIST_ITEM = re.compile(r"(?:(?<=[:;.\u2013\u2014-])|(?<=; or)|(?<=; and)) (?=\(\w{1,4}\) )")

# Persona #1 from the paper assessment: a Colombo support chatbot for customers in the EU
# that sends chat text to a foreign LLM API. Every question answered.
EXAMPLE = {
    "is_ai_system": "yes",
    "offered_under_own_name": "yes",
    "used_under_own_authority": "yes",
    "established_in_eu": "no",
    "placed_on_eu_market": "yes",
    "output_used_in_eu": "yes",
    "interacts_directly_with_people": "yes",
    "ai_obvious_to_user": "no",
    "authorised_for_criminal_law": "no",
    "generates_synthetic_content": "yes",
    "emotion_or_biometric_categorisation": "no",
    "risk_signal": "no",
    "staff_operate_system": "yes",
    "processes_personal_data": "yes",
    "processing_in_sri_lanka": "yes",
    "domiciled_in_sri_lanka": "yes",
    "incorporated_in_sri_lanka": "yes",
    "offers_to_people_in_sri_lanka": "no",
    "monitors_people_in_sri_lanka": "no",
    "decides_purpose_and_means": "yes",
    "uses_processors": "yes",
    "data_leaves_sri_lanka": "yes",
}

# The pages load nothing from other sites, so a strict policy costs nothing.
SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; "
    "form-action 'self'; base-uri 'none'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}


def render(request: Request, name: str, status: int = 200, **context) -> HTMLResponse:
    response = templates.TemplateResponse(request, name, context, status_code=status)
    response.headers.update(SECURITY_HEADERS)
    return response


def read_answers(request: Request) -> tuple[dict[str, Answer], list[str]]:
    """Answers for known questions from the link. Unrelated parameters are ignored."""
    catalogue = knowledge().catalogue
    answers, bad = {}, []
    for fact_id in catalogue.ids:
        value = request.query_params.get(fact_id)
        if value is None:
            continue
        try:
            answers[fact_id] = Answer(value)
        except ValueError:
            bad.append(fact_id)
    return answers, sorted(bad)


def question_groups(answers: dict[str, Answer]) -> list[dict]:
    """Questions grouped by law, in catalogue order, with the current answer."""
    catalogue = knowledge().catalogue
    groups = []
    for code, label in JURISDICTIONS.items():
        facts = [f for f in catalogue.facts if code in f.jurisdictions]
        groups.append(
            {
                "label": label,
                "facts": [
                    {"fact": f, "answer": answers.get(f.id, Answer.UNKNOWN).value} for f in facts
                ],
            }
        )
    return groups


def passage_view(passage: Passage) -> dict:
    """A passage laid out for reading. Only line breaks are added; the words stay the same."""
    return {
        "label": f"{LAW_NAMES[passage.source_id]} {passage.ref}",
        "title": passage.title,
        "text": LIST_ITEM.sub("\n", passage.text),
        "page": passage.page,
        "url": passage.url,
        "amended": bool(passage.amended_by),
    }


def finding_cards(findings: list[Finding], answers: dict[str, Answer]) -> list[dict]:
    """Findings grouped by law, most important first, with plain-language details."""
    catalogue, sources, rulesets, corpus = knowledge()
    titles = {r.id: r.title for rs in rulesets for r in rs.rules}
    urls = {s.id: s.url for s in sources.sources}
    questions = {f.id: f.question for f in catalogue.facts}
    groups = []
    for code, label in JURISDICTIONS.items():
        cards = []
        ordered = sorted(
            (f for f in findings if f.jurisdiction == code),
            key=lambda f: STATE_ORDER.index(f.state),
        )
        for f in ordered:
            if f.pending_commencement:
                timing = "No start date has been set yet"
            elif f.applies_from and f.in_operation:
                timing = f"In force since {f.applies_from:%d %b %Y}"
            elif f.applies_from:
                timing = f"Starts {f.applies_from:%d %b %Y}"
            else:
                timing = None
            tasks = OrderedDict((s, []) for s in STAGES)
            for t in f.tasks:
                tasks[t.stage.value].append(t.text)
            cards.append(
                {
                    "finding": f,
                    "title": titles.get(f.rule_id, f.rule_id),
                    "state_label": STATE_LABELS[f.state],
                    "state_class": f.state.value.lower(),
                    "source_url": urls.get(f.source_id),
                    "timing": timing,
                    "missing": [(m, questions.get(m, m)) for m in f.missing_facts],
                    "law": [passage_view(corpus[i]) for i in f.evidence],
                    "tasks": [(s, texts) for s, texts in tasks.items() if texts],
                }
            )
        counts = [
            (STATE_LABELS[s], s.value.lower(), sum(c["finding"].state is s for c in cards))
            for s in STATE_ORDER
        ]
        groups.append({"code": code, "label": label, "cards": cards, "counts": counts})
    return groups


def answers_query(answers: dict[str, Answer]) -> str:
    return urlencode({k: v.value for k, v in sorted(answers.items())})


@router.get("/", response_class=HTMLResponse)
def form_page(request: Request) -> HTMLResponse:
    """The questionnaire, prefilled from the link when the user comes back to edit."""
    answers, bad = read_answers(request)
    return render(
        request,
        "form.html",
        groups=question_groups(answers),
        error="Some answers in the link were not yes, no or unknown." if bad else None,
        example_query=urlencode({**EXAMPLE, "confirm": "yes"}),
    )


@router.get("/check", response_class=HTMLResponse)
def check_page(request: Request) -> HTMLResponse:
    """Run the assessment for confirmed answers and show the findings."""
    answers, bad = read_answers(request)
    if bad:
        return render(
            request,
            "form.html",
            status=400,
            groups=question_groups(answers),
            error="Some answers in the link were not yes, no or unknown: " + ", ".join(bad),
            example_query=urlencode({**EXAMPLE, "confirm": "yes"}),
        )
    if request.query_params.get("confirm") != "yes":
        return render(
            request,
            "form.html",
            status=422,
            groups=question_groups(answers),
            error="Please review your answers and tick the confirmation box.",
            example_query=urlencode({**EXAMPLE, "confirm": "yes"}),
        )
    result = run_assessment(answers)
    view = "compare" if request.query_params.get("view") == "compare" else "law"
    query = answers_query(answers)
    return render(
        request,
        "results.html",
        result=result,
        groups=finding_cards(result.findings, answers),
        view=view,
        edit_link=f"/?{query}",
        law_link=f"/check?{query}&confirm=yes",
        compare_link=f"/check?{query}&confirm=yes&view=compare",
        answered=len(answers),
        total=len(knowledge().catalogue.facts),
    )


MAX_FORM_BYTES = 4096


def search_page(request: Request, status: int = 200, **context) -> HTMLResponse:
    values = {"question": "", "jurisdiction": "", "error": None, "hits": None, "method": None}
    return render(
        request,
        "search.html",
        status=status,
        jurisdictions=JURISDICTIONS,
        max_length=QUESTION_LENGTH[1],
        **{**values, **context},
    )


@router.get("/search", response_class=HTMLResponse)
def search_form(request: Request) -> HTMLResponse:
    return search_page(request)


@router.post("/search", response_class=HTMLResponse)
async def search_results(request: Request) -> HTMLResponse:
    """Show the passages closest to the question. Reads the form without storing it."""
    body = b""
    async for part in request.stream():
        body += part
        if len(body) > MAX_FORM_BYTES:
            return search_page(request, status=413, error="That question is too long.")
    form = parse_qs(body.decode("utf-8", errors="replace"))
    question = form.get("question", [""])[0].strip()
    jurisdiction = form.get("jurisdiction", [""])[0]
    shown = {"question": question, "jurisdiction": jurisdiction}
    shortest, longest = QUESTION_LENGTH
    if not shortest <= len(question) <= longest:
        message = f"Please write a question of {shortest} to {longest} characters."
        return search_page(request, status=422, error=message, **shown)
    if jurisdiction and jurisdiction not in JURISDICTIONS:
        return search_page(request, status=422, error="Please choose a law from the list.", **shown)
    # The model needs some CPU time, so it runs in a worker thread and other visitors don't wait.
    found = await run_in_threadpool(search_law, question, jurisdiction or None)
    hits = [
        {
            "passage": passage_view(r.passage),
            "amendments": [passage_view(a) for a in r.amendments],
        }
        for r in found.results
    ]
    return search_page(request, hits=hits, method=found.method, **shown)
