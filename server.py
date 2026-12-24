import asyncio, json, os, random, websockets

rooms = {}

async def send(ws, data):
    try:
        await ws.send(json.dumps(data))
    except websockets.ConnectionClosed:
        pass

async def handler(ws, path=None):
    code = None
    my_id = random.randint(2, 999999)
    try:
        async for text in ws:
            data = json.loads(text)
            if code is None:
                if data["type"] == "create":
                    code = "".join(random.choices("ABCDEFGHJKLMNPQRSTUVWXYZ", k=4))
                    rooms[code] = {}
                elif data["type"] == "join" and data["code"] in rooms:
                    code = data["code"]
                else:
                    await send(ws, {"type": "error"})
                    continue
                others = list(rooms[code].items())
                rooms[code][my_id] = ws
                await send(ws, {"type": "joined", "code": code, "id": my_id,
                                "players": [i for i, _ in others]})
                for _, other in others:
                    await send(other, {"type": "new_player", "id": my_id})
                print("Player joined room", code)
            else:
                data["from"] = my_id
                for i, other in list(rooms[code].items()):
                    if i != my_id:
                        await send(other, data)
    finally:
        if code in rooms:
            rooms[code].pop(my_id, None)
            for other in list(rooms[code].values()):
                await send(other, {"type": "left", "id": my_id})
            if not rooms[code]:
                del rooms[code]

async def main():
    port = int(os.environ.get("PORT", 9000))
    async with websockets.serve(handler, "0.0.0.0", port):
        print("Server running on port", port)
        await asyncio.Future()

asyncio.run(main())
