package main

import (
	"flag"
	"fmt"
	"image"
	"image/draw"
	"os"

	"chimera-agent/stego"
)

func main() {
	carrierPath := flag.String("carrier", "", "Path to carrier image (PNG)")
	payloadPath := flag.String("payload", "", "Path to payload binary")
	outPath := flag.String("out", "", "Output path for the stego image")
	flag.Parse()

	if *carrierPath == "" || *payloadPath == "" || *outPath == "" {
		flag.Usage()
		os.Exit(1)
	}

	
	payload, err := os.ReadFile(*payloadPath)
	if err != nil {
		fmt.Fprintf(os.Stderr, "Error reading payload: %v\n", err)
		os.Exit(1)
	}

	
	f, err := os.Open(*carrierPath)
	if err != nil {
		fmt.Fprintf(os.Stderr, "Error opening carrier: %v\n", err)
		os.Exit(1)
	}
	defer f.Close()

	img, err := stego.DecodePNG(f)
	if err != nil {
		fmt.Fprintf(os.Stderr, "Error decoding carrier: %v\n", err)
		os.Exit(1)
	}

	
	neededBytes := len(payload) + 4 
	
	
	

	currentCap := stego.Capacity(img)
	if len(payload) > currentCap {
		fmt.Printf("[!] Payload (%d bytes) too large for carrier (%d bytes). Resizing...\n", len(payload), currentCap)

		
		
		targetPixels := int(float64(neededBytes) * 8.0 / 3.0 * 1.5) 

		bounds := img.Bounds()
		w, h := bounds.Dx(), bounds.Dy()

		
		
		

		var newH, newW int
		if w*h < targetPixels {
			
			
			
			scale := 1.0
			for int(float64(w)*scale)*int(float64(h)*scale)*3/8 < neededBytes+100 {
				scale += 0.5
			}
			newW = int(float64(w) * scale)
			newH = int(float64(h) * scale)
		} else {
			newW, newH = w, h
		}

		newRect := image.Rect(0, 0, newW, newH)
		newImg := image.NewNRGBA(newRect)

		
		
		
		
		
		
		

		for y := 0; y < newH; y += h {
			for x := 0; x < newW; x += w {
				r := image.Rect(x, y, x+w, y+h)
				r = r.Intersect(newRect)
				draw.Draw(newImg, r, img, bounds.Min, draw.Src)
			}
		}
		img = newImg
		fmt.Printf("[+] Resized to %dx%d (Capacity: %d bytes)\n", newW, newH, stego.Capacity(img))
	}

	
	fmt.Printf("[*] Embedding %d bytes into carrier...\n", len(payload))
	stegoImg, err := stego.Embed(img, payload)
	if err != nil {
		fmt.Fprintf(os.Stderr, "Error embedding payload: %v\n", err)
		os.Exit(1)
	}

	
	outF, err := os.Create(*outPath)
	if err != nil {
		fmt.Fprintf(os.Stderr, "Error creating output file: %v\n", err)
		os.Exit(1)
	}
	defer outF.Close()

	if err := stego.EncodePNG(outF, stegoImg); err != nil {
		fmt.Fprintf(os.Stderr, "Error encoding output PNG: %v\n", err)
		os.Exit(1)
	}

	fmt.Printf("[+] Successfully created %s\n", *outPath)
}
