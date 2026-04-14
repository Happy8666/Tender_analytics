import asyncio
import os
import sys
import logging

# Настройка логирования
logging.basicConfig(level=logging.DEBUG)
logging.getLogger("httpx").setLevel(logging.DEBUG)
logging.getLogger("httpcore").setLevel(logging.DEBUG)

# Добавляем путь к приложению
sys.path.append("/app")

async def test():
    print("--- Testing GigaChat via LLMService ---")
    try:
        from app.services.llm_service import LLMService
        service = LLMService()
        
        response = await service.chat(
            messages=[{"role": "user", "content": "Привет, как тебя зовут?"}],
            system_prompt="Ты — помощник по поиску подрядчиков."
        )
        
        print("\n✅ SUCCESS!")
        print(f"Response: {response}")
    except Exception as e:
        print("\n❌ FAILED!")
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test())
