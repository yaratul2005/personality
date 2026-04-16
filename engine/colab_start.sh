#!/bin/bash
# Script to start the learning session with Drive persistence

echo "🚀 Starting Personal AI Self session with Drive persistence..."

# Run the Drive setup script (mounts Drive, starts Ollama, verifies model)
python engine/colab_drive_setup.py

echo ""
echo "✅ Drive setup complete. Starting learning session..."

# Start the learning session
python engine/learn_from_me.py