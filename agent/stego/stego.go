// Package stego provides LSB steganography encoding/decoding.
//
// The algorithm embeds data into the least-significant bits of
// each RGB channel in an image. A 32-bit big-endian length header
// is written first so the extractor knows the payload size.
//
// This implementation mirrors the Python server's stego.py exactly
// for interoperability.
package stego

import (
	"encoding/binary"
	"errors"
	"image"
	"image/color"
	"image/draw"
	"image/png"
	"io"
)

// Capacity returns the maximum payload in bytes for img.
func Capacity(img image.Image) int {
	bounds := img.Bounds()
	totalBits := bounds.Dx() * bounds.Dy() * 3 // 1 bit per R/G/B channel
	return (totalBits - 32) / 8                // subtract 32-bit header
}

// Embed hides data in the LSBs of img and returns a new NRGBA image.
func Embed(img image.Image, data []byte) (*image.NRGBA, error) {
	maxBytes := Capacity(img)
	if len(data) > maxBytes {
		return nil, errors.New("stego: payload exceeds image capacity")
	}

	bounds := img.Bounds()
	dst := image.NewNRGBA(bounds)
	draw.Draw(dst, bounds, img, bounds.Min, draw.Src)

	// Build bitstream: 32-bit BE length + payload
	header := make([]byte, 4)
	binary.BigEndian.PutUint32(header, uint32(len(data)))
	bits := bytesToBits(append(header, data...))

	bitIdx := 0
	for y := bounds.Min.Y; y < bounds.Max.Y; y++ {
		for x := bounds.Min.X; x < bounds.Max.X; x++ {
			r, g, b, a := dst.At(x, y).RGBA()
			r8, g8, b8 := uint8(r>>8), uint8(g>>8), uint8(b>>8)

			if bitIdx < len(bits) {
				r8 = (r8 & 0xFE) | bits[bitIdx]
				bitIdx++
			}
			if bitIdx < len(bits) {
				g8 = (g8 & 0xFE) | bits[bitIdx]
				bitIdx++
			}
			if bitIdx < len(bits) {
				b8 = (b8 & 0xFE) | bits[bitIdx]
				bitIdx++
			}
			dst.SetNRGBA(x, y, color.NRGBA{R: r8, G: g8, B: b8, A: uint8(a >> 8)})
		}
	}

	return dst, nil
}

// Extract reads a hidden payload from a stego image.
func Extract(img image.Image) ([]byte, error) {
	bounds := img.Bounds()

	// First pass: extract 32-bit length header
	headerBits := make([]uint8, 0, 32)
	bitIdx := 0

	for y := bounds.Min.Y; y < bounds.Max.Y && bitIdx < 32; y++ {
		for x := bounds.Min.X; x < bounds.Max.X && bitIdx < 32; x++ {
			r, g, b, _ := img.At(x, y).RGBA()
			if bitIdx < 32 {
				headerBits = append(headerBits, uint8(r>>8)&1)
				bitIdx++
			}
			if bitIdx < 32 {
				headerBits = append(headerBits, uint8(g>>8)&1)
				bitIdx++
			}
			if bitIdx < 32 {
				headerBits = append(headerBits, uint8(b>>8)&1)
				bitIdx++
			}
		}
	}

	headerBytes := bitsToBytes(headerBits[:32])
	length := binary.BigEndian.Uint32(headerBytes)

	totalBits := 32 + int(length)*8
	allBits := make([]uint8, 0, totalBits)
	bitIdx = 0

	for y := bounds.Min.Y; y < bounds.Max.Y && bitIdx < totalBits; y++ {
		for x := bounds.Min.X; x < bounds.Max.X && bitIdx < totalBits; x++ {
			r, g, b, _ := img.At(x, y).RGBA()
			if bitIdx < totalBits {
				allBits = append(allBits, uint8(r>>8)&1)
				bitIdx++
			}
			if bitIdx < totalBits {
				allBits = append(allBits, uint8(g>>8)&1)
				bitIdx++
			}
			if bitIdx < totalBits {
				allBits = append(allBits, uint8(b>>8)&1)
				bitIdx++
			}
		}
	}

	payloadBits := allBits[32 : 32+int(length)*8]
	return bitsToBytes(payloadBits), nil
}

// EncodePNG writes img as PNG to w.
func EncodePNG(w io.Writer, img image.Image) error {
	return png.Encode(w, img)
}

// DecodePNG reads a PNG image from r.
func DecodePNG(r io.Reader) (image.Image, error) {
	return png.Decode(r)
}

// ── helpers ──────────────────────────────────────────────────────────

func bytesToBits(data []byte) []uint8 {
	bits := make([]uint8, 0, len(data)*8)
	for _, b := range data {
		for i := 7; i >= 0; i-- {
			bits = append(bits, (b>>uint(i))&1)
		}
	}
	return bits
}

func bitsToBytes(bits []uint8) []byte {
	out := make([]byte, 0, (len(bits)+7)/8)
	for i := 0; i < len(bits); i += 8 {
		var b byte
		for j := 0; j < 8 && i+j < len(bits); j++ {
			b = (b << 1) | bits[i+j]
		}
		out = append(out, b)
	}
	return out
}
