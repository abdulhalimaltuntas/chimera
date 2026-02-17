"""Tests for the AES-256-GCM encryption module."""

import pytest 
from chimera .crypto import encrypt ,decrypt ,generate_key ,KEY_SIZE 


def test_roundtrip ():
    key =generate_key ()
    original =b"Hello, Chimera! This is a secret message."
    encrypted =encrypt (original ,key )
    decrypted =decrypt (encrypted ,key )
    assert decrypted ==original 


def test_wrong_key ():
    key1 =generate_key ()
    key2 =generate_key ()
    encrypted =encrypt (b"secret",key1 )
    with pytest .raises (Exception ):
        decrypt (encrypted ,key2 )


def test_empty_plaintext ():
    key =generate_key ()
    encrypted =encrypt (b"",key )
    decrypted =decrypt (encrypted ,key )
    assert decrypted ==b""


def test_large_payload ():
    key =generate_key ()
    data =b"A"*100_000 
    encrypted =encrypt (data ,key )
    decrypted =decrypt (encrypted ,key )
    assert decrypted ==data 


def test_invalid_key_length ():
    with pytest .raises (ValueError ):
        encrypt (b"data",b"short")
    with pytest .raises (ValueError ):
        decrypt (b"x"*100 ,b"short")


def test_short_ciphertext ():
    key =generate_key ()
    with pytest .raises (ValueError ):
        decrypt (b"too_short",key )


def test_key_length ():
    key =generate_key ()
    assert len (key )==KEY_SIZE 
