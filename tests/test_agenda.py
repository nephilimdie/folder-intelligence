import asyncio
from datetime import date, timedelta

from folder_intelligence import agenda
from folder_intelligence.assistant import Assistant
from folder_intelligence.i18n import set_language
from folder_intelligence.memory import create_memory


def test_items_are_ordered_and_stored_encrypted():
    today = date.today()
    agenda.add("senza data")
    agenda.add("più avanti", today + timedelta(days=30))
    agenda.add("scaduto", today - timedelta(days=2))
    agenda.add("oggi", today)
    assert [i.text for i in agenda.pending()] == ["scaduto", "oggi", "più avanti", "senza data"]
    assert [i.status() for i in agenda.pending()] == ["overdue", "today", "later", "undated"]
    raw = agenda.path().read_bytes()
    assert b"scaduto" not in raw and oct(agenda.path().stat().st_mode)[-3:] == "600"
    item = agenda.set_done(3)
    assert item.done and [i.text for i in agenda.recently_done()] == ["scaduto"]
    assert agenda.remove(1).text == "senza data" and agenda.find(1) is None


def test_format_due_in_both_languages():
    today = date(2026, 11, 17)  # martedì
    assert agenda.format_due(today, today) == "oggi"
    assert agenda.format_due(date(2026, 11, 20), today) == "ven 20 nov"
    assert agenda.format_due(date(2027, 1, 3), today) == "3 gen 2027"
    set_language("en")
    assert agenda.format_due(today + timedelta(days=1), today) == "tomorrow"
    assert agenda.format_due(date(2026, 11, 20), today) == "Fri Nov 20"


def test_chat_flow(tmp_path):
    a = Assistant(tmp_path, memory=create_memory("inmemory"), use_ai=False)

    async def flow():
        out = await a.handle("ricordami di pagare l'affitto domani")
        assert "Aggiunto all'agenda (#1): pagare l'affitto — domani" in out
        note = await a.handle("ricordati che le bollette vanno in Documents/Casa")
        assert "me lo ricordo" in note and len(agenda.pending()) == 1  # un'informazione, non una cosa da fare
        await a.handle("aggiungi all'agenda sistemare le foto")
        listing = await a.handle("cosa devo fare?")
        assert "pagare l'affitto" in listing and "sistemare le foto" in listing
        assert "Fatto: pagare l'affitto" in await a.handle("fatto 1")
        assert "Tolto dall'agenda" in await a.handle("elimina promemoria 2")
        assert agenda.pending() == []

    asyncio.run(flow())


def test_english_chat_flow(tmp_path):
    set_language("en")
    a = Assistant(tmp_path, memory=create_memory("inmemory"), use_ai=False)

    async def flow():
        out = await a.handle("remind me to call the bank tomorrow")
        assert "Added to the agenda (#1): call the bank — tomorrow" in out
        assert "Done: call the bank" in await a.handle("done 1")

    asyncio.run(flow())


def test_panel_rendering(tmp_path):
    from folder_intelligence.jobs import JobManager
    from folder_intelligence.tui import ChatTUI

    agenda.add("chiamare il notaio", date.today())
    agenda.add("rinnovare la patente " * 5, date.today() + timedelta(days=3))
    agenda.add("scaduto", date.today() - timedelta(days=1))
    agenda.set_done(agenda.add("fatto ieri").id)
    a = Assistant(tmp_path, memory=create_memory("inmemory"), use_ai=False)
    ui = ChatTUI(a, JobManager(), [], mouse=False)
    text = "".join(t for _style, t in ui._render_agenda())
    lines = text.strip("\n").splitlines()
    assert lines[0].startswith("! 3") and "ieri" in lines[0]   # stato anche col segno, non solo col colore
    assert lines[1].startswith("● 1") and "oggi" in lines[1]
    assert lines[2].endswith("…")  # testo lungo troncato alla larghezza del pannello
    assert lines[-1].startswith("✓ 4")
    # la colonna delle date è allineata: il testo comincia alla stessa colonna in tutte le righe
    starts = {ln.index(t) for ln, t in zip(lines[:3], ("scaduto", "chiamare", "rinnovare"))}
    assert len(starts) == 1


