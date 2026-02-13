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

    max_bytes = _capacity(img)
    if len(data) > max_bytes:
        raise ValueError(
            f"Payload ({len(data)} B) exceeds image capacity ({max_bytes} B)"
        )

    header = struct.pack(">I", len(data))
    bitstream = _bytes_to_bits(header + data)

    pixels = list(img.getdata())
    bit_idx = 0
    new_pixels: list[tuple[int, int, int]] = []

    for r, g, b in pixels:
        if bit_idx < len(bitstream):
            r = (r & 0xFE) | bitstream[bit_idx]; bit_idx += 1
        if bit_idx < len(bitstream):
            g = (g & 0xFE) | bitstream[bit_idx]; bit_idx += 1
        if bit_idx < len(bitstream):
            b = (b & 0xFE) | bitstream[bit_idx]; bit_idx += 1
        new_pixels.append((r, g, b))

    out = Image.new("RGB", img.size)
    out.putdata(new_pixels)
    return out


def extract(image_source: Union[str, Path, Image.Image]) -> bytes:
    if isinstance(image_source, (str, Path)):
        img = Image.open(image_source).convert("RGB")
    else:
        img = image_source.convert("RGB")

    pixels = list(img.getdata())

    header_bits: list[int] = []
    bit_idx = 0
    for r, g, b in pixels:
        if bit_idx >= HEADER_BITS:
            break
        if bit_idx < HEADER_BITS:
            header_bits.append(r & 1); bit_idx += 1
        if bit_idx < HEADER_BITS:
            header_bits.append(g & 1); bit_idx += 1
        if bit_idx < HEADER_BITS:
            header_bits.append(b & 1); bit_idx += 1

    length = struct.unpack(">I", _bits_to_bytes(header_bits[:HEADER_BITS]))[0]

    total_bits = HEADER_BITS + length * 8
    all_bits: list[int] = []
    bit_idx = 0
    for r, g, b in pixels:
        if bit_idx >= total_bits:
            break
        if bit_idx < total_bits:
            all_bits.append(r & 1); bit_idx += 1
        if bit_idx < total_bits:
            all_bits.append(g & 1); bit_idx += 1
        if bit_idx < total_bits:
            all_bits.append(b & 1); bit_idx += 1

    payload_bits = all_bits[HEADER_BITS: HEADER_BITS + length * 8]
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
