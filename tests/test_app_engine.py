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
