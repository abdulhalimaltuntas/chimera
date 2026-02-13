from __future__ import annotations

import struct
from pathlib import Path
from typing import Union

from PIL import Image

HEADER_BITS = 32


def _capacity(img: Image.Image) -> int:
    w, h = img.size
    total_bits = w * h * 3
    return (total_bits - HEADER_BITS) // 8


def embed(image_source: Union[str, Path, Image.Image], data: bytes) -> Image.Image:
    if isinstance(image_source, (str, Path)):
        img = Image.open(image_source).convert("RGB")
    else:
        img = image_source.copy().convert("RGB")

    w, h = img.size
    max_bytes = (w * h * 3 - HEADER_BITS) // 8
    if len(data) > max_bytes:
        raise ValueError(
            f"Payload ({len(data)} B) exceeds image capacity ({max_bytes} B)"
        )

    header = struct.pack(">I", len(data))
    bitstream = _bytes_to_bits(header + data)
    bit_len = len(bitstream)

    pixels = img.load()
    bit_idx = 0
    
    
    idx = 0
    while bit_idx < bit_len:
        x = idx % w
        y = idx // w
        
        r, g, b = pixels[x, y]
        
        if bit_idx < bit_len:
            r = (r & 0xFE) | bitstream[bit_idx]
            bit_idx += 1
        if bit_idx < bit_len:
            g = (g & 0xFE) | bitstream[bit_idx]
            bit_idx += 1
        if bit_idx < bit_len:
            b = (b & 0xFE) | bitstream[bit_idx]
            bit_idx += 1
            
        pixels[x, y] = (r, g, b)
        idx += 1

    return img


def extract(image_source: Union[str, Path, Image.Image]) -> bytes:
    if isinstance(image_source, (str, Path)):
        img = Image.open(image_source).convert("RGB")
    else:
        img = image_source.convert("RGB")

    pixels = img.load()
    w, h = img.size
    
    header_bits: list[int] = []
    bit_idx = 0
    idx = 0
    
    while bit_idx < HEADER_BITS:
        x = idx % w
        y = idx // w
        r, g, b = pixels[x, y]
        
        if bit_idx < HEADER_BITS:
            header_bits.append(r & 1)
            bit_idx += 1
        if bit_idx < HEADER_BITS:
            header_bits.append(g & 1)
            bit_idx += 1
        if bit_idx < HEADER_BITS:
            header_bits.append(b & 1)
            bit_idx += 1
        
        idx += 1

    length = struct.unpack(">I", _bits_to_bytes(header_bits))[0]
    
    total_bits_needed = length * 8
    payload_bits: list[int] = []
    bit_count = 0
    
    
    
    all_bits: list[int] = []
    total_bits_to_read = HEADER_BITS
    
    bit_cursor = 0
    pixel_cursor = 0
    
    
    header_read = False
    
    while True:
        x = pixel_cursor % w
        y = pixel_cursor // w
        if y >= h: break
        
        r, g, b = pixels[x, y]
        
        val_list = [r, g, b]
        for val in val_list:
            all_bits.append(val & 1)
            bit_cursor += 1
            
            if not header_read:
                if bit_cursor == HEADER_BITS:
                    header_bytes = _bits_to_bytes(all_bits[:HEADER_BITS])
                    length = struct.unpack(">I", header_bytes)[0]
                    total_bits_to_read = HEADER_BITS + length * 8
                    header_read = True
            
            if header_read and bit_cursor >= total_bits_to_read:
                break
        
        if header_read and bit_cursor >= total_bits_to_read:
            break
            
        pixel_cursor += 1

    payload_bits = all_bits[HEADER_BITS:total_bits_to_read]
    return _bits_to_bytes(payload_bits)


def _bytes_to_bits(data: bytes) -> list[int]:
    bits: list[int] = []
    for byte in data:
        for i in range(7, -1, -1):
            bits.append((byte >> i) & 1)
    return bits


def _bits_to_bytes(bits: list[int]) -> bytes:
    out = bytearray()
    for i in range(0, len(bits), 8):
        byte = 0
        for j in range(8):
            if i + j < len(bits):
                byte = (byte << 1) | bits[i + j]
            else:
                byte <<= 1
        out.append(byte)
    return bytes(out)
