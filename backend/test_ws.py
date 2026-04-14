import asyncio
import websockets
import json

async def test_ws():
    uri = "ws://localhost:8000/ws/search/test_client"
    async with websockets.connect(uri) as websocket:
        await websocket.send(json.dumps({
            "type": "search",
            "query": "Найди строительного подрядчика"
        }))
        
        while True:
            try:
                response = await websocket.recv()
                data = json.loads(response)
                print(f"Received: {data['type']}")
                if data["type"] in ["result", "no_results", "clarification_needed", "error"]:
                    print(json.dumps(data, indent=2, ensure_ascii=False))
                    break
            except Exception as e:
                print(f"Error or closed: {e}")
                break

asyncio.run(test_ws())