def test_api(tmp_path):
    from fastapi.testclient import TestClient

    from folder_intelligence.api import create_app

    c = TestClient(create_app(None, False, create_memory("inmemory"), default_dir=tmp_path, token="t"))
    h = {"Authorization": "Bearer t", "Accept-Language": "en"}
    item = c.post("/agenda", json={"text": "pay the rent tomorrow"}, headers=h).json()
    assert item["text"] == "pay the rent" and item["due_label"] == "tomorrow" and item["status"] == "soon"
    c.post("/agenda", json={"text": "renew passport", "due": "2030-01-15"}, headers=h)
    assert [i["text"] for i in c.get("/agenda", headers=h).json()["items"]] == ["pay the rent", "renew passport"]
    assert c.patch(f"/agenda/{item['id']}", json={"done": True}, headers=h).json()["done"] is True
    assert c.patch("/agenda/99", json={"done": True}, headers=h).status_code == 404
    assert c.post("/agenda", json={"text": "x", "due": "domani"}, headers=h).status_code == 422
    assert c.delete(f"/agenda/{item['id']}", headers=h).status_code == 204


def test_reported_phrase_goes_into_the_agenda_with_default_due(tmp_path):
    """Bug: 'mi ricordi di … perfavore?' finiva tra le note senza data."""
    from datetime import datetime

    a = Assistant(tmp_path, memory=create_memory("inmemory"), use_ai=False)
    before = datetime.now()
    out = asyncio.run(a.handle("mi ricordi di cercare i documenti della casa di milano perfavore?"))
    assert "Aggiunto all'agenda (#1): cercare i documenti della casa di milano" in out
    item = agenda.find(1)
    assert item.due_at is not None and 5.9 * 3600 < (item.due_at - before).total_seconds() < 6.1 * 3600
    # se il comando arriva dal router AI senza indicazioni, vale lo stesso
    from folder_intelligence.intents import Intent

    out = asyncio.run(a.run_intent(Intent("remember", args={"text": "chiamare l'idraulico"})))
    assert "Aggiunto all'agenda (#2)" in out


def test_times_are_understood():
    from datetime import datetime

    from folder_intelligence.dates import parse_when

    now = datetime(2026, 11, 17, 12, 51)
    assert parse_when("pagare l'affitto venerdì alle 10", now) == (datetime(2026, 11, 20, 10, 0), "pagare l'affitto")
    assert parse_when("chiamare il notaio alle 15:30", now) == (datetime(2026, 11, 17, 15, 30), "chiamare il notaio")
    assert parse_when("backup alle 9", now) == (datetime(2026, 11, 18, 9, 0), "backup")  # le 9 sono passate
    assert parse_when("call the bank tomorrow at 3pm", now) == (datetime(2026, 11, 18, 15, 0), "call the bank")
    assert parse_when("leggere", now) == (datetime(2026, 11, 17, 18, 51), "leggere")  # +6 ore


def test_selection_mode_releases_the_mouse(tmp_path, monkeypatch):
    from folder_intelligence.jobs import JobManager
    from folder_intelligence.tui import ChatTUI

    ui = ChatTUI(Assistant(tmp_path, memory=create_memory("inmemory"), use_ai=False), JobManager(), [])
    assert ui.app.mouse_support() is True
    ui.toggle_select_mode()
    assert ui.app.mouse_support() is False and "Selezione testo" in "".join(t for _s, t in ui._render_status())
    ui.toggle_select_mode()
    assert ui.app.mouse_support() is True

    copied = {}
    monkeypatch.setattr("subprocess.run", lambda args, input, **kw: copied.setdefault("text", input))
    ui.last_reply = "risposta da copiare"
    ui.copy_last_reply()
    assert copied["text"] == b"risposta da copiare"


