"""
Agente ZK9500 - WebSocket localhost:8181
Conecta el lector biometrico con el sistema web del hotel
"""

import asyncio
import websockets
import json
import ctypes
import ctypes.util
import base64
import sys
import os

PORT = 8181
DLL_PATH = r"C:\Windows\System32\libzkfp.dll"
IMG_WIDTH  = 300
IMG_HEIGHT = 400
IMG_SIZE   = IMG_WIDTH * IMG_HEIGHT
TPL_SIZE   = 2048

# Carga el SDK
try:
    zk = ctypes.CDLL(DLL_PATH)
except Exception as e:
    print(f"[ERROR] No se pudo cargar libzkfp.dll: {e}")
    print("[INFO]  Asegurese de haber instalado el ZKFinger SDK (setup.exe)")
    input("Presione Enter para cerrar...")
    sys.exit(1)

# Tipos de retorno
zk.ZKFPM_Init.restype              = ctypes.c_int
zk.ZKFPM_Terminate.restype         = ctypes.c_int
zk.ZKFPM_GetDeviceCount.restype    = ctypes.c_int
zk.ZKFPM_OpenDevice.restype        = ctypes.c_void_p
zk.ZKFPM_CloseDevice.restype       = ctypes.c_int
zk.ZKFPM_AcquireFingerprint.restype = ctypes.c_int

device   = None
capturing = False

def init_sdk():
    global device
    ret = zk.ZKFPM_Init()
    if ret != 0:
        raise Exception(f"ZKFPM_Init fallo: {ret}")
    print("[ZK] SDK inicializado")

    count = zk.ZKFPM_GetDeviceCount()
    if count == 0:
        raise Exception("No se encontro ningun lector ZK conectado")
    print(f"[ZK] {count} lector(es) encontrado(s)")

    device = zk.ZKFPM_OpenDevice(0)
    if not device:
        raise Exception("No se pudo abrir el dispositivo")
    print("[ZK] Lector listo")

def capture_fingerprint():
    img_buf = ctypes.create_string_buffer(IMG_SIZE)
    tpl_buf = ctypes.create_string_buffer(TPL_SIZE)
    img_len = ctypes.c_uint(IMG_SIZE)
    tpl_len = ctypes.c_uint(TPL_SIZE)

    ret = zk.ZKFPM_AcquireFingerprint(
        ctypes.c_void_p(device),
        img_buf, ctypes.c_uint(IMG_SIZE), ctypes.byref(img_len),
        tpl_buf, ctypes.byref(tpl_len)
    )
    return ret, tpl_buf.raw[:tpl_len.value], img_buf.raw[:img_len.value]

async def handle(websocket):
    global capturing
    print("[WS] Cliente conectado")
    await websocket.send(json.dumps({"type": "ready", "message": "Lector listo"}))

    async for raw in websocket:
        try:
            msg = json.loads(raw)
        except:
            continue

        if msg.get("type") == "capture":
            if capturing:
                await websocket.send(json.dumps({"type": "error", "message": "Captura en curso"}))
                continue

            capturing = True
            await websocket.send(json.dumps({"type": "waiting", "message": "Coloque el dedo en el lector..."}))

            # Intenta capturar hasta 30 veces (15 segundos)
            captured = False
            for _ in range(30):
                if not capturing:
                    await websocket.send(json.dumps({"type": "cancelled"}))
                    break

                ret, tpl, img = capture_fingerprint()
                if ret == 0 and len(tpl) > 0:
                    captured = True
                    capturing = False
                    await websocket.send(json.dumps({
                        "type":     "captured",
                        "template": base64.b64encode(tpl).decode(),
                        "image":    base64.b64encode(img).decode(),
                    }))
                    break
                await asyncio.sleep(0.5)

            if not captured and capturing:
                capturing = False
                await websocket.send(json.dumps({"type": "error", "message": "Tiempo de espera agotado"}))

        elif msg.get("type") == "cancel":
            capturing = False

    print("[WS] Cliente desconectado")

async def main():
    init_sdk()
    print(f"[WS] Escuchando en ws://127.0.0.1:{PORT}")
    async with websockets.serve(handle, "127.0.0.1", PORT):
        await asyncio.Future()  # corre para siempre

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:
        print(f"[ERROR] {e}")
        input("Presione Enter para cerrar...")
    finally:
        if device:
            zk.ZKFPM_CloseDevice(ctypes.c_void_p(device))
        zk.ZKFPM_Terminate()
