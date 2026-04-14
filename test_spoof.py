import asyncio
import httpx
import ssl
import logging

logging.basicConfig(level=logging.DEBUG)
logging.getLogger("httpx").setLevel(logging.DEBUG)
logging.getLogger("httpcore").setLevel(logging.DEBUG)

async def test_spoofing():
    print("--- Testing GigaChat with Chrome Spoofing ---")
    
    # Рекордно короткий список шифров и TLS 1.2
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.maximum_version = ssl.TLSVersion.TLSv1_2
    context.set_ciphers('ECDHE-RSA-AES128-GCM-SHA256')
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE

    # Маскируемся под Chrome на Windows
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
        "Accept": "application/json",
        "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
        "Cache-Control": "no-cache",
        "Pragma": "no-cache",
        "sec-ch-ua": '"Google Chrome";v="123", "Not:A-Brand";v="8", "Chromium";v="123"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
    }

    try:
        async with httpx.AsyncClient(verify=context, headers=headers, http2=False) as client:
            resp = await client.get('https://gigachat.devices.sberbank.ru/api/v1/models', timeout=15)
            print(f"✅ SUCCESS! Status: {resp.status_code}")
            print(f"Response: {resp.text[:200]}")
    except Exception as e:
        print(f"❌ FAILED! Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_spoofing())
