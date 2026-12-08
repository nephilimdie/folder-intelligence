import asyncio

from folder_intelligence.app_engine.ai_watch import AIWatch


class FakeEngine:
    name, label = "ollama", "Ollama"


class FakeAI:
    model = "gemma4:e4b"

    def __init__(self):
        self.up = True
        self.forgotten = 0

    async def is_available(self):
        return self.up

    def strategy(self, _capability):
        return FakeEngine()

    def why_unavailable(self, _capability):
        return "Ollama non è avviato"

    def forget_availability(self):
        self.forgotten += 1


def test_the_app_hears_only_when_the_local_model_changes_state():
    ai, heard = FakeAI(), []
    watch = AIWatch(ai, heard.append)
    asyncio.run(watch.check())
    asyncio.run(watch.check())                                   # same state: no second event
    ai.up = False
    off = asyncio.run(watch.check(fresh=True))
    assert [h["state"] for h in heard] == ["ready", "off"]
    assert off["reason"] == "Ollama non è avviato" and off["label"] == "Ollama" and ai.forgotten == 1


def test_an_engine_started_without_ai_reports_nothing_to_fix():
    heard = []
    assert asyncio.run(AIWatch(None, heard.append).check()) == {"state": "none"}
