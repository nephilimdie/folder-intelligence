"""Motore dell'app Mac: protocollo a righe JSON su standard input/output, nessuna porta."""

import json
import os
import subprocess
import sys
import time

from folder_intelligence.app_engine import JobView
from folder_intelligence.jobs import DONE, Job


def _engine(sample_dir, lines, wait=0.0, timeout=60):
    """Avvia `--app --no-ai` come farebbe l'app e restituisce i messaggi ricevuti."""
    proc = subprocess.Popen(
        [sys.executable, "-m", "folder_intelligence", "--app", "--no-ai", str(sample_dir)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=dict(os.environ), text=True)
    for line in lines:
        proc.stdin.write(json.dumps(line) + "\n")
    proc.stdin.flush()
    time.sleep(wait)
    proc.stdin.write(json.dumps({"id": 99, "method": "shutdown"}) + "\n")
    proc.stdin.flush()
    out, err = proc.communicate(timeout=timeout)
    assert proc.returncode == 0, err
    return [json.loads(line) for line in out.splitlines()]   # solo JSON: le stampe vanno sullo standard error


def test_engine_answers_hello_and_runs_a_request_to_the_end(sample_dir):
    messages = _engine(sample_dir, [{"id": 1, "method": "hello"},
                                    {"id": 2, "method": "ask", "params": {"text": "trovami i duplicati"}},
                                    {"id": 3, "method": "nope"}], wait=4)
    assert messages[0]["event"] == "ready"
    by_id = {m["id"]: m for m in messages if "id" in m}
    assert by_id[1]["result"]["folder"] == str(sample_dir.resolve())
    assert by_id[2]["result"]["job"] == "1"
    assert "unknown method" in by_id[3]["error"]["message"]
    done = [m["job"] for m in messages if m.get("event") == "job_done"]
    assert done and done[0]["status"] == DONE and done[0]["text"]


def test_engine_rejects_an_empty_request(sample_dir):
    messages = _engine(sample_dir, [{"id": 1, "method": "ask", "params": {"text": "  "}}])
    assert [m for m in messages if m.get("id") == 1][0]["error"]["message"] == "empty request"


def test_job_view_turns_the_final_question_into_buttons():
    job = Job(id="1", title="riordina", command="chat", status=DONE,
              result_text="Sposto 3 file.\nConfermi? (sì/no)",
              confirmation={"kind": "organize", "question": "Confermi?", "destructive": True})
    view = JobView.of(job)
    assert view["text"] == "Sposto 3 file."
    assert view["needs_confirmation"]["yes_label"] and view["needs_confirmation"]["no_label"]
    assert "text" not in JobView.of(job, full=False)


def test_engine_lists_and_saves_the_request_model(sample_dir):
    from folder_intelligence import settings

    messages = _engine(sample_dir, [{"id": 1, "method": "models"},
                                    {"id": 2, "method": "set_model", "params": {"model": "gemma4:e4b"}},
                                    {"id": 3, "method": "set_model", "params": {"model": "gpt-9"}}])
    by_id = {m["id"]: m for m in messages if "id" in m}
    assert "gemma4:e4b" in by_id[1]["result"]["choices"]
    assert by_id[2]["result"] == {"chat_model": "gemma4:e4b", "restart": True}
    assert "unknown model" in by_id[3]["error"]["message"]
    assert settings.load().chat_model == "gemma4:e4b"


def test_answer_sources_become_files_to_open(tmp_path):
    from folder_intelligence.assistant import Assistant
    from folder_intelligence.memory import create_memory

    doc = tmp_path / "contratto.txt"
    doc.write_text("Contratto di fornitura")
    ctx = Assistant(tmp_path, memory=create_memory("inmemory"), use_ai=False)
    job = Job(id="1", title="di cosa parla il contratto?", command="chat", status=DONE, ctx=ctx,
              result_text="Parla di fornitura [1].\n\nFonti:\n  [1] contratto.txt",
              result_data={"answer": "Parla di fornitura [1].", "sources": [{"n": 1, "path": str(doc)}]})
    view = JobView.of(job)
    assert view["text"] == "Parla di fornitura [1]."
    assert view["results"]["kind"] == "sources" and view["results"]["items"][0]["path"] == str(doc)


def test_people_start_off_and_turn_on_only_when_asked(sample_dir):
    from folder_intelligence import settings

    first = _engine(sample_dir, [{"id": 1, "method": "people"}], wait=2)   # richieste concorrenti: una alla volta
    status = [m for m in first if m.get("id") == 1][0]["result"]
    assert status["enabled"] is False and status["groups"] == []
    messages = _engine(sample_dir, [{"id": 2, "method": "people_enable", "params": {"on": True}},
                                    {"id": 3, "method": "people_name", "params": {"group": 99, "name": "Marco"}}], wait=2)
    by_id = {m["id"]: m for m in messages if "id" in m}
    assert by_id[2]["result"]["enabled"] is True and settings.load().faces_enabled
    assert "unknown group" in by_id[3]["error"]["message"]


def test_find_photo_needs_an_existing_image(sample_dir):
    messages = _engine(sample_dir, [{"id": 1, "method": "find_photo", "params": {"path": "/nope.jpg"}}])
    assert [m for m in messages if m.get("id") == 1][0]["error"]["message"] == "image not found"


def test_find_photo_with_a_piece_of_the_photo_runs_as_a_job(sample_dir, tmp_path):
    import numpy as np
    import cv2

    photo = tmp_path / "foto.png"
    rng = np.random.default_rng(1)
    cv2.imwrite(str(photo), (rng.random((240, 320, 3)) * 255).astype("uint8"))
    messages = _engine(sample_dir, [{"id": 1, "method": "find_photo",
                                     "params": {"path": str(photo), "crop": [0.2, 0.2, 0.5, 0.5]}}], wait=4)
    assert [m for m in messages if m.get("id") == 1][0]["result"]["job"]
    done = [m["job"] for m in messages if m.get("event") == "job_done"]
    assert done and done[0]["status"] == "done" and done[0]["text"]


def test_background_progress_counts_from_where_the_work_started():
    from folder_intelligence.app_engine.background_progress import BackgroundProgress

    progress = BackgroundProgress()
    assert progress.of({"phase": "people", "remaining": 300})["done"] == 0
    assert progress.of({"phase": "waiting"}) is None            # tra un blocco e l'altro
    step = progress.of({"phase": "people", "remaining": 220})
    assert (step["done"], step["total"]) == (80, 300)           # non riparte da zero
    assert progress.of({"phase": "scan", "folder": "Foto"})["total"] is None


def test_analyze_faces_now_runs_as_a_job_even_with_nothing_to_do(sample_dir):
    messages = _engine(sample_dir, [{"id": 1, "method": "people_analyze"}], wait=3)
    assert [m for m in messages if m.get("id") == 1][0]["result"]["job"]
    done = [m["job"] for m in messages if m.get("event") == "job_done"]
    assert done and done[0]["status"] == "done"


def test_organize_proposal_apply_with_exclusions_history_and_undo(tmp_path):
    """Proposta (prima/dopo), un file escluso resta dov'è, la modifica va in cronologia e si annulla."""
    import asyncio
    import os
    from types import SimpleNamespace

    from folder_intelligence.app_engine.organize_methods import OrganizeMethods
    from folder_intelligence.assistant import Assistant
    from folder_intelligence.memory import create_memory

    root = tmp_path / "Scrivania"
    root.mkdir()
    for name, year in (("fattura.pdf", 2023), ("foto.jpg", 2024), ("nota.txt", 2024)):
        (root / name).write_text("x")
        stamp = __import__("datetime").datetime(year, 3, 5).timestamp()
        os.utime(root / name, (stamp, stamp))
    methods = OrganizeMethods(SimpleNamespace(assistant=Assistant(root, memory=create_memory("inmemory"), use_ai=False)))

    async def flow():
        proposal = await methods.plan({"path": str(root), "method": "year"})
        assert proposal["moves"] == 3 and {g["folder"] for g in proposal["after"]} == {"2023", "2024"}
        assert proposal["before"] == [{"name": "", "files": 3, "folder": False}]
        done = await methods.apply({"plan": proposal["plan"], "exclude": [str(root / "nota.txt")]})
        assert done["moved"] == 2 and (root / "2023" / "fattura.pdf").exists() and (root / "nota.txt").exists()
        op = (await methods.history({}))["operations"][0]
        assert op["id"] == done["operation"] and op["undoable"] and op["label"]
        assert len((await methods.history_moves({"id": op["id"]}))["moves"]) == 2
        assert (await methods.undo({"id": op["id"]}))["restored"] == 2
        assert (root / "fattura.pdf").exists() and (root / "foto.jpg").exists()

    asyncio.run(flow())


def test_ai_advisor_designs_folders_and_assigns_files(tmp_path):
    import asyncio

    from folder_intelligence.index import Index
    from folder_intelligence.models import FileInfo
    from folder_intelligence.organizing import OrganizeAdvisor

    class FakeAI:
        async def generate_json(self, prompt, system="", schema=None, model=None):
            if "assign" in str(schema):
                return {"assign": [{"i": 1, "folder": "Clienti/Rossi"}, {"i": 2, "folder": "KEEP"},
                                   {"i": 3, "folder": "../fuori"}]}
            return {"reply": "Per cliente.", "folders": [{"name": "Clienti/Rossi", "purpose": "pratiche Rossi"}]}

    root = tmp_path / "Lavoro"
    root.mkdir()
    files = []
    for name in ("rossi_f24.pdf", "nota.txt", "altro.pdf"):
        (root / name).write_text("x")
        files.append(FileInfo(root / name, 1, 0.0))
    reply, folders, plan = asyncio.run(OrganizeAdvisor(FakeAI(), Index(tmp_path / "i.db.enc")).propose(
        files, root, [{"role": "user", "content": "studio da commercialista"}]))
    assert reply == "Per cliente." and folders[0]["name"] == "Clienti/Rossi"
    assert [(m.src.split("/")[-1], m.reason) for m in plan.moves] == [("rossi_f24.pdf", "Clienti/Rossi")]


def test_place_suggest_runs_as_a_job_with_the_proposal(sample_dir):
    some = next(p for p in sample_dir.rglob("*") if p.is_file())
    messages = _engine(sample_dir, [{"id": 1, "method": "place_suggest", "params": {"path": str(some)}},
                                    {"id": 2, "method": "place_apply", "params": {"path": "/nope.txt", "folder": "/tmp"}}],
                       wait=4)
    by_id = {m["id"]: m for m in messages if "id" in m}
    assert by_id[1]["result"]["job"] and "file not found" in by_id[2]["error"]["message"]
    done = [m["job"] for m in messages if m.get("event") == "job_done"]
    assert done and done[0]["placement"]["name"] == some.name and done[0]["text"]


def test_proposal_trees_show_subfolders_and_files(tmp_path):
    from folder_intelligence import organizer
    from folder_intelligence.app_engine.proposal_tree import ProposalTree

    root = tmp_path / "Lavoro"
    (root / "Nextip" / "BustePaga").mkdir(parents=True)
    paths = [root / "Nextip" / "BustePaga" / "SB_01.pdf", root / "Nextip" / "nota.txt", root / "cv.pdf"]
    before = ProposalTree.before(root, paths)
    nextip = before["folders"][0]
    assert (before["count"], nextip["name"], nextip["count"]) == (3, "Nextip", 2)
    assert nextip["folders"][0]["path"] == "Nextip/BustePaga" and nextip["files"] == ["nota.txt"]
    plan = organizer.Plan("organize", str(root), [organizer.Move(str(root / "cv.pdf"), str(root / "Personale/CV/cv.pdf"))])
    after = ProposalTree.after(root, plan)
    cv = after["folders"][0]["folders"][0]
    assert cv["path"] == "Personale/CV" and cv["new"] and cv["files"][0]["from"] == ""


def test_ai_plan_keeps_files_already_inside_the_chosen_folder(tmp_path):
    from folder_intelligence.models import FileInfo
    from folder_intelligence.organizing.organize_advisor import OrganizeAdvisor

    root = tmp_path / "Lavoro"
    (root / "Nextip" / "BustePaga").mkdir(parents=True)
    inside = root / "Nextip" / "BustePaga" / "SB_01.pdf"
    loose = root / "nextip_contratto.pdf"
    for p in (inside, loose):
        p.write_text("x")
    plan = OrganizeAdvisor._plan([FileInfo(inside, 1, 0.0), FileInfo(loose, 1, 0.0)], root, {1: "Nextip", 2: "Nextip"})
    assert [m.src for m in plan.moves] == [str(loose)]   # niente appiattimento di BustePaga


def test_ai_plan_never_moves_files_out_of_their_existing_folder(tmp_path):
    from folder_intelligence.models import FileInfo
    from folder_intelligence.organizing.organize_advisor import OrganizeAdvisor

    root = tmp_path / "Lavoro"
    (root / "Nextip" / "BustePaga").mkdir(parents=True)
    payslip, cv = root / "Nextip" / "BustePaga" / "SB_01-2025.pdf", root / "cv.pdf"
    for p in (payslip, cv):
        p.write_text("x")
    files = [FileInfo(payslip, 1, 0.0), FileInfo(cv, 1, 0.0)]
    plan = OrganizeAdvisor._plan(files, root, {1: "2025", 2: "Personale"})
    assert [m.src for m in plan.moves] == [str(cv)]   # la busta paga non esce da Nextip
    inside = OrganizeAdvisor._plan(files, root, {1: "Nextip/Documenti"})
    assert inside.moves[0].dst.endswith("Nextip/Documenti/SB_01-2025.pdf")


def test_only_loose_files_are_reorganized_inside_their_own_folder(tmp_path):
    from folder_intelligence.models import FileInfo
    from folder_intelligence.organizing.loose_files import LooseFiles

    root = tmp_path / "Lavoro"
    paths = [root / "cv.pdf", root / "Nextip" / "nota.txt", root / "Nextip" / "BustePaga" / "2025" / "SB_01.pdf"]
    for p in paths:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x")
    groups = LooseFiles.groups([FileInfo(p, 1, 0.0) for p in paths], root)
    assert [(g.base.name, g.indexes) for g in groups] == [("Lavoro", [0]), ("Nextip", [1])]   # la busta paga è già a posto
    assert groups[0].existing == ["Nextip"] and groups[1].existing == ["BustePaga", "BustePaga/2025"]


def test_talks_keep_conversation_and_proposals_and_reopen_one(tmp_path):
    import asyncio
    from types import SimpleNamespace

    from folder_intelligence import organizer
    from folder_intelligence.app_engine.organize_methods import OrganizeMethods
    from folder_intelligence.app_engine.talk_methods import TalkMethods
    from folder_intelligence.assistant import Assistant
    from folder_intelligence.memory import create_memory
    from folder_intelligence.organizing.talk_repository import TalkRepository

    root = tmp_path / "Lavoro"
    root.mkdir()
    (root / "cv.pdf").write_text("x")
    organize = OrganizeMethods(SimpleNamespace(assistant=Assistant(root, memory=create_memory("inmemory"), use_ai=False)))
    organize.talks = TalkRepository(tmp_path / "organize.enc")
    talk_id = organize.talks.start(root)
    plan = organizer.Plan("organize", str(root), [organizer.Move(str(root / "cv.pdf"), str(root / "Personale/cv.pdf"), "Personale")])
    prop_id = organize.talks.add_turn(talk_id, "sono i miei lavori", "Il CV va in Personale.", [{"name": "Personale"}], plan)
    talks = TalkMethods(organize)

    async def flow():
        listed = (await talks.talks({}))["talks"][0]
        assert (listed["first"], listed["proposals"]) == ("sono i miei lavori", 1)
        talk = (await talks.talk({"path": str(root)}))["talk"]
        assert [m["role"] for m in talk["messages"]] == ["user", "assistant"] and talk["proposals"][0]["moves"] == 1
        assert talk["proposals"][0]["files"][0]["dst"].endswith("Personale/cv.pdf")
        proposal = await talks.reopen({"proposal": prop_id})
        assert proposal["moves"] == 1 and proposal["reply"] == "Il CV va in Personale."
        done = await organize.apply({"plan": proposal["plan"]})
        assert done["moved"] == 1
        assert organize.talks.get(talk_id)["proposals"][0]["applied"] == done["operation"]

    asyncio.run(flow())
    assert b"lavori" not in (tmp_path / "organize.enc").read_bytes()   # cifrato


def test_each_search_thread_keeps_its_own_results_and_is_remembered(tmp_path):
    from types import SimpleNamespace

    from folder_intelligence.app_engine.thread_methods import ThreadMethods
    from folder_intelligence.assistant import Assistant
    from folder_intelligence.memory import create_memory
    from folder_intelligence.results.search_threads import SearchThreadRepository

    server = SimpleNamespace(assistant=Assistant(tmp_path, memory=create_memory("inmemory"), use_ai=False))
    threads = ThreadMethods(server)
    threads.repository = SearchThreadRepository(tmp_path / "threads.enc")
    a, a_again, b = threads.session("A"), threads.session("A"), threads.session("B")
    a.last_results = "fatture"
    assert a_again.last_results == "fatture" and b.last_results is None   # la ricerca B non vede quella di A
    threads.repository.record("A", "fatture", 12)
    threads.repository.record("A", "solo del 2022", 3)
    saved = threads.repository.list()[0]
    assert (saved["title"], saved["questions"], saved["total"]) == ("fatture", ["fatture", "solo del 2022"], 3)
    assert b"fatture" not in (tmp_path / "threads.enc").read_bytes()
