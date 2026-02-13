package stego

import (
	"bytes"
	"image"
	"image/color"
	"testing"
)

func makeTestImage(w, h int) *image.NRGBA {
	img := image.NewNRGBA(image.Rect(0, 0, w, h))
	for y := 0; y < h; y++ {
		for x := 0; x < w; x++ {
			img.SetNRGBA(x, y, color.NRGBA{
				R: uint8((x + y) % 256),
				G: uint8((x*2 + y) % 256),
				B: uint8((y*2 + x) % 256),
				A: 255,
			})
		}
	}
	return img
}

func TestRoundtrip(t *testing.T) {
	img := makeTestImage(256, 256)
	original := []byte("Hello from Chimera agent! This is hidden data.")

	stego, err := Embed(img, original)
	if err != nil {
		t.Fatalf("Embed: %v", err)
	}

	extracted, err := Extract(stego)
	if err != nil {
		t.Fatalf("Extract: %v", err)
	}

	if !bytes.Equal(original, extracted) {
		t.Fatalf("mismatch:\n  got:  %q\n  want: %q", extracted, original)
	}
}

func TestCapacity(t *testing.T) {
	img := makeTestImage(100, 100)
	cap := Capacity(img)
	if cap <= 0 {
		t.Fatalf("capacity should be positive, got %d", cap)
	}
	// 100*100*3 bits = 30000, minus 32 header = 29968, /8 = 3746 bytes
	expected := (100*100*3 - 32) / 8
	if cap != expected {
		t.Fatalf("capacity: got %d, want %d", cap, expected)
	}
}

func TestOverflow(t *testing.T) {
	img := makeTestImage(10, 10) // tiny image
	bigPayload := make([]byte, 1000)
	_, err := Embed(img, bigPayload)
	if err == nil {
		t.Fatal("expected overflow error")
	}
}

func TestEmptyPayload(t *testing.T) {
	img := makeTestImage(64, 64)
	stego, err := Embed(img, []byte{})
	if err != nil {
		t.Fatalf("Embed empty: %v", err)
	}
	extracted, err := Extract(stego)
	if err != nil {
		t.Fatalf("Extract empty: %v", err)
	}
	if len(extracted) != 0 {
		t.Fatalf("expected empty, got %d bytes", len(extracted))
	}
}

func TestPNGRoundtrip(t *testing.T) {
	img := makeTestImage(128, 128)
	original := []byte("PNG roundtrip test")

	stegoImg, err := Embed(img, original)
	if err != nil {
		t.Fatalf("Embed: %v", err)
	}

	// Encode to PNG and decode back
	var buf bytes.Buffer
	if err := EncodePNG(&buf, stegoImg); err != nil {
		t.Fatalf("EncodePNG: %v", err)
	}

	decoded, err := DecodePNG(&buf)
	if err != nil {
		t.Fatalf("DecodePNG: %v", err)
	}

	extracted, err := Extract(decoded)
	if err != nil {
		t.Fatalf("Extract after PNG roundtrip: %v", err)
	}

	if !bytes.Equal(original, extracted) {
		t.Fatalf("PNG roundtrip mismatch:\n  got:  %q\n  want: %q", extracted, original)
	}
}
