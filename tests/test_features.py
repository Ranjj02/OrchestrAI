import io
import re

import pytest
from bson import ObjectId
from openpyxl import Workbook
from reportlab.pdfgen.canvas import Canvas

from app.agents.specialists import scenario_metrics
from app.config import settings
from app.database import db
from app.services.evidence import evidence_score
from app.services.files import FileLibrary, UnreadableFile, extract
from app.services.llm import RawResponse
from app.services.source_quality import classify
from app.services.sources import cited_sentences
from tests.conftest import browser, sign_up
from tests.fake_llm import FINDINGS, REPORT

# --- source quality ---------------------------------------------------------

@pytest.mark.parametrize("host, kind", [
    ("rbi.gov.in", "official"), ("www.ox.ac.uk", "official"), ("about.gov.example.com", "web"),
    ("economictimes.indiatimes.com", "news"), ("in.linkedin.com", "social"), ("medium.com", "social"),
    ("notlinkedin.com", "web"), ("x.com", "social"), ("netflix.com", "web"),
])
def test_classify(host, kind):
    assert classify(host) == kind


def test_weak_sources_give_a_lower_score():
    def score(kind, publishers):
        sources = [{"n": i, "publisher": p, "published": None, "kind": kind}
                   for i, p in enumerate(publishers, 1)]
        task = {"status": "completed", "output": {"findings": [
            {"claim": "x", "source_ids": [s["n"] for s in sources]}]}}
        return evidence_score([task], sources, [], True)["score"]

    assert score("social", ["a"]) < score("web", ["a"]) < score("official", ["a"])
    assert score("official", ["a"]) < score("official", ["a", "b"])


# --- fact checker -----------------------------------------------------------

async def test_unsupported_claims_never_reach_the_report(research, llm, client):
    def check(prompt):
        ids = [int(i) for i in re.findall(r'"id": (\d+), "claim"', prompt)]
        return {"checks": [
            {"id": i, "supported_by": [] if i == 0 else [1, 55], "problem": "It is about jewellery."}
            for i in ids]}

    llm.replies["FactCheck"] = check
    job = await research()
    assert job["status"] == "completed"
    # The first check of the finished report also rejects its first sentence
    assert job["report"]["executive_summary"] == "Yes, expand."
    assert job["report"]["why"] == "Demand is growing [1]."
    first = job["tasks"][0]["output"]["findings"][0]
    assert first["source_ids"] == [] and first["rejected"] == "It is about jewellery."
    other = job["tasks"][1]["output"]["findings"][0]
    assert other["source_ids"] == [1] and other["checked"] and "rejected" not in other
    assert job["report"]["rejected_claims"] == [
        {"claim": "Demand is growing", "problem": "It is about jewellery."}]
    prompt = [p for k, p in llm.prompts if k == "ReportOutput"][0]
    assert 'data name="rejected_claims"' in prompt
    sent = [p for k, p in llm.prompts if k == "FactCheck"][0]
    assert "Coffee report" in sent and "A guess" not in sent  # nothing to compare it with


async def test_research_survives_a_failed_fact_check(research, llm):
    llm.replies["FactCheck"] = "broken"
    job = await research()
    assert job["status"] == "completed"
    assert any("fact check was skipped" in e["message"] for e in job["events"])
    assert job["tasks"][0]["output"]["findings"][0]["source_ids"] == [1]


async def test_report_cannot_cite_a_source_that_no_finding_uses(research, llm):
    llm.replies["search"] = RawResponse(
        "Notes", 10, 5,
        [{"url": "https://example.com/coffee", "title": "Coffee"},
         {"url": "https://ajman.example", "title": "Ajman"}],
        [{"text": "Demand is growing", "sources": [0, 1]}],
    )
    llm.replies["ReportOutput"] = {**REPORT, "why": "Profit is 12% [2]. Demand is growing [1]."}
    job = await research()
    assert len(job["sources"]) == 2
    assert job["report"]["why"] == "Profit is 12%. Demand is growing [1]."
    assert "Ajman" not in [p for k, p in llm.prompts if k == "ReportOutput"][0]


def test_cited_sentences():
    text = "Rent is Rs. 5 lakh [1]. Our guess is 9. ₹7 is paid [2, 3]!\nDemand grew 1.5% [4]."
    assert cited_sentences(text) == [
        "Rent is Rs. 5 lakh [1].", "₹7 is paid [2, 3]!", "Demand grew 1.5% [4]."]


