"""Righe "Modelli e lettura" della pagina impostazioni (F3): un valore per riga, Invio lo cambia."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from . import settings
from .i18n import N_, _

if TYPE_CHECKING:
    from .settings_page import SettingsPage

OCR_LABELS = {"auto": N_("settings_models.automatic_apple_vision"), "apple": N_("settings_models.apple_vision"), "tesseract": N_("settings_models.tesseract"),
              "model": N_("settings_models.local_model")}
RESTART = N_("settings_models.saved_applies_next_time_open_chat")


def _next(values: tuple, current: Any) -> Any:
    return values[(values.index(current) + 1) % len(values)] if current in values else values[0]


def toggle_faces(page: "SettingsPage") -> None:
    people = page.tui.assistant.people
    people.enable(not people.enabled)
    page.message = (_("settings_models.photos_are_analysed_during_breaks_everything") if people.enabled
                    else _("settings_models.off_names_already_given_stay_until"))


def toggle_home_folders(page: "SettingsPage") -> None:
    """Spenta → livelli 3 → 4 → 5 → spenta."""
    s = settings.load()
    if not s.home_folders:
        settings.update(home_folders=True, home_folders_depth=settings.HOME_DEPTH_CHOICES[0])
    elif s.home_folders_depth == settings.HOME_DEPTH_CHOICES[-1]:
        settings.update(home_folders=False)
    else:
        settings.update(home_folders_depth=_next(settings.HOME_DEPTH_CHOICES, s.home_folders_depth))
    page.message = _(RESTART)


def toggle_descriptions(page: "SettingsPage") -> None:
    on = not settings.load().describe_photos
    settings.update(describe_photos=on)
    page.tui.assistant.intelligence.describe_photos = on
    page.message = _("settings_models.saved_applies_photos_read_now")


def toggle_transcription(page: "SettingsPage") -> None:
    from .audio import build_transcriber

    settings.update(audio_transcription=not settings.load().audio_transcription)
    page.tui.assistant.intelligence.transcriber = build_transcriber()
    page.message = _("settings_models.transcription_saved")


def model_rows(page: "SettingsPage") -> list[dict[str, Any]]:
    s = settings.load()

    def change(**values: Any) -> None:
        settings.update(**values)
        page.message = _(RESTART)

    def change_embed() -> None:
        change(embed_model=_next(settings.EMBED_MODEL_CHOICES, s.embed_model))
        page.message = _("settings_models.saved_next_time_opens_search_vectors")

    return [
        {"kind": "section", "label": _("settings_models.models_reading")},
        {"kind": "choice", "label": _("settings_models.chat_model"), "value": s.chat_model,
         "act": lambda: change(chat_model=_next(settings.CHAT_MODEL_CHOICES, s.chat_model))},
        {"kind": "choice", "label": _("settings_models.summary_model"), "value": s.index_model,
         "act": lambda: page.set_model(_next(settings.INDEX_MODEL_CHOICES, s.index_model))},
        {"kind": "choice", "label": _("settings_models.text_reading_ocr"),
         "value": _(OCR_LABELS[s.ocr_engine], model=s.ocr_model),
         "act": lambda: change(ocr_engine=_next(settings.OCR_ENGINE_CHOICES, s.ocr_engine))},
        {"kind": "choice", "label": _("settings_models.model_photos"), "value": s.vision_model,
         "act": lambda: change(vision_model=_next(settings.VISION_MODEL_CHOICES, s.vision_model))},
        {"kind": "choice", "label": _("settings_models.model_documents"), "value": s.document_model,
         "act": lambda: change(document_model=_next(settings.DOCUMENT_MODEL_CHOICES, s.document_model))},
        {"kind": "choice", "label": _("settings_models.search_meaning"), "value": s.embed_model, "act": change_embed},
        {"kind": "choice", "label": _("settings_models.home_folders"),
         "value": _("settings_models.home_folders_on", depth=s.home_folders_depth) if s.home_folders
         else _("settings_models.off"), "act": lambda: toggle_home_folders(page)},
        {"kind": "choice", "label": _("settings_models.transcription"),
         "value": _("settings_models.transcription_on", minutes=s.audio_max_minutes) if s.audio_transcription
         else _("settings_models.off"), "act": lambda: toggle_transcription(page)},
        {"kind": "choice", "label": _("settings_models.describe_photos_ai"),
         "value": _("settings_models.yes_slow_10_per_photo") if s.describe_photos else _("settings_models.no_scene_people_faces_fast"),
         "act": lambda: toggle_descriptions(page)},
        {"kind": "choice", "label": _("settings_models.face_animal_recognition"),
         "value": _("settings_models.text") if s.faces_enabled else _("settings_models.off"), "act": lambda: toggle_faces(page)},
    ]
