import asyncio
import os
import sys
import ssl
import logging
from dotenv import load_dotenv

logging.basicConfig(level=logging.DEBUG)
logging.getLogger("httpx").setLevel(logging.DEBUG)
logging.getLogger("httpcore").setLevel(logging.DEBUG)

sys.path.append(os.path.join(os.getcwd(), "backend"))

async def test_tls12():
    import httpx
    print("\n--- Testing connectivity with FORCED TLS 1.2 ---")
    
    # Создаем контекст TLS 1.2
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.maximum_version = ssl.TLSVersion.TLSv1_2
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    
    try:
        async with httpx.AsyncClient(verify=context) as client:
            resp = await client.get('https://gigachat.devices.sberbank.ru/api/v1/models', timeout=10)
            print(f"TLS 1.2 status: {resp.status_code}")
            print(f"Response: {resp.text[:100]}")
    except Exception as e:
        print(f"❌ TLS 1.2 error: {e}")

async def test_standard_verify_false():
    import httpx
    print("\n--- Testing connectivity with verify=False (Standard) ---")
    try:
        async with httpx.AsyncClient(verify=False) as client:
            resp = await client.get('https://gigachat.devices.sberbank.ru/api/v1/models', timeout=10)
            print(f"Standard verify=False status: {resp.status_code}")
    except Exception as e:
        print(f"❌ Standard verify=False error: {e}")

if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.run_until_complete(test_tls12())
    loop.run_until_complete(test_standard_verify_false())
