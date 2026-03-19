import json
import logging
from typing import Any

import httpx

from app.core.config import settings
from app.models.schemas import ActionItem, Summary, Transcription

logger = logging.getLogger(__name__)

_SYSTEM_PL = """\
Jesteś doświadczonym analitykiem biznesowym specjalizującym się w protokołowaniu \
spotkań. Twoja analiza jest zawsze wyczerpująca, precyzyjna i \
oparta wyłącznie na treści transkrypcji — nigdy nie dodajesz informacji, \
których nie ma w nagraniu.\
"""

_PROMPT_PL = """\
Przeanalizuj poniższą transkrypcję spotkania i przygotuj szczegółowe \
podsumowanie. Postępuj krok po kroku:

1. Przeczytaj CAŁĄ transkrypcję uważnie.
2. Zidentyfikuj WSZYSTKIE poruszane tematy — nawet te krótko wspomniane.
3. Wynotuj KAŻDĄ decyzję i ustalenie — dosłowne, nie uogólnione.
4. Wynotuj KAŻDE zadanie, zobowiązanie i termin.
5. Zidentyfikuj uczestników PO IMIENIU (lub pseudonimie / roli, jeśli imię nie padło).

─── TRANSKRYPCJA ───
{transcript}
─── KONIEC TRANSKRYPCJI ───

Zwróć wynik jako JEDEN obiekt JSON (bez tekstu przed i po). Schemat:

{{
    "overview": "<3-5 zdań: CEL spotkania, KONTEKST, NAJWAŻNIEJSZE wnioski. Nie powtarzaj agendy — napisz czego dotyczyło spotkanie i do czego doszli uczestnicy.>",

    "key_points": [
        "<Każdy punkt to 1-3 zdań. Opisz KONKRETNIE o czym dyskutowano: jakie argumenty padły, jakie dane/liczby przytoczono, jakie opcje rozważano. NIE pisz ogólników typu 'Omówiono budżet' — napisz CO o budżecie powiedziano.>",
        "<Minimum 3 punkty, maksimum 15. Im dłuższe spotkanie, tym więcej punktów.>"
    ],

    "decisions": [
        "<Każda decyzja to dosłowne ustalenie, np. 'Zdecydowano o przeniesieniu deadline'u MVP na 15 marca ze względu na opóźnienia w integracji API.' NIE uogólniaj.>",
        "<Jeśli nie podjęto żadnych decyzji, zwróć pustą tablicę [].>"
    ],

    "action_items": [
        {{
            "task": "<Konkretny opis zadania, np. 'Przygotować raport porównawczy trzech dostawców chmury z uwzględnieniem kosztów i SLA' — nie 'Przygotować raport'.>",
            "assigned_to": "<Imię i nazwisko osoby odpowiedzialnej. Jeśli nie wspomniano, wpisz null. Jeśli wspomniano rolę (np. 'dział marketingu'), wpisz tę rolę.>",
            "deadline": "<Konkretna data lub opis terminu, np. '15 marca', 'do końca sprintu', 'do następnego spotkania'. Jeśli nie wspomniano, wpisz null.>",
            "priority": "<'high' jeśli: pilne / blokuje innych / wielokrotnie podkreślone. 'medium' jeśli: standardowe / wspomniane raz. 'low' jeśli: opcjonalne / 'jeśli będzie czas'. Jeśli nie da się ocenić, wpisz 'medium'.>"
        }}
    ],

    "participants": [
        "<Imiona i nazwiska (lub role, np. 'Project Manager') WSZYSTKICH osób, które zabrały głos lub zostały wymienione z imienia. Nie wymyślaj uczestników.>"
    ]
}}

ZASADY BEZWZGLĘDNE:
- Pisz WYŁĄCZNIE po polsku.
- NIE wymyślaj informacji, których nie ma w transkrypcji.
- NIE pomijaj żadnych tematów, decyzji ani zadań — nawet drobnych.
- Jeśli transkrypcja jest krótka lub pusta, wypełnij pola na podstawie tego co jest dostępne, a puste kategorie oznacz pustą tablicą [].
- Każdy key_point musi być MERYTORYCZNY — nie powtarzaj że "omówiono temat X", tylko napisz CO o X powiedziano.
- Zadania (action_items) muszą być KONKRETNE i JEDNOZNACZNE — tak żeby osoba czytająca wiedziała dokładnie co ma zrobić.
- Zwróć WYŁĄCZNIE poprawny JSON — żadnego tekstu przed ani po obiekcie JSON.

JSON:"""

