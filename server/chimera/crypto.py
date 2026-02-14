from __future__ import annotations

import os
import secrets
import hmac
import hashlib

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

NONCE_SIZE = 12
KEY_SIZE = 32
TAG_SIZE = 16


HMAC_SIZE = 32


def generate_key() -> bytes:
    return secrets.token_bytes(KEY_SIZE)


def encrypt(plaintext: bytes, key: bytes) -> bytes:
    if len(key) != KEY_SIZE:
        raise ValueError(f"Key must be {KEY_SIZE} bytes, got {len(key)}")

    nonce = os.urandom(NONCE_SIZE)
    aesgcm = AESGCM(key)
    ct_with_tag = aesgcm.encrypt(nonce, plaintext, None)
    
    data = nonce + ct_with_tag
    mac = hmac.new(key, data, hashlib.sha256).digest()
    return data + mac


def decrypt(blob: bytes, key: bytes, fallback_keys: list[bytes] | None = None) -> bytes:
    try:
        return _decrypt_single(blob, key)
    except Exception as e:
        if not fallback_keys:
            raise e
            
        for k in fallback_keys:
            try:
                return _decrypt_single(blob, k)
            except Exception:
                continue
        raise e


def _decrypt_single(blob: bytes, key: bytes) -> bytes:
    if len(key) != KEY_SIZE:
        raise ValueError(f"Key must be {KEY_SIZE} bytes, got {len(key)}")
    
    min_size = NONCE_SIZE + TAG_SIZE + HMAC_SIZE
    if len(blob) < min_size:
        raise ValueError("Ciphertext too short")

    mac_start = len(blob) - HMAC_SIZE
    data = blob[:mac_start]
    expected_mac = blob[mac_start:]
    
    mac = hmac.new(key, data, hashlib.sha256).digest()
    if not hmac.compare_digest(mac, expected_mac):
        raise ValueError("HMAC verification failed")

    nonce = data[:NONCE_SIZE]
    ct_with_tag = data[NONCE_SIZE:]
    aesgcm = AESGCM(key)
    return aesgcm.decrypt(nonce, ct_with_tag, None)
