import asyncio
import httpx
import logging
import base64
import uuid

logging.basicConfig(level=logging.DEBUG)

async def test_ngw_gateway():
    print("--- Deep Diagnostic of NGW Gateway (Port 9443) ---")
    
    # Замените на ваши реальные креды из .env если нужно, 
    # но сейчас проверим саму структуру ответа
    creds = "MTI4ODdmZTQtNTQxOS00ZGUyLWIyYTMtYTJmYzFhMzg5OTFjOjVhMjZmMzg4LWJlZDgtNDA0Ni1iNmYwLWU1YWYwYTYxYTYwOQ==" # Тестовые или реальные
    
    auth_url = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
    api_url = "https://ngw.devices.sberbank.ru:9443/api/v1/models"
    
    rquid = str(uuid.uuid4())
    
    async with httpx.AsyncClient(verify=False) as client:
        # 1. Получаем токен
        print(f"\n1. Requesting token from {auth_url}...")
        try:
            auth_resp = await client.post(
                auth_url,
                headers={
                    "Authorization": f"Basic {creds}",
                    "RqUID": rquid,
                    "Content-Type": "application/x-www-form-urlencoded"
                },
                data={"scope": "GIGACHAT_API_PERS"},
                timeout=15
            )
            print(f"Auth Status: {auth_resp.status_code}")
            if auth_resp.status_code != 200:
                print(f"Auth Failed: {auth_resp.text}")
                return
            
            token = auth_resp.json().get("access_token")
            print("Successfully obtained token.")
            
            # 2. Пробуем разные варианты API вызова
            print(f"\n2. Testing API call to {api_url}...")
            
            # Вариант А: Стандартные заголовки
            api_resp = await client.get(
                api_url,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Accept": "application/json"
                }
            )
            print(f"Attempt A (Standard) Status: {api_resp.status_code}")
            
            # Вариант Б: Без порта в Host (если httpx позволяет)
            api_resp_b = await client.get(
                api_url,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Host": "ngw.devices.sberbank.ru"
                }
            )
            print(f"Attempt B (Custom Host) Status: {api_resp_b.status_code}")

        except Exception as e:
            print(f"Unexpected Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_ngw_gateway())
