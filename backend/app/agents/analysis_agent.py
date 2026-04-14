# backend/app/agents/analysis_agent.py
from app.services.llm_service import llm_service


class AnalysisAgent:
    """
    Агент анализа — оценивает контрагентов по стандартам B2B sourcing:
    собственное производство, экспортный опыт, кастомизация, уровень доверия.
    """

    async def analyze_contractor(self, contractor_data: dict) -> dict:
        """Комплексный B2B sourcing анализ контрагента"""
        prompt = f"""Проведи оценку потенциального поставщика для B2B закупки.

Данные о контрагенте:
{self._format_contractor_data(contractor_data)}

ПРАВИЛА ОЦЕНКИ:
- ЗАПРЕЩЕНО выдумывать факты — только то, что есть в данных.
- Если подтверждение слабое — пиши "требует ручной проверки".
- Определи категорию компании: Производитель / OEM/ODM / Контрактное производство / Дистрибьютор / Неопределено.
- Исключи из рассмотрения как ненадёжных: маркетплейсы, агрегаторы, компании без сайта.
- Оцени признаки собственного производства (упоминание заводов, цехов, ОКВЭД производственный).
- Оцени признаки экспорта (валютные счета, ВЭД, международные сертификаты, иностранные партнёры).
- ВЫНЕСИ ОДИН ИТОГОВЫЙ ВЕРДИКТ: АБСОЛЮТНО НАДЕЖЕН / РЕЗЕРВ / НЕ РЕКОМЕНДУЕТСЯ.

ЗАПРЕЩЕНО:
- Числовые оценки типа "72/100".
- Фразы "требуется дополнительная проверка" — ты и есть проверка, делай вывод сам.
"""

        schema = """{
    "specialty": "краткая специализация (например: Производитель шнеков, Поставщик труб)",
    "company_category": "Производитель | OEM/ODM | Контрактное производство | Дистрибьютор | Неопределено",
    "country": "страна регистрации или операций",

    "has_own_production": true,
    "has_export_signs": false,
    "has_customization": false,
    "product_confirmed": true,

    "confirmation_basis": "Сайт с продуктом | Тендерная история | ЕГРЮЛ-реестры | Слабое подтверждение | Требует ручной проверки",

    "relevance_level": "Высокая | Средняя | Низкая",
    "trust_level": "Высокий | Средний | Низкий | Требует ручной проверки",

    "risk_level": "low | medium | high | critical",

    "scores": {
        "financial_stability": {"details": "..."},
        "legal_cleanliness": {"details": "..."},
        "experience": {"details": "..."},
        "reputation": {"details": "..."}
    },

    "risks": [
        {"type": "тип риска", "severity": "low|medium|high", "description": "описание"}
    ],

    "advantages": ["преимущество 1", "..."],
    "red_flags": ["красный флаг 1", "..."],

    "exclusion_flags": {
        "is_marketplace": false,
        "is_aggregator": false,
        "no_website": false,
        "no_product_confirmation": false
    },

    "final_verdict": "АБСОЛЮТНО НАДЕЖЕН | РЕЗЕРВ | НЕ РЕКОМЕНДУЕТСЯ",
    "recommendation": "Категоричная и окончательная резолюция об утверждении или отказе в допуске",

    "summary": "краткое резюме в 2-3 предложения",

    "contacts": {
        "website": "URL",
        "phones": ["+7...", "..."],
        "emails": ["...", "..."],
        "addresses": ["...", "..."]
    }
}"""

        result = await llm_service.structured_output(
            prompt=prompt,
            system_prompt="""Ты — автономный эксперт по B2B sourcing и экономической безопасности.
Оцениваешь поставщиков для закупочного отдела. Принимаешь финальное решение сам.
Приоритет: точность > количество. Если данных мало — ставь "Требует ручной проверки" в trust_level.
Никаких обтекаемых формулировок — только конкретные факты и жёсткий вывод.""",
            schema_description=schema
        )

        return result

    async def compare_contractors(self, contractors: list[dict]) -> dict:
        """Сравнительный анализ нескольких контрагентов"""
        prompt = f"""Сравни следующих контрагентов для тендерного отдела:

{self._format_multiple_contractors(contractors)}

Определи лучшего кандидата и объясни почему."""

        schema = """{
    "ranking": [
        {"name": "...", "rank": 1, "reason": "..."}
    ],
    "comparison_table": {
        "criteria": ["критерий1", "критерий2"],
        "summary": {"Компания1": "краткое описание фактов", "Компания2": "..."}
    },
    "winner": "название лучшего",
    "recommendation": "развёрнутая рекомендация",
    "caveats": ["оговорки и предупреждения"]
}"""

        return await llm_service.structured_output(
            prompt=prompt,
            system_prompt="Эксперт по сравнительному анализу B2B поставщиков.",
            schema_description=schema
        )

    async def generate_due_diligence_report(self, contractor_data: dict) -> str:
        """Генерация полного отчёта due diligence"""
        prompt = f"""Сгенерируй профессиональный отчёт Due Diligence по контрагенту:

{self._format_contractor_data(contractor_data)}

Отчёт должен включать:
1. Общая информация о компании
2. Анализ финансового состояния
3. Юридическая проверка
4. Анализ деловой репутации
5. Оценка рисков
6. Выводы и рекомендации

Формат: структурированный текст для тендерного отдела."""

        report = await llm_service.chat(
            messages=[{"role": "user", "content": prompt}],
            system_prompt="""Ты составляешь профессиональные отчёты Due Diligence.
Стиль: деловой, конкретный, с фактами и цифрами.""",
            max_tokens=8000,
        )

        return report

    def _format_contractor_data(self, data: dict) -> str:
        """Форматирование данных для промпта"""
        sections = []

        if data.get("name"):
            sections.append(f"Название: {data['name']}")
        if data.get("inn"):
            sections.append(f"ИНН: {data['inn']}")
        if data.get("country"):
            sections.append(f"Страна: {data['country']}")
        if data.get("registration_date"):
            sections.append(f"Дата регистрации: {data['registration_date']}")
        if data.get("director_name"):
            sections.append(f"Руководитель: {data['director_name']}")
        if data.get("revenue"):
            sections.append(f"Выручка: {data['revenue']:,.0f} руб.")
        if data.get("profit"):
            sections.append(f"Прибыль: {data['profit']:,.0f} руб.")
        if data.get("employees_count"):
            sections.append(f"Сотрудники: {data['employees_count']}")
        if data.get("court_cases"):
            sections.append(f"Судебные дела: {len(data['court_cases'])} шт.")
        if data.get("tender_history"):
            sections.append(f"Тендеры: {len(data['tender_history'])} шт.")
        if data.get("reviews"):
            sections.append(f"Отзывы: {len(data['reviews'])} шт.")

        # Контакты (чтобы AI мог подтвердить наличие сайта)
        if data.get("website"):
            sections.append(f"Сайт: {data['website']}")
        if data.get("phones"):
            sections.append(f"Телефоны: {', '.join(data['phones'])}")
        if data.get("emails"):
            sections.append(f"Email: {', '.join(data['emails'])}")
        if data.get("additional_addresses"):
            sections.append(f"Доп. адреса: {'; '.join(data['additional_addresses'])}")

        # Веб-упоминания для оценки
        if data.get("description"):
            sections.append(f"Описание (из сети): {data['description'][:500]}")
        if data.get("web_mentions"):
            mentions_text = " | ".join([
                m.get("content", "")[:200] for m in data["web_mentions"][:3]
            ])
            if mentions_text:
                sections.append(f"Веб-упоминания: {mentions_text}")

        return "\n".join(sections)

    def _format_multiple_contractors(self, contractors: list) -> str:
        return "\n---\n".join([
            self._format_contractor_data(c) for c in contractors
        ])


analysis_agent = AnalysisAgent()