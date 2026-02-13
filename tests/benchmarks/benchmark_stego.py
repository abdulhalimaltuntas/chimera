
import sys
import time
import statistics
import random
from pathlib import Path
from PIL import Image

server_path = Path(__file__).resolve().parent.parent.parent / "server"
sys.path.insert(0, str(server_path))

try:
    from chimera.stego import embed, extract
except ImportError:
    from chimera import stego
    embed = stego.embed
    extract = stego.extract


def generate_payload(size_bytes: int) -> bytes:
    return random.randbytes(size_bytes)

def benchmark_stego():
    print("=== Steganography Benchmark ===")
    
    carrier_path = Path("assets/carrier.png")
    if not carrier_path.exists():
        img = Image.new("RGB", (512, 512), color="white")
        carrier_path.parent.mkdir(parents=True, exist_ok=True)
        img.save(carrier_path)
    
    base_img = Image.open(carrier_path).convert("RGB")
    
    payload_sizes = [1024, 10240, 51200]
    iterations = 20
    
    for size in payload_sizes:
        print(f"\n[Payload Size: {size} bytes]")
        payload = generate_payload(size)
        
        encode_times = []
        decode_times = []
        
        for _ in range(iterations):
            start = time.perf_counter()
            encoded_img = embed(base_img, payload)
            end = time.perf_counter()
            encode_times.append((end - start) * 1000)
            
            start = time.perf_counter()
            decoded = extract(encoded_img)
            end = time.perf_counter()
            decode_times.append((end - start) * 1000)
            
            assert decoded == payload, "Decoded payload mismatch!"
            
        print(f"  Encode: Avg={statistics.mean(encode_times):.2f}ms, Median={statistics.median(encode_times):.2f}ms, Min={min(encode_times):.2f}ms")
        print(f"  Decode: Avg={statistics.mean(decode_times):.2f}ms, Median={statistics.median(decode_times):.2f}ms, Min={min(decode_times):.2f}ms")

if __name__ == "__main__":
    benchmark_stego()
