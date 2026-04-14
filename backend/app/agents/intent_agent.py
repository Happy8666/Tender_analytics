# backend/app/agents/intent_agent.py
from app.services.llm_service import llm_service
from app.utils.prompts import INTENT_SYSTEM_PROMPT


class IntentAgent:
    """
    Агент понимания намерений пользователя.
    B2B Sourcing специалист — извлекает параметры поиска из запроса.
    """

    async def parse_query(self, user_query: str, conversation_history: list = None) -> dict:
        """
        Парсит запрос пользователя и извлекает параметры B2B поиска.
        """
        context = ""
        if conversation_history:
            context = "\n".join([
                f"{msg['role']}: {msg['content']}"
                for msg in conversation_history[-10:]
            ])

        prompt = f"""Запрос пользователя: "{user_query}"

{("Контекст диалога:" + context) if context else ""}

Проанализируй запрос и извлеки параметры для поиска B2B контрагентов.
Обязательно верни JSON с полями: intent, is_specific, company_name, search_params.
"""

        schema = """{
    "intent": "search",
    "is_specific": false,
    "company_name": null,
    "search_params": {
        "product_service": "что именно ищем (товар или услуга)",
        "industry": "отрасль",
        "region": "регион поиска (например, Россия)",
        "requirements": "краткие требования к поставщику"
    },
    "search_strategy": "targeted",
    "confidence": 0.9
}"""

        result = await llm_service.structured_output(
            prompt=prompt,
            system_prompt="""Ты — эксперт по B2B сорсингу. 
Твоя цель: выделить параметры для поиска компаний.
ОТВЕЧАЙ СТРОГО В ФОРМАТЕ JSON по схеме.""",
            schema_description=schema
        )

        return result

    async def refine_query(
        self,
        original_params: dict,
        user_response: str
    ) -> dict:
        """Уточнение параметров на основе ответа пользователя"""
        prompt = f"""Исходные параметры поиска: {original_params}
Ответ пользователя: "{user_response}"

Обнови параметры поиска с учётом ответа.
"""

        schema = """{
    "intent": "search",
    "is_specific": false,
    "company_name": null,
    "search_params": {
        "product_service": "что именно ищем",
        "industry": "отрасль",
        "region": "регион",
        "requirements": "требования"
    }
}"""

        return await llm_service.structured_output(
            prompt=prompt,
            system_prompt="Обнови JSON параметры поиска на основе ответа пользователя.",
            schema_description=schema
        )


intent_agent = IntentAgent()