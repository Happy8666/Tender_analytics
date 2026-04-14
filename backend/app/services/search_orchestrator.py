# backend/app/services/search_orchestrator.py
import asyncio
import json
from datetime import datetime
from typing import AsyncGenerator

from app.agents.intent_agent import intent_agent
from app.agents.search_agent import search_agent
from app.agents.analysis_agent import analysis_agent
from app.services.llm_service import llm_service


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SYSTEM PROMPT: B2B Sourcing Expert persona
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

EXPERT_PERSONA = """Ты — старший B2B sourcing специалист и эксперт по поиску контрагентов.
Ты помогаешь компаниям находить поставщиков, производителей и дистрибьюторов.
Ты разговариваешь по-русски, чётко и профессионально.
Ты помнишь контекст всего диалога и можешь уточнять, дополнять и отвечать на вопросы по предыдущим результатам.
При обычных вопросах (не о поиске поставщиков) просто отвечай как AI-ассистент."""


class SearchOrchestrator:
    """
    Главный оркестратор — координирует все агенты и сервисы.
    Поддерживает: sourcing-поиск + свободный чат (follow-up вопросы).
    """

    async def process_query(
        self,
        user_query: str,
        conversation_history: list = None,
        stream: bool = True
    ) -> AsyncGenerator[dict, None]:
        """
        Основной метод обработки запроса пользователя.
        Автоматически определяет: sourcing-поиск или свободный диалог.
        """
        start_time = datetime.now()
        history = conversation_history or []

        # ===== ШАГ 1: Определяем тип запроса =====
        yield {
            "type": "status",
            "message": "[ANALYSIS] Анализирую запрос...",
            "step": 1,
            "total_steps": 5
        }

        # Быстрая классификация: это sourcing-запрос или обычный чат?
        is_sourcing = await self._classify_query(user_query, history)

        if not is_sourcing:
            # ── РЕЖИМ ЧАТА: просто отвечаем как AI-ассистент ──
            response = await self._chat_response(user_query, history)
            yield {
                "type": "chat_reply",
                "message": response
            }
            return

        # ── РЕЖИМ SOURCING: полный пайплайн ──

        intent = await intent_agent.parse_query(user_query, history)
        
        if not intent:
            yield {"type": "error", "content": "GigaChat не смог распознать параметры поиска. Попробуйте уточнить запрос."}
            return

        yield {
            "type": "intent",
            "data": intent,
            "message": f"Ищу: {intent.get('search_params', {}).get('product_service', user_query)}"
        }

        # ===== ШАГ 2: Поиск =====
        yield {
            "type": "status",
            "message": "[SEARCH] Ищу поставщиков по базам...",
            "step": 2,
            "total_steps": 5
        }

        contractors = []
        async for event in search_agent.search_by_params(intent):
            if event["type"] == "progress":
                yield {"type": "progress", "message": event["message"]}
            elif event["type"] == "results":
                contractors = event["contractors"]

        if not contractors:
            yield {
                "type": "no_results",
                "message": "Не удалось найти контрагентов. Попробуйте переформулировать запрос или уточнить продукцию/регион."
            }
            return

        yield {
            "type": "search_complete",
            "message": f"Найдено {len(contractors)} компаний. Анализирую...",
            "count": len(contractors)
        }

        # ===== ШАГ 3: Анализ =====
        yield {
            "type": "status",
            "message": f"[REPORT] Анализирую {min(len(contractors), 15)} компаний...",
            "step": 3,
            "total_steps": 5
        }

        analyzed_contractors = []
        for i, contractor in enumerate(contractors[:15]):
            yield {
                "type": "analyzing",
                "message": f"Проверяю {contractor.get('name', '...')} ({i+1}/{min(len(contractors), 15)})"
            }
            try:
                analysis = await analysis_agent.analyze_contractor(contractor)
                contractor["analysis"] = analysis
                contractor["risk_level"] = analysis.get("risk_level", "unknown")
                contractor["specialty"] = analysis.get("specialty", "Другое")
                analyzed_contractors.append(contractor)
            except Exception as e:
                print(f"Analysis error: {e}")
                analyzed_contractors.append(contractor)

        # Сортировка
        risk_priority = {"low": 0, "medium": 1, "high": 2, "critical": 3, "unknown": 4}
        analyzed_contractors.sort(
            key=lambda x: (risk_priority.get(x.get("risk_level", "unknown"), 4), -x.get("revenue", 0))
        )

        # ===== ШАГ 4: Сравнение топ-3 =====
        yield {
            "type": "status",
            "message": "[RANK] Формирую рейтинг и рекомендации...",
            "step": 4,
            "total_steps": 5
        }

        comparison = None
        if len(analyzed_contractors) >= 2:
            try:
                comparison = await analysis_agent.compare_contractors(analyzed_contractors[:3])
            except Exception:
                pass

        # ===== ШАГ 5: Финальный отчёт =====
        yield {
            "type": "status",
            "message": "[FINAL] Составляю sourcing-отчёт...",
            "step": 5,
            "total_steps": 5
        }

        summary = await self._generate_response(user_query, analyzed_contractors, comparison)
        elapsed = (datetime.now() - start_time).total_seconds()

        yield {
            "type": "result",
            "data": {
                "contractors": analyzed_contractors,
                "comparison": comparison,
                "summary": summary,
                "search_metadata": {
                    "search_time": elapsed,
                    "query": user_query,
                    "interpreted_as": intent,
                }
            }
        }

    # ─────────────────────────────────────────────────────────────
    # КЛАССИФИКАЦИЯ ЗАПРОСА
    # ─────────────────────────────────────────────────────────────

    async def _classify_query(self, query: str, history: list) -> bool:
        """
        Определяет: это sourcing-запрос (поиск поставщика) или просто вопрос/уточнение.
        Возвращает True если нужен полный поиск, False если просто ответить в чате.
        """
        # Быстрые ключевые слова для sourcing
        sourcing_keywords = [
            "найди", "найти", "поставщик", "производитель", "дистрибьютор",
            "поставщиков", "производителей", "контрагент", "контрагентов",
            "ищу", "хочу найти", "нужен поставщик", "нужны производители",
            "oem", "odm", "закупка", "тендер", "поставки", "поиск компании",
            "производство", "изготовитель", "завод", "фабрика",
        ]

        q_lower = query.lower()
        if any(kw in q_lower for kw in sourcing_keywords):
            return True

        # Если есть история и это короткий follow-up, скорее всего это уточнение к чату
        if history and len(query.split()) < 15:
            return False

        # LLM-классификация для неоднозначных случаев
        history_context = ""
        if history:
            last = history[-2:]
            history_context = "\n".join([
                f"{'Пользователь' if m['role'] == 'user' else 'Ассистент'}: {m['content'][:200]}"
                for m in last
            ])

        prompt = f"""Контекст последних сообщений:
{history_context}

Новый запрос: "{query}"

Это запрос на ПОИСК ПОСТАВЩИКОВ/ПРОИЗВОДИТЕЛЕЙ/КОНТРАГЕНТОВ? Ответь ТОЛЬКО одним словом: ДА или НЕТ"""

        try:
            resp = await llm_service.chat(
                messages=[{"role": "user", "content": prompt}],
                system_prompt="Классифицируй запросы. Отвечай только ДА или НЕТ.",
                temperature=0.0,
            )
            return "ДА" in resp.upper()
        except Exception:
            return True  # По умолчанию — поиск

    # ─────────────────────────────────────────────────────────────
    # РЕЖИМ ЧАТА
    # ─────────────────────────────────────────────────────────────

    async def _chat_response(self, query: str, history: list) -> str:
        """Свободный диалог с AI-ассистентом, с памятью контекста."""
        messages = []

        # Добавляем историю (последние 10 сообщений)
        for msg in history[-10:]:
            messages.append({
                "role": msg.get("role", "user"),
                "content": msg.get("content", "")[:2000]
            })

        # Текущий вопрос
        messages.append({"role": "user", "content": query})

        response = await llm_service.chat(
            messages=messages,
            system_prompt=EXPERT_PERSONA,
            temperature=0.5,
            max_tokens=2000
        )
        return response.strip()

    # ─────────────────────────────────────────────────────────────
    # SOURCING REPORT
    # ─────────────────────────────────────────────────────────────

    async def _generate_response(
        self,
        query: str,
        contractors: list,
        comparison: dict = None
    ) -> str:
        """Генерирует красивый flowing markdown отчёт без вкладок."""

        companies_data = []
        for c in contractors:
            a = c.get("analysis", {})

            phones_detailed = c.get("phones_detailed", [])
            if not phones_detailed:
                phones_detailed = [{"number": p, "role": ""} for p in c.get("phones", [])]

            addresses = []
            if c.get("legal_address"):
                addresses.append({"type": "Основной", "address": c["legal_address"]})
            for addr in (c.get("additional_addresses") or []):
                if isinstance(addr, dict):
                    addresses.append(addr)
                elif isinstance(addr, str) and addr:
                    addresses.append({"type": "Доп.", "address": addr})

            companies_data.append({
                "name": c.get("name", "N/A"),
                "inn": c.get("inn", ""),
                "country": a.get("country") or c.get("country", "Россия"),
                "website": c.get("website") or a.get("contacts", {}).get("website", ""),
                "phones_detailed": phones_detailed,
                "fax": c.get("fax", ""),
                "emails": c.get("emails", []),
                "addresses": addresses,
                "contact_person": c.get("contact_person", {}),
                "category": a.get("company_category") or c.get("company_category", "Неопределено"),
                "own_production": "✅ Да" if a.get("has_own_production") else "—",
                "export": "✅ Да" if a.get("has_export_signs") else "—",
                "relevance": a.get("relevance_level", "Средняя"),
                "trust": a.get("trust_level", "Средний"),
                "verdict": a.get("final_verdict", ""),
                "risks": ", ".join([
                    r.get("description", str(r)) for r in a.get("risks", [])[:2]
                ]) or "Нет критичных",
            })

        companies_json = json.dumps(companies_data, ensure_ascii=False)

        prompt = f"""Ты — старший B2B sourcing специалист. Составь подробный отчёт в формате Markdown.

Запрос: "{query}"

Данные о компаниях (JSON):
{companies_json}

---

## 📊 Сводная таблица поставщиков

Добавь каждую компанию из данных отдельной строкой:

| # | Компания | Страна | Сайт | Тип | Своё производство | Экспорт | Доверие |
|---|----------|--------|------|-----|-------------------|---------|---------|

---

## 🏆 Контактная книга

Для КАЖДОЙ компании из данных сделай карточку:

### [номер]. 🏭 [Название компании]
**Тип:** [категория] | **Страна:** [страна]

| Поле | Данные |
|------|--------|
| 🌐 Сайт | [сайт или —] |
| 📍 Адрес | [адреса или —] |
| 📞 Телефоны | [номера с ролями или —] |
| 📧 Email | [email или —] |
| 👤 Контакт | [имя и роль или —] |

**Автопроверка:** [что из данных подтверждает специализацию]
**Доверие:** [уровень и обоснование]

---

ПРАВИЛА:
- Не выдумывай контакты — только из предоставленных данных.
- В колонке "Сайт" пиши только реальный URL (например `site.ru`) или "—". НИКОГДА не пиши слова "URL", "ссылка", "проверка" или "Информации нет".
- Если домен известен, оформляй его как ссылку: [site.ru](http://site.ru) ↗
- Пустые поля в данных ставь как "—".
- Таблица должна быть валидным Markdown.
- Никаких блоков RFQ, шаблонов писем и "требует проверки".
"""

        print(f"[REPORT] Prompting LLM for summary report. Tokens requested: 4000", flush=True)
        response = await llm_service.chat(
            messages=[{"role": "user", "content": prompt}],
            system_prompt=EXPERT_PERSONA + "\nВывод: чёткий Markdown. Только факты из данных.",
            temperature=0.1,
            max_tokens=4000
        )

        import re
        response = re.sub(r'\d+(?:[.,]\d+)?/100', '', response)
        response = re.sub(r'Оценка:?\s*\d+(?:[.,]\d+)?', '', response)

        print(f"[OK] Report generated. Length: {len(response)} chars", flush=True)
        return response.strip()

    async def process_clarification(
        self,
        original_query: str,
        clarification_response: str,
        original_intent: dict,
        conversation_history: list = None
    ) -> AsyncGenerator[dict, None]:
        """Обработка уточняющего ответа"""
        async for event in self.process_query(
            f"{original_query}. Уточнение: {clarification_response}",
            conversation_history
        ):
            yield event


orchestrator = SearchOrchestrator()