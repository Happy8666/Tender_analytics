import asyncio
import os
import sys
import json
import logging
from dotenv import load_dotenv

# Включаем детальное логирование для отладки сетевых запросов
logging.basicConfig(level=logging.DEBUG)
logging.getLogger("httpx").setLevel(logging.DEBUG)
logging.getLogger("httpcore").setLevel(logging.DEBUG)

# Добавляем путь к backend, чтобы импортировать наши сервисы
sys.path.append(os.path.join(os.getcwd(), "backend"))

async def test_giga():
    load_dotenv()
    
    print("\n--- Testing GigaChat Connection with Debug Logs ---")
    from app.services.llm_service import llm_service
    
    test_prompt = "Привет"
    print(f"Sending prompt: {test_prompt}")
    
    try:
        # Тестируем прямой чат
        response = await llm_service.chat([{"role": "user", "content": test_prompt}])
        print(f"\n✅ Success Response: {response}")
        
    except Exception as e:
        print(f"\n❌ Final Error: {e}")
        import trace
        # traceback уже выведен логгером DEBUG

async def test_aiohttp():
    import aiohttp
    print("\n--- Testing connectivity with aiohttp (fallback test) ---")
    try:
        async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(verify_ssl=False)) as session:
            async with session.get('https://gigachat.devices.sberbank.ru/api/v1/models') as resp:
                print(f"aiohttp status: {resp.status}")
                text = await resp.text()
                print(f"aiohttp response partial: {text[:100]}")
    except Exception as e:
        print(f"❌ aiohttp error: {e}")

if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.run_until_complete(test_aiohttp())
    loop.run_until_complete(test_giga())