async def test_report_is_kept_if_its_check_fails(research, llm):
    llm.replies["FactCheck"] = [{"checks": []}, "broken"]
    job = await research()
    assert job["status"] == "completed" and job["report"]["why"] == "Demand is growing [1]."


# --- business profile -------------------------------------------------------

async def test_profile_is_used_only_when_wanted(client, research, llm):
    profile = {"name": "Ana's Bakery", "location": "Indore", "goals": " Grow "}
    saved = (await client.put("/profile", json=profile)).json()
    assert saved["goals"] == "Grow" and saved["budget"] == ""
    assert (await client.get("/profile")).json() == saved
    job = await research("Should we open a second shop?")
    assert "location: Indore" in [p for k, p in llm.prompts if k == "Plan"][0]
    assert job["query"] == "Should we open a second shop?"
    llm.prompts.clear()
    await research("Should Starbucks enter Peru?", use_profile=False)
    assert not any("Ana's Bakery" in p for _, p in llm.prompts)
    async with browser() as other:
        await sign_up(other, "bob@example.com")
        assert (await other.get("/profile")).json()["name"] == ""


# --- files ------------------------------------------------------------------

def spreadsheet(rows):
    book = Workbook()
    for row in rows:
        book.active.append(row)
    book.active.title = "Sales"
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


def test_reading_files():
    rows = [["Month", "Sales"], *([f"M{i}", i] for i in range(70))]
    parts = extract("a.XLSX", spreadsheet(rows))
    assert [p["label"] for p in parts] == [
        "sheet Sales, rows 2-31", "sheet Sales, rows 32-61", "sheet Sales, rows 62-71"]
    assert parts[1]["text"].startswith("Month | Sales\nM30 | 30")
    assert parts[2]["text"].endswith("M69 | 69")

    out = io.BytesIO()
    canvas = Canvas(out)
    for text in ("Rent is 90000", "Staff is 5"):
        canvas.drawString(50, 700, text)
        canvas.showPage()
    canvas.save()
    assert extract("b.pdf", out.getvalue())[1] == {"label": "page 2", "text": "Staff is 5"}

    assert extract("c.csv", "City;Rent\nIndore;₹5".encode())[0]["text"] == "City | Rent\nIndore | ₹5"
    assert len(extract("d.txt", b"x" * 4000)) == 3


@pytest.mark.parametrize("name, content", [
    ("a.exe", b"x"), ("noending", b"x"), ("a.pdf", b"not a pdf"), ("a.xlsx", b"no zip"), ("a.txt", b"  "),
])
def test_unreadable_files(name, content):
    with pytest.raises(UnreadableFile):
        extract(name, content)


def test_finds_the_relevant_part(monkeypatch):
    monkeypatch.setattr(settings, "FILE_PARTS_PER_TASK", 1)
    library = FileLibrary([{"_id": 1, "name": "a.pdf", "parts": [
        {"label": "page 1", "text": "our staff and holidays"},
        {"label": "page 2", "text": "our rent in Indore"}]}])
    assert [p["title"] for p in library.find("What is the rent?")] == ["a.pdf, page 2"]


async def test_file_is_cited_like_a_web_page(client, research, llm):
    reply = await client.post("/files", files={"file": ("../shop.csv", b"Month,Rent\nJan,90000")})
    assert reply.status_code == 201 and reply.json()["name"] == "shop.csv"
    file_id = reply.json()["id"]
    assert [f["id"] for f in (await client.get("/files")).json()] == [file_id]

    async with browser() as other:
        await sign_up(other, "bob@example.com")
        assert (await other.get("/files")).json() == []
        assert (await other.delete(f"/files/{file_id}")).status_code == 404
        stolen = await other.post("/research", json={"query": "What is the rent?", "file_ids": [file_id]})
        assert stolen.status_code == 404

    job = await research("Is our rent too high?", file_ids=[file_id])
    source = job["sources"][0]
    assert (source["title"], source["kind"]) == ("shop.csv, rows 2-2", "file")
    assert "Jan | 90000" in source["evidence"][0]
    notes = [p for k, p in llm.prompts if k == "ResearchOutput"][0]
    assert "[1] shop.csv, rows 2-2:\nMonth | Rent\nJan | 90000" in notes.replace("\\n", "\n")
    # The contents of a file are never part of a web search
    assert not any("90000" in p for k, p in llm.prompts if k == "search")
    assert (await client.get(f"/research/{job['id']}/pdf")).content.startswith(b"%PDF")

    assert (await client.delete(f"/files/{file_id}")).status_code == 204
    gone = await client.post("/research", json={"query": "Is rent high?", "file_ids": [file_id]})
    assert gone.status_code == 404


