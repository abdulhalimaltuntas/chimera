"""AES-256-GCM encryption module for Chimera payloads.

Wire format: nonce (12 bytes) || ciphertext || tag (16 bytes)
This format is shared with the Go agent for interoperability.
"""

from __future__ import annotations

import os
import secrets

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

NONCE_SIZE = 12  # 96-bit nonce recommended for GCM
KEY_SIZE = 32    # 256-bit key
TAG_SIZE = 16    # 128-bit authentication tag


def generate_key() -> bytes:
    """Generate a cryptographically secure 256-bit key."""
    return secrets.token_bytes(KEY_SIZE)


def encrypt(plaintext: bytes, key: bytes) -> bytes:
    """Encrypt *plaintext* with AES-256-GCM.

    Returns
    -------
    bytes
        ``nonce (12 B) || ciphertext || tag (16 B)``
    """
    if len(key) != KEY_SIZE:
        raise ValueError(f"Key must be {KEY_SIZE} bytes, got {len(key)}")

    nonce = os.urandom(NONCE_SIZE)
    aesgcm = AESGCM(key)
    # cryptography lib appends the tag to ciphertext automatically
    ct_with_tag = aesgcm.encrypt(nonce, plaintext, None)
    return nonce + ct_with_tag


def decrypt(blob: bytes, key: bytes) -> bytes:
    """Decrypt a blob produced by :func:`encrypt`.

    Parameters
    ----------
    blob : bytes
        ``nonce (12 B) || ciphertext || tag (16 B)``
    key : bytes
        256-bit AES key.

    Raises
    ------
    cryptography.exceptions.InvalidTag
        If the key is wrong or data has been tampered with.
    """
    if len(key) != KEY_SIZE:
        raise ValueError(f"Key must be {KEY_SIZE} bytes, got {len(key)}")
    if len(blob) < NONCE_SIZE + TAG_SIZE:
        raise ValueError("Ciphertext too short")

    nonce = blob[:NONCE_SIZE]
    ct_with_tag = blob[NONCE_SIZE:]
    aesgcm = AESGCM(key)
    return aesgcm.decrypt(nonce, ct_with_tag, None)