def test_calendar_events_follow_the_agenda(tmp_path, monkeypatch):
    """Ogni promemoria diventa un evento nel Calendario del Mac (AppleScript simulato)."""
    import subprocess

    from folder_intelligence import calendar_mac

    calls = []

    def fake_run(args, **kw):
        script = open(args[1]).read()
        calls.append((script, args[2:]))
        out = "UID-123" if "make new event" in script else ""
        return subprocess.CompletedProcess(args, 0, stdout=out, stderr="")

    monkeypatch.setenv("FI_CALENDAR", "folderIntelligence")
    monkeypatch.setattr(calendar_mac.sys, "platform", "darwin")
    monkeypatch.setattr(calendar_mac.subprocess, "run", fake_run)
    a = Assistant(tmp_path, memory=create_memory("inmemory"), use_ai=False)
    out = asyncio.run(a.handle('ricordami di chiamare "il notaio" domani alle 10'))
    assert "Evento creato nel Calendario «folderIntelligence»" in out
    script, args = calls[0]
    assert args[:2] == ["folderIntelligence", 'chiamare "il notaio"']  # testo come argomento, mai nello script
    assert args[5:] == ["10", "0", "0"] and "trigger interval:-15" in script
    assert agenda.find(1).calendar_uid == "UID-123"
    asyncio.run(a.handle("fatto 1"))
    assert calls[-1][1] == ["folderIntelligence", "UID-123", '✓ chiamare "il notaio"']
    asyncio.run(a.handle("elimina promemoria 1"))
    assert "delete" in calls[-1][0] and calls[-1][1] == ["folderIntelligence", "UID-123"]


def test_calendar_permission_denied_is_explained(tmp_path, monkeypatch):
    import subprocess

    from folder_intelligence import calendar_mac

    monkeypatch.setenv("FI_CALENDAR", "folderIntelligence")
    monkeypatch.setattr(calendar_mac.sys, "platform", "darwin")
    monkeypatch.setattr(calendar_mac.subprocess, "run", lambda args, **kw: subprocess.CompletedProcess(
        args, 1, stdout="", stderr="execution error: Not authorized to send Apple events to Calendar. (-1743)"))
    a = Assistant(tmp_path, memory=create_memory("inmemory"), use_ai=False)
    out = asyncio.run(a.handle("ricordami di pagare l'affitto venerdì"))
    assert "Aggiunto all'agenda" in out and "Privacy e sicurezza → Automazione" in out


def test_parts_of_day_and_ai_dates_never_override_the_sentence(tmp_path):
    """'domani mattina alle 11': l'AI aveva proposto 2023-10-11 (non sa che giorno è): vince la frase."""
    import asyncio
    from datetime import date, datetime, timedelta

    from folder_intelligence.assistant import Assistant
    from folder_intelligence.dates import parse_when
    from folder_intelligence.intents import Intent
    from folder_intelligence.memory import create_memory

    now = datetime(2026, 11, 18, 0, 15)
    assert parse_when("domani mattina chiamare il medico", now) == (datetime(2026, 11, 19, 9, 0), "chiamare il medico")
    assert parse_when("venerdì pomeriggio riunione", now)[0] == datetime(2026, 11, 20, 15, 0)
    a = Assistant(tmp_path, memory=create_memory("inmemory"), use_ai=False)
    wrong = Intent("remember", args={"text": "domani mattina alle 11 chiamare l'avvocato", "due": "2023-10-11T11:00"})
    out = asyncio.run(a.run_intent(wrong))
    tomorrow = date.today() + timedelta(days=1)
    assert "2023" not in out and "chiamare l'avvocato" in out
    from folder_intelligence import agenda

    def find(text):
        return next(i for i in agenda.pending() if i.text == text)

    item = find("chiamare l'avvocato")
    assert item.when == datetime.combine(tomorrow, datetime.min.time()).replace(hour=11)
    # senza data nella frase, una data futura proposta dall'AI va bene; una passata no
    future = (date.today() + timedelta(days=3)).isoformat()
    asyncio.run(a.run_intent(Intent("remember", args={"text": "rinnovare il passaporto", "due": future})))
    assert find("rinnovare il passaporto").when == date.today() + timedelta(days=3)
    asyncio.run(a.run_intent(Intent("remember", args={"text": "pagare il bollo", "due": "2023-01-01"})))
    bollo = find("pagare il bollo").when
    assert isinstance(bollo, datetime) and bollo > datetime.now()  # passata: si usa il default (tra 6 ore)


def test_router_knows_today():
    from datetime import date

    from folder_intelligence.router_context import conversation_context

    class Ctx:
        directory = "/tmp"

    assert date.today().isoformat() in conversation_context(Ctx())
