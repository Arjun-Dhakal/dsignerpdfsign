import websocket
import json
import base64


def sign_pdf_ws(file_path):
    ws = websocket.create_connection("wss://127.0.0.1:8080", timeout=20)

    with open(file_path, "rb") as f:
        pdf_base64 = base64.b64encode(f.read()).decode()

    payload = {
        "action": "signPdf",
        "input": pdf_base64,
        "signPage": "all",
        "coordinates": "400,100,600,200",
        "location": "Kathmandu",
        "textStamp": 0,
    }

    ws.send(json.dumps(payload))

    result = ws.recv()
    ws.close()

    return result