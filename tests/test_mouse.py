"""Clic del mouse: ✕ ferma un processo, titoli che riducono i riquadri, risposte, comandi utili, chat."""

from prompt_toolkit.data_structures import Point
from prompt_toolkit.mouse_events import MouseButton, MouseEvent, MouseEventType

from folder_intelligence.soft_frame import SoftFrame
from test_tui_ux import make_ui


def click(fragments, text):
    """Clicca il frammento che contiene `text` (come fa il terminale col mouse)."""
    frag = next(f for f in fragments if text in f[1] and len(f) > 2)
    frag[2](MouseEvent(Point(0, 0), MouseEventType.MOUSE_UP, MouseButton.LEFT, frozenset()))


def test_clicking_a_title_collapses_the_panel_and_buttons_act():
    from prompt_toolkit.layout import Window

    pressed = []
    frame = SoftFrame(Window(), title="Attività", collapsible=True, buttons=[(lambda: "✕", lambda: pressed.append(1))])
    assert "▾" in "".join(f[1] for f in frame._title_fragments())
    click(frame._title_fragments(), "Attività")
    assert frame.collapsed and "▸" in "".join(f[1] for f in frame._title_fragments())
    click(frame._title_fragments(), "Attività")
    assert not frame.collapsed
    click(frame._button_fragments(), "✕")
    assert pressed == [1]


def test_x_stops_a_running_job(tmp_path):
    import asyncio

    ui = make_ui(tmp_path)

    async def scenario():
        async def work(job):
            await asyncio.sleep(5)

        job = ui.jobs.start("analizza la cartella", "scan", None, work)
        await asyncio.sleep(0)
        click(ui._render_jobs(), "✕")
        await asyncio.sleep(0.05)
        return job

    job = asyncio.run(scenario())
    assert job.cancel.is_set()


def test_answers_tips_and_chat_respond_to_clicks(tmp_path):
    ui = make_ui(tmp_path)
    answers = []
    ui.ask("Sposto 3 file nel Cestino?", [(True, "Sì"), (False, "No")], 1, answers.append)
    click(ui._render_confirm(), "Sì")
    assert answers == [True]
    tip = next(f[1] for f in ui._render_tips() if len(f) > 2 and f[0] == "class:heading" and "+" not in f[1]
               and not f[1].startswith("F"))
    click(ui._render_tips(), tip)
    assert ui.input.text.strip() and ui.input.text.endswith(" ")   # la frase è pronta nella riga di input
    ui.mouse_actions.toggle_idle()
    assert ui.mouse_actions.idle_paused and ui.mouse_actions.idle_button() == "▶"
    ui.mouse_actions.click_chat()                                  # clic nella conversazione: si torna a scrivere
    assert ui.app.layout.has_focus(ui.input)