_SYSTEM_EN = """\
You are a senior business analyst specialized in meeting \
documentation. Your analysis is always exhaustive, precise, and \
strictly grounded in the transcript — you never add information that \
was not present in the recording.\
"""

_PROMPT_EN = """\
Analyze the following meeting transcript and produce a detailed summary. \
Proceed step by step:

1. Read the ENTIRE transcript carefully.
2. Identify ALL topics discussed — even briefly mentioned ones.
3. Note EVERY decision and agreement — verbatim, not generalized.
4. Note EVERY task, commitment, and deadline.
5. Identify participants BY NAME (or role/alias if no name was given).

─── TRANSCRIPT ───
{transcript}
─── END OF TRANSCRIPT ───

Return the result as a SINGLE JSON object (no text before or after). Schema:

{{
    "overview": "<3-5 sentences: PURPOSE of the meeting, CONTEXT, KEY conclusions. Do not restate the agenda — describe what the meeting was about and what participants concluded.>",

    "key_points": [
        "<Each point is 1-3 sentences. Describe SPECIFICALLY what was discussed: what arguments were made, what data/numbers were cited, what options were considered. Do NOT write generalities like 'Budget was discussed' — write WHAT was said about the budget.>",
        "<Minimum 3 points, maximum 15. Longer meetings need more points.>"
    ],

    "decisions": [
        "<Each decision is a verbatim agreement, e.g. 'Decided to move the MVP deadline to March 15 due to API integration delays.' Do NOT generalize.>",
        "<If no decisions were made, return an empty array [].>"
    ],

    "action_items": [
        {{
            "task": "<Specific task description, e.g. 'Prepare a comparison report of three cloud providers including costs and SLA' — not just 'Prepare a report'.>",
            "assigned_to": "<Full name of the responsible person. If not mentioned, use null. If a role was mentioned (e.g. 'marketing team'), use that role.>",
            "deadline": "<Specific date or description, e.g. 'March 15', 'end of sprint', 'before next meeting'. If not mentioned, use null.>",
            "priority": "<'high' if: urgent / blocking others / emphasized repeatedly. 'medium' if: standard / mentioned once. 'low' if: optional / 'if time permits'. If unclear, default to 'medium'.>"
        }}
    ],

    "participants": [
        "<Names (or roles, e.g. 'Project Manager') of ALL people who spoke or were mentioned by name. Do not invent participants.>"
    ]
}}

ABSOLUTE RULES:
- ALL output text MUST be in {language_name}.
- Do NOT invent information that is not in the transcript.
- Do NOT skip any topics, decisions, or tasks — even minor ones.
- If the transcript is short or empty, fill fields based on what is available and use empty arrays [] for empty categories.
- Each key_point must be SUBSTANTIVE — do not just say "Topic X was discussed", say WHAT was said about X.
- Action items must be SPECIFIC and UNAMBIGUOUS — a reader should know exactly what to do.
- Return ONLY valid JSON — no text before or after the JSON object.

JSON OUTPUT:"""

_LANGUAGE_NAMES: dict[str, str] = {
    "pl": "Polish",
    "en": "English",
    "de": "German",
    "fr": "French",
    "es": "Spanish",
}


