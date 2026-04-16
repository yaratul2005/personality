import os
import sys
import shutil
import subprocess
import time
import requests
from pathlib import Path

def mount_drive():
    """Mount Google Drive to /content/drive"""
    try:
        from google.colab import drive
        drive.mount('/content/drive')
        print("✓ Google Drive mounted successfully")
        return True
    except ImportError:
        print("✗ google.colab module not available - not running in Colab")
        return False
    except Exception as e:
        print(f"✗ Error mounting Drive: {e}")
        return False

def setup_drive_models_folder():
    """Create the models folder on Drive and symlink ~/.ollama/models to it"""
    drive_models_path = Path("/content/drive/MyDrive/personal-ai/ollama-models")
    ollama_models_path = Path.home() / ".ollama" / "models"
    
    # Create the Drive folder
    drive_models_path.mkdir(parents=True, exist_ok=True)
    print(f"✓ Drive models folder created at: {drive_models_path}")
    
    # Handle the symlink
    if ollama_models_path.exists() and not ollama_models_path.is_symlink():
        # Move existing models to Drive if they exist
        print("Moving existing models to Drive...")
        if ollama_models_path.exists() and any(ollama_models_path.iterdir()):
            for item in ollama_models_path.iterdir():
                dest_item = drive_models_path / item.name
                if item.is_dir():
                    shutil.copytree(item, dest_item, dirs_exist_ok=True)
                else:
                    shutil.copy2(item, dest_item)
            print("✓ Existing models moved to Drive")
    
    # Create symlink if it doesn't exist
    if not ollama_models_path.exists():
        ollama_models_path.parent.mkdir(exist_ok=True)
        ollama_models_path.symlink_to(drive_models_path)
        print(f"✓ Symlink created: {ollama_models_path} -> {drive_models_path}")
    else:
        print("✓ Symlink already exists, skipping creation")
    
    return True

def install_ollama():
    """Install Ollama if not already installed"""
    if shutil.which("ollama"):
        print("✓ Ollama already installed")
        return True
    
    print("Installing Ollama...")
    try:
        result = subprocess.run(
            "curl -fsSL https://ollama.com/install.sh | sh",
            shell=True,
            capture_output=True,
            text=True
        )
        if result.returncode != 0:
            print(f"✗ Ollama installation failed: {result.stderr}")
            return False
        print("✓ Ollama installed successfully")
        return True
    except Exception as e:
        print(f"✗ Error installing Ollama: {e}")
        return False

def start_ollama():
    """Start Ollama as a background process"""
    try:
        # Start ollama serve in the background
        process = subprocess.Popen(
            ["ollama", "serve"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        print("✓ Ollama started in background")
        # Wait a few seconds for initialization
        time.sleep(5)
        return True
    except Exception as e:
        print(f"✗ Error starting Ollama: {e}")
        return False

def check_space_and_model_size(model_name="mistral"):
    """Check available space on Drive and model size estimate"""
    drive_path = Path("/content/drive/MyDrive")
    
    # Get available space on Drive (approximate)
    total, used, free = shutil.disk_usage(drive_path)
    free_gb = free / (1024**3)
    
    # Model sizes in GB
    model_sizes = {
        "mistral": 4.1,
        "llama3.2": 2.0,
        "llama3.2:3b": 1.9,
        "phi3": 2.3,
        "gemma2": 5.4
    }
    
    model_size = model_sizes.get(model_name, 4.1)  # Default to mistral size
    
    if free_gb < 5:
        print(f"⚠ Warning: Only {free_gb:.1f}GB free on Drive. Recommended: 5GB+ for safety.")
        if free_gb < model_size:
            print(f"✗ Not enough space for {model_name} ({model_size}GB required)")
            return False
    
    print(f"✓ Sufficient space: {free_gb:.1f}GB free (need ~{model_size}GB for {model_name})")
    return True

def pull_model_if_needed(model_name="mistral"):
    """Check if model exists on Drive, pull if not"""
    # Check if model already exists by querying the API
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=10)
        if response.status_code == 200:
            models_data = response.json()
            existing_models = [m["name"] for m in models_data.get("models", [])]
            
            if model_name in existing_models:
                print(f"✓ Model '{model_name}' found on Drive, skipping download")
                return True
            else:
                print(f"Pulling model '{model_name}' (~{get_model_size(model_name)}GB)...")
                result = subprocess.run(["ollama", "pull", model_name], check=True)
                print(f"✓ Model '{model_name}' downloaded successfully")
                return True
        else:
            print("✗ Could not connect to Ollama API to check models")
            return False
    except Exception as e:
        print(f"✗ Error checking/pulling model: {e}")
        return False

def get_model_size(model_name):
    """Get approximate model size in GB"""
    model_sizes = {
        "mistral": "4.1",
        "llama3.2": "2.0", 
        "llama3.2:3b": "1.9",
        "phi3": "2.3",
        "gemma2": "5.4"
    }
    return model_sizes.get(model_name, "4.1")

def verify_ollama():
    """Verify Ollama is responding and print available models"""
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=10)
        if response.status_code == 200:
            models_data = response.json()
            models = [m["name"] for m in models_data.get("models", [])]
            print(f"✓ Ollama running at localhost:11434")
            print(f"✓ Available models: {', '.join(models) if models else 'None'}")
            return True
        else:
            print("✗ Ollama API responded with error")
            return False
    except Exception as e:
        print(f"✗ Could not verify Ollama: {e}")
        return False

def main():
    print("🚀 Setting up Ollama with Google Drive persistence...")
    
    # Mount Drive
    if not mount_drive():
        print("Failed to mount Google Drive. Exiting.")
        sys.exit(1)
    
    # Setup Drive models folder and symlink
    if not setup_drive_models_folder():
        print("Failed to setup Drive models folder. Exiting.")
        sys.exit(1)
    
    # Install Ollama
    if not install_ollama():
        print("Failed to install Ollama. Exiting.")
        sys.exit(1)
    
    # Start Ollama
    if not start_ollama():
        print("Failed to start Ollama. Exiting.")
        sys.exit(1)
    
    # Verify Ollama is running
    if not verify_ollama():
        print("Failed to verify Ollama. Exiting.")
        sys.exit(1)
    
    # Check space and pull model if needed
    from dotenv import load_dotenv
    load_dotenv()
    model_name = os.getenv("OLLAMA_MODEL", "mistral")  # Default to mistral
    
    if not check_space_and_model_size(model_name):
        print("Insufficient space on Drive. Exiting.")
        sys.exit(1)
    
    if not pull_model_if_needed(model_name):
        print("Failed to check/pull model. Exiting.")
        sys.exit(1)
    
    print("\n✅ Setup completed successfully!")
    print(f"Now you can run: python engine/learn_from_me.py")


if __name__ == "__main__":
    main()