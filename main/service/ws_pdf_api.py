import websocket
import json
import base64

def sign_pdf_ws(file_path):

    url = "ws://127.0.0.1:8080"   # your websocket API

    # convert file → base64
    with open(file_path, "rb") as f:
        pdf_base64 = base64.b64encode(f.read()).decode("utf-8")

    payload = {
        "action": "signPdf",
        "input": pdf_base64,
        "signPage": "all",
        "coordinates": "400,100,600,200",
        "location": "Kathmandu",
        "textStamp": 0
    }

    # connect websocket
    ws = websocket.create_connection(url)

    # send request
    ws.send(json.dumps(payload))

    # receive response (signed PDF)
    response = ws.recv()

    ws.close()

    return response