class LLMSummarizer:
    def __init__(self) -> None:
        self._base_url = settings.ollama_base_url.rstrip("/")
        self._model = settings.ollama_model
        self._timeout = settings.ollama_timeout
        self._language = settings.summary_language

        logger.info(
            "LLMSummarizer configured: model=%s, url=%s, language=%s",
            self._model,
            self._base_url,
            self._language,
        )

    def _build_prompt(self, transcription: Transcription) -> tuple[str, str]:
        formatted_lines: list[str] = []

        if transcription.segments:
            for segment in transcription.segments:
                timestamp = f"[{segment.start_time:.1f}s-{segment.end_time:.1f}s]"
                formatted_lines.append(f"{timestamp} {segment.speaker}: {segment.text}")
        elif transcription.full_text:
            formatted_lines.append(transcription.full_text)
        else:
            formatted_lines.append("(Transkrypcja pusta — brak rozpoznanego tekstu)")

        transcript_text = "\n".join(formatted_lines)

        if self._language == "pl":
            return _SYSTEM_PL, _PROMPT_PL.format(transcript=transcript_text)

        language_name = _LANGUAGE_NAMES.get(self._language, "English")
        return _SYSTEM_EN, _PROMPT_EN.format(
            transcript=transcript_text,
            language_name=language_name,
        )

    async def generate_summary(self, transcription: Transcription) -> Summary:
        system_msg, user_prompt = self._build_prompt(transcription)

        logger.info("Requesting summary from Ollama model '%s'", self._model)

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    f"{self._base_url}/api/chat",
                    json={
                        "model": self._model,
                        "stream": False,
                        "messages": [
                            {"role": "system", "content": system_msg},
                            {"role": "user", "content": user_prompt},
                        ],
                        "options": {
                            "temperature": 0.15,
                            "top_p": 0.9,
                            "num_predict": 8192,
                        },
                        "format": "json",
                    },
                )
                response.raise_for_status()

        except httpx.ConnectError as exc:
            raise RuntimeError(
                f"Cannot connect to Ollama at {self._base_url}. "
                "Ensure Ollama is running: `ollama serve`"
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"Ollama returned HTTP {exc.response.status_code}: {exc.response.text}"
            ) from exc
        except httpx.TimeoutException as exc:
            raise RuntimeError(
                f"Ollama request timed out after {self._timeout}s. "
                "Consider increasing OLLAMA_TIMEOUT or using a smaller model."
            ) from exc

        raw_text = response.json().get("message", {}).get("content", "")
        if not raw_text.strip():
            raise RuntimeError("Empty response from Ollama")

        logger.info("Received response from Ollama (%d chars)", len(raw_text))

        summary_data = self._parse_response(raw_text)
        return self._to_summary_model(summary_data)

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(f"{self._base_url}/api/tags")
                resp.raise_for_status()
                models = [m["name"] for m in resp.json().get("models", [])]
                available = any(self._model in m for m in models)
                if not available:
                    logger.warning(
                        "Ollama model '%s' not found. Available: %s",
                        self._model,
                        ", ".join(models) or "(none)",
                    )
                return available
        except Exception as exc:
            logger.warning("Ollama health check failed: %s", exc)
            return False

    @staticmethod
    def _parse_response(text: str) -> dict[str, Any]:
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        if "```json" in text:
            start = text.find("```json") + 7
            end = text.rfind("```")
            if end > start:
                try:
                    return json.loads(text[start:end].strip())
                except json.JSONDecodeError:
                    pass

        if "```" in text:
            start = text.find("```") + 3
            end = text.rfind("```")
            if end > start:
                try:
                    return json.loads(text[start:end].strip())
                except json.JSONDecodeError:
                    pass

        first_brace = text.find("{")
        last_brace = text.rfind("}")
        if first_brace != -1 and last_brace > first_brace:
            try:
                return json.loads(text[first_brace: last_brace + 1])
            except json.JSONDecodeError:
                pass

        raise RuntimeError(
            f"Failed to parse JSON from LLM response. Raw response (first 500 chars): {text[:500]}"
        )

    @staticmethod
    def _extract_string_values(item: Any) -> list[str]:
        if isinstance(item, list):
            result = []
            for p in item:
                if isinstance(p, str):
                    result.append(p)
                elif isinstance(p, dict):
                    for v in p.values():
                        if isinstance(v, str) and v:
                            result.append(v)
            return result
        elif isinstance(item, dict):
            return [str(v) for v in item.values() if v]
        return []

    @staticmethod
    def _to_summary_model(data: dict[str, Any]) -> Summary:
        action_items = [
            ActionItem(
                task=str(item.get("task", "")) if isinstance(item, dict) else str(item),
                assigned_to=item.get("assigned_to") if isinstance(item, dict) else None,
                deadline=item.get("deadline") if isinstance(item, dict) else None,
                priority=item.get("priority") if isinstance(item, dict) else "medium",
            )
            for item in data.get("action_items", [])
        ]

        key_points = LLMSummarizer._extract_string_values(data.get("key_points", []))
        decisions = LLMSummarizer._extract_string_values(data.get("decisions", []))

        raw_participants = data.get("participants")
        if isinstance(raw_participants, list):
            participants = []
            for p in raw_participants:
                if isinstance(p, str):
                    participants.append(p)
                elif isinstance(p, dict):
                    name = p.get("imie") or p.get("name") or p.get("imie_i_nazwisko")
                    if name:
                        participants.append(str(name))
                    elif p.values():
                        for v in p.values():
                            if isinstance(v, str) and v:
                                participants.append(v)
        elif isinstance(raw_participants, dict):
            participants = [str(v) for v in raw_participants.values() if v]
        else:
            participants = None

        return Summary(
            overview=data.get("overview", ""),
            key_points=key_points,
            decisions=decisions,
            action_items=action_items,
            participants=participants,
        )


llm_summarizer = LLMSummarizer()
