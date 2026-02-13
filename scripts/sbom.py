import json
import subprocess
import sys
import platform
from datetime import datetime
from importlib.metadata import distributions
from pathlib import Path

def get_python_packages():
    packages = []
    for dist in distributions():
        packages.append({
            "name": dist.metadata["Name"],
            "version": dist.version,
            "license": dist.metadata.get("License", "Unknown"),
            "type": "pypi"
        })
    return sorted(packages, key=lambda x: x["name"])

def get_go_modules(project_root):
    agent_dir = project_root / "agent"
    if not agent_dir.exists():
        print("Warning: Agent directory not found", file=sys.stderr)
        return []
    
    try:
        result = subprocess.run(
            ["go", "list", "-m", "-json", "all"],
            cwd=agent_dir,
            capture_output=True,
            text=True,
            check=True
        )
        
        modules = []
        decoder = json.JSONDecoder()
        data = result.stdout
        while data:
            data = data.strip()
            if not data:
                break
            obj, idx = decoder.raw_decode(data)
            modules.append({
                "name": obj.get("Path"),
                "version": obj.get("Version", "devel"),
                "indirect": obj.get("Indirect", False),
                "type": "gomod"
            })
            data = data[idx:]
            
        return modules
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        print(f"Warning: Failed to list Go modules: {e}", file=sys.stderr)
        return []

def main():
    project_root = Path(__file__).resolve().parent.parent
    
    sbom = {
        "metadata": {
            "project": "Chimera C2",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "generated_by": "Chimera SBOM Generator",
            "schema_version": "1.0"
        },
        "environment": {
            "os": platform.system(),
            "release": platform.release(),
            "python_version": sys.version.split()[0],
            "go_version": "unknown"
        },
        "components": []
    }

    print("[*] Scanning Python environment...")
    sbom["components"].extend(get_python_packages())
    
    print("[*] Scanning Go module...")
    sbom["components"].extend(get_go_modules(project_root))
    
    output_file = project_root / "sbom.json"
    with open(output_file, "w") as f:
        json.dump(sbom, f, indent=2)
        
    print(f"[+] SBOM generated at {output_file}")
    print(f"    Total components: {len(sbom['components'])}")

if __name__ == "__main__":
    main()