async def test_upload_limits(client, monkeypatch):
    async def add(content=b"x", name="a.txt"):
        return (await client.post("/files", files={"file": (name, content)})).status_code

    assert await add(name="a.exe") == 422
    monkeypatch.setattr(settings, "MAX_FILE_MB", 0.001)
    assert await add(b"x" * 1500) == 413 and await add(b"x" * 50_000) == 413
    monkeypatch.setattr(settings, "MAX_FILES_PER_USER", 1)
    assert await add() == 201 and await add() == 409


# --- comparing options ------------------------------------------------------

COMPARISON = {"options": ["Indore", "Kochi"], "winner": "Indore", "rows": [
    {"criterion": "Rent", "values": ["Low [1][88]", "High"], "best": "Indore"},
    {"criterion": "Demand", "values": ["High", "High"], "best": "both"}]}


async def test_comparison(client, research, llm):
    llm.replies["Assessment"] = {"verdict": "ready", "options": ["Indore", "Kochi", "Indore"]}
    broken = {**COMPARISON, "rows": [{"criterion": "Rent", "values": ["Low"]}] * 2}
    llm.replies["ComparisonReport"] = [
        {**REPORT, "comparison": broken}, {**REPORT, "comparison": COMPARISON}]
    job = await research("Indore or Kochi for a new café?")
    assert job["options"] == ["Indore", "Kochi"]
    rows = job["report"]["comparison"]["rows"]
    assert rows[0]["values"] == ["Low [1]", "High"] and rows[1]["best"] == ""
    assert "'Rent' needs 2 values" in [p for k, p in llm.prompts if k == "ComparisonReport"][1]
    assert (await client.get(f"/research/{job['id']}/pdf")).content.startswith(b"%PDF")


# --- changing the numbers ---------------------------------------------------

def test_scenario_is_calculated_from_its_parts():
    result = scenario_metrics({
        "upfront_investment": 100, "annual_revenue": 1, "annual_cost": 1,
        "price_per_sale": 2, "sales_per_year": 50,
        "costs": [{"name": "Rent", "annual_amount": 30}, {"name": "Staff", "annual_amount": 20}],
    })
    assert result == {"annual_revenue": 100, "annual_cost": 50, "annual_profit": 50,
                      "margin_percent": 50.0, "payback_years": 2.0}


# --- checking a report again ------------------------------------------------

async def test_check_again(client, research, work, llm):
    llm.replies["ReportOutput"] = {**REPORT, "what_changed": ["Rents fell"]}
    old = await research()
    assert old["report"]["what_changed"] == []  # there is nothing to compare with
    searches = llm.seen["search"]
    reply = (await client.post(f"/research/{old['id']}/recheck")).json()
    assert reply["id"] != old["id"]
    assert (await client.post(f"/research/{old['id']}/recheck")).json()["id"] == reply["id"]
    await work()
    new = (await client.get(f"/research/{reply['id']}")).json()
    assert new["previous_id"] == old["id"] and new["report"]["what_changed"] == ["Rents fell"]
    assert llm.seen["search"] == 2 * searches  # not answered from the cache
    assert (await client.get(f"/research/{old['id']}")).json()["report"] == old["report"]

    # Still works when the old report is gone in the meantime
    again = (await client.post(f"/research/{new['id']}/recheck")).json()["id"]
    await db["research_jobs"].delete_one({"_id": ObjectId(new["id"])})
    await work()
    job = (await client.get(f"/research/{again}")).json()
    assert job["status"] == "completed" and job["report"]["what_changed"] == []


async def test_results_of_old_jobs_still_open(client, research):
    """Jobs from before this version lack the new fields."""
    job = await research()
    await db["research_jobs"].update_one({"_id": ObjectId(job["id"])}, {"$unset": {
        "file_ids": "", "profile": "", "options": "", "report.rejected_claims": ""}})
    await db["sources"].update_many({}, {"$unset": {"kind": ""}})
    assert (await client.post(f"/research/{job['id']}/ask", json={"question": "Why?"})).status_code == 200
    assert (await client.get(f"/research/{job['id']}/pdf")).status_code == 200
    assert (await client.post(f"/research/{job['id']}/recheck")).status_code == 202
    assert FINDINGS["findings"][0]["claim"] == "Demand is growing"
