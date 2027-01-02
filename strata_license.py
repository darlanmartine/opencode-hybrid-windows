# -*- coding: utf-8 -*-
import hashlib, hmac, platform, uuid

MASTER_SECRET = b"STRATA_SOVEREIGN_GLOBAL_2027_DARLAN_9941"

def get_hwid():
    node_id = f"{platform.system()}-{platform.node()}-{uuid.getnode()}"
    digest = hashlib.sha256(node_id.encode("utf-8")).hexdigest().upper()
    return f"STRATA-{digest[:4]}-{digest[4:8]}-{digest[8:12]}"

def gerar_serial_para_hwid(hwid):
    limpo = hwid.strip().upper()
    sig = hmac.new(MASTER_SECRET, limpo.encode("utf-8"), hashlib.sha256).hexdigest().upper()
    return f"PRO-{sig[:4]}-{sig[4:8]}-{sig[8:12]}-{sig[12:16]}"

def validar_serial(hwid, serial_digitado):
    if not serial_digitado:
        return False
    esperado = gerar_serial_para_hwid(hwid)
    return hmac.compare_digest(esperado, serial_digitado.strip().upper())
