import json
import sys
from typing import AsyncGenerator, Optional
from openai import AsyncOpenAI
from anthropic import AsyncAnthropic

from app.config import settings

try:
    from gigachat import GigaChat
    from gigachat.models import Chat, Messages, MessagesRole
except ImportError:
    GigaChat = None
    Chat = None
    Messages = None
    MessagesRole = None


class LLMService:
    """Универсальный сервис для работы с LLM"""

    def __init__(self):
        self.provider = settings.LLM_PROVIDER
        if self.provider == "openai":
            self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        elif self.provider == "openrouter":
            self.client = AsyncOpenAI(
                api_key=settings.OPENROUTER_API_KEY,
                base_url="https://openrouter.ai/api/v1",
                default_headers={
                    "HTTP-Referer": "https://github.com/contractor-search",
                    "X-Title": "Contractor Search System",
                }
            )
        elif self.provider == "anthropic":
            self.client = AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        elif self.provider == "local":
            self.client = AsyncOpenAI(
                base_url=f"{settings.LOCAL_LLM_URL}/v1",
                api_key="ollama"
            )
        elif self.provider == "gigachat":
            if GigaChat:
                creds = settings.GIGACHAT_CREDENTIALS.strip() if settings.GIGACHAT_CREDENTIALS else None
                self.client = GigaChat(
                    credentials=creds,
                    verify_ssl_certs=settings.GIGACHAT_VERIFY_SSL,
                    scope=settings.GIGACHAT_SCOPE,
                    model=settings.GIGACHAT_MODEL
                )
            else:
                self.client = None

    async def chat(
        self,
        messages: list[dict],
        system_prompt: str = "",
        temperature: float = 0.3,
        max_tokens: int = 4096,
        response_format: Optional[dict] = None
    ) -> str:
        """Обычный запрос к LLM"""
        full_messages = []
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        full_messages.extend(messages)

        if self.provider in ("openai", "openrouter", "local"):
            kwargs = {
                "model": settings.LLM_MODEL,
                "messages": full_messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            if response_format:
                kwargs["response_format"] = response_format

            response = await self.client.chat.completions.create(**kwargs)
            return response.choices[0].message.content

        elif self.provider == "anthropic":
            response = await self.client.messages.create(
                model=settings.LLM_MODEL,
                system=system_prompt,
                messages=full_messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return response.content[0].text

        elif self.provider == "gigachat":
            if not self.client:
                return "Ошибка: Библиотека GigaChat не установлена"
            
            # Конвертация сообщений в формат GigaChat
            payload_messages = []
            if system_prompt:
                payload_messages.append(Messages(role=MessagesRole.SYSTEM, content=system_prompt))
            for m in messages:
                role = MessagesRole.USER if m["role"] == "user" else MessagesRole.ASSISTANT
                payload_messages.append(Messages(role=role, content=m["content"]))

            payload = Chat(
                messages=payload_messages,
                temperature=temperature,
                max_tokens=max_tokens,
                model=settings.GIGACHAT_MODEL
            )
            response = await self.client.achat(payload)
            return response.choices[0].message.content

    async def chat_stream(
        self,
        messages: list[dict],
        system_prompt: str = ""
    ) -> AsyncGenerator[str, None]:
        """Стриминг ответа"""
        full_messages = []
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        full_messages.extend(messages)

        if self.provider in ("openai", "openrouter", "local"):
            stream = await self.client.chat.completions.create(
                model=settings.LLM_MODEL,
                messages=full_messages,
                stream=True,
            )
            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        elif self.provider == "gigachat":
            payload_messages = []
            if system_prompt:
                payload_messages.append(Messages(role=MessagesRole.SYSTEM, content=system_prompt))
            for m in messages:
                role = MessagesRole.USER if m["role"] == "user" else MessagesRole.ASSISTANT
                payload_messages.append(Messages(role=role, content=m["content"]))

            payload = Chat(messages=payload_messages)
            async for chunk in self.client.astream(payload):
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

    async def structured_output(
        self,
        prompt: str,
        system_prompt: str,
        schema_description: str
    ) -> dict:
        """Получить структурированный JSON ответ"""
        full_prompt = f"""{prompt}

Ответь строго в формате JSON согласно схеме:
{schema_description}

Только JSON, без markdown и пояснений."""

        response = await self.chat(
            messages=[{"role": "user", "content": full_prompt}],
            system_prompt=system_prompt,
            temperature=0.1,
        )

        # Очистка от markdown
        response = response.strip()
        if not response:
            print(f"⚠️ LLM returned empty response for structured output. Provider: {self.provider}", file=sys.stderr, flush=True)
            return {}

        if response.startswith("```"):
            if "json" in response[:20]:
                response = response.split("json", 1)[1]
            else:
                response = response.split("\n", 1)[1]
            response = response.rsplit("```", 1)[0]
        
        response = response.strip()

        try:
            return json.loads(response)
        except json.JSONDecodeError as e:
            print(f"❌ Failed to decode JSON from {self.provider}. Raw response:\n{response}", file=sys.stderr, flush=True)
            try:
                start = response.find("{")
                end = response.rfind("}") + 1
                if start != -1 and end != 0:
                    return json.loads(response[start:end])
            except:
                pass
            print(f"❌ Critical: Could not extract valid JSON from {self.provider}", file=sys.stderr, flush=True)
            return {}

    async def get_embedding(self, text: str) -> list[float]:
        """Получить эмбеддинг текста"""
        if settings.LLM_PROVIDER in ("openai", "openrouter", "local"):
            response = await self.client.embeddings.create(
                model=settings.EMBEDDING_MODEL,
                input=text,
            )
            return response.data[0].embedding


llm_service = LLMService()