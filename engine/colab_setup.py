import subprocess
import time
import requests

def install_ollama():
    print("Installing Ollama...")
    subprocess.run(
        "curl -fsSL https://ollama.com/install.sh | sh",
        shell=True, check=True
    )

def start_ollama():
    print("Starting Ollama...")
    subprocess.Popen(
        ["ollama", "serve"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    time.sleep(4)

def pull_model(model="mistral"):
    print(f"Pulling {model}... (this may take a few minutes)")
    subprocess.run(["ollama", "pull", model], check=True)

def verify():
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=5)
        if r.status_code == 200:
            models = [m["name"] for m in r.json().get("models", [])]
            print(f"✓ Ollama running. Models available: {models}")
            return True
    except Exception:
        pass
    print("✗ Ollama not responding")
    return False

if __name__ == "__main__":
    install_ollama()
    start_ollama()
    pull_model("mistral")
    verify()