# Personal AI Self

An AI modeled after your own personality, thoughts, and communication style. It speaks Bangla and English natively, with support for other languages.

## Local LLM setup (required)
1. Install Ollama: https://ollama.com/download
2. Pull a model:
   ollama pull mistral        # recommended — fast, multilingual
   ollama pull llama3.2       # alternative — stronger reasoning
   ollama pull phi3           # lightweight option for low RAM
3. Start Ollama: ollama serve
4. Verify: curl http://localhost:11434/api/tags

The learn_from_me.py session works even without Ollama running —
it falls back to seed questions automatically. Ollama only needed
for adaptive follow-up questions.

## Project Structure

```
personal-ai/
├── data/
│   ├── bangla/          # .txt and .jsonl files of my Bangla writing
│   ├── english/         # .txt and .jsonl files of my English writing
│   ├── mixed/           # bilingual conversations, code-switched text
│   └── processed/       # cleaned, tokenized, training-ready datasets
├── training/
│   ├── finetune.ipynb   # Google Colab fine-tuning notebook
│   ├── config.yaml      # training hyperparameters
│   └── evaluate.ipynb   # evaluation and testing notebook
├── memory/
│   ├── vector_store/    # ChromaDB persistent storage
│   ├── ingest.py        # script to add new knowledge to memory
│   └── retrieve.py      # semantic search and memory recall
├── engine/
│   ├── action_engine.py # autonomous task planner and executor
│   ├── learn_loop.py    # self-learning loop (scrape, read, store)
│   └── tools/           # web search, file ops, API integrations
├── interface/
│   ├── app.py           # Gradio/Streamlit chat UI
│   └── api.py           # REST API wrapper for external access
├── tests/
├── requirements.txt
└── README.md
```

## Setup

1. Install dependencies: `pip install -r requirements.txt`
2. Set up Ollama (see above)
3. Run the learning session: `python engine/learn_from_me.py`

## Features

- Interactive terminal session to teach the AI about your personality
- Stores all interactions in a vector database for future learning
- Supports both Bangla and English interactions
- Adaptive questioning based on your responses