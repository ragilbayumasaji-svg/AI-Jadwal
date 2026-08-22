"""
FitStyle Butler - Push Notification Service
Pakai Web Push standar (VAPID) - PENTING: cuma jalan di HTTPS atau localhost.
Generate VAPID key pair dulu sebelum dipakai (lihat README).
"""
import json
import os
from pywebpush import webpush, WebPushException

VAPID_PRIVATE_KEY = os.environ.get("VAPID_PRIVATE_KEY", "")
VAPID_CLAIMS_EMAIL = os.environ.get("VAPID_CLAIMS_EMAIL", "mailto:admin@example.com")


def send_push(subscription: dict, title: str, body: str):
    if not VAPID_PRIVATE_KEY:
        print("[push_service] VAPID_PRIVATE_KEY belum diset, skip pengiriman push.")
        return False
    try:
        webpush(
            subscription_info={
                "endpoint": subscription["endpoint"],
                "keys": {
                    "p256dh": subscription["p256dh"],
                    "auth": subscription["auth"],
                },
            },
            data=json.dumps({"title": title, "body": body}),
            vapid_private_key=VAPID_PRIVATE_KEY,
            vapid_claims={"sub": VAPID_CLAIMS_EMAIL},
        )
        return True
    except WebPushException as ex:
        print(f"[push_service] Gagal kirim push: {ex}")
        return False
