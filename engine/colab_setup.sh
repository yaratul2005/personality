#!/bin/bash
# Run this once in Colab terminal before starting learn_from_me.py

echo "Installing Ollama..."
curl -fsSL https://ollama.com/install.sh | sh

echo "Starting Ollama in background..."
ollama serve &
sleep 3

echo "Pulling Mistral model..."
ollama pull mistral

echo "Done. Now run: python engine/learn_from_me.py