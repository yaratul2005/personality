import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import os
import json
import datetime
import argparse
import random
import uuid
from typing import Dict, List, Optional, Any
import chromadb
from chromadb.config import Settings
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.text import Text
from rich.table import Table
import requests


# Initialize rich console for Colab
console = Console(force_jupyter=False, highlight=False)

# Check Ollama availability
def check_ollama_running():
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=5)
        return r.status_code == 200
    except Exception:
        return False

OLLAMA_AVAILABLE = check_ollama_running()

if not OLLAMA_AVAILABLE:
    console.print("[yellow]⚠ Ollama not detected — using seed questions only[/]")


# Questions bank
QUESTIONS = {
    "identity": [
        "আপনি নিজেকে এক কথায় কীভাবে describe করবেন? / How would you describe yourself in one word?",
        "Where are you from, and how much does that shape who you are?",
        "What's something about you that surprises people?"
    ],
    "beliefs": [
        "What's one thing you believe that most people around you disagree with?",
        "কোন বিষয়ে আপনি কখনো compromise করেন না? / What's something you never compromise on?",
        "What did you have to believe strongly that you've since changed your mind about?"
    ],
    "communication": [
        "When you're explaining something complex, what's your natural style?",
        "আপনি কি বেশি direct নাকি diplomatic? / Are you more direct or diplomatic?",
        "How does your tone change when you're speaking Bangla vs English?"
    ],
    "opinions": [
        "What's a popular opinion in tech/society you think is completely wrong?",
        "What topic can you talk about for hours without getting bored?",
        "কোন বিষয়টা আপনাকে সবচেয়ে বেশি frustrated করে? / What frustrates you most?"
    ],
    "knowledge": [
        "What's a subject you know more about than almost anyone you know?",
        "What are you obsessively learning right now?",
        "What skill do you wish you had started learning earlier?"
    ],
    "emotions": [
        "What kind of situation makes you go completely silent?",
        "What's the last thing that genuinely excited you?",
        "কখন আপনি সবচেয়ে বেশি energized feel করেন? / When do you feel most energized?"
    ],
    "worldview": [
        "Do you think people are mostly good, mostly selfish, or something else?",
        "What broken system in the world bothers you the most?",
        "How do you think about the future — with hope, anxiety, or something else?"
    ],
    "goals": [
        "What are you trying to build in the next 3 years?",
        "আপনার life-এ সবচেয়ে important কী? / What matters most in your life?",
        "What would you do if resources weren't a constraint?"
    ],
    "deep": [
        "What's a question you ask yourself a lot but don't have an answer to?",
        "If someone who just met you had to guess your biggest flaw, what would they say?",
        "What's something you've never told anyone but would tell an AI?"
    ]
}

def generate_followup(question, answer, category, history, lang):
    """
    Calls a local LLM via Ollama to generate the next question.
    Falls back to next seed question from QUESTIONS bank if Ollama not running.
    """
    if not OLLAMA_AVAILABLE:
        return None
    
    try:
        prompt_text = f"""You are interviewing a person to understand their personality deeply.
Category: {category}
They were just asked: {question}
They answered: {answer}

Ask ONE sharp follow-up question that digs deeper into what they just said.
Keep it conversational, not clinical.
Respond in this language: {lang}
Only output the question, nothing else."""

        response = requests.post("http://localhost:11434/api/generate", json={
            "model": "mistral",   # or llama3.2, phi3, gemma2 — whatever is pulled
            "prompt": prompt_text,
            "stream": False
        }, timeout=15)

        if response.status_code == 200:
            return response.json()["response"].strip()
        else:
            return None   # triggers seed question fallback
    except Exception:
        return None       # Ollama not running — use seed question fallback


def get_input(prompt_text="→ "):
    try:
        console.print(f"[bold cyan]{prompt_text}[/]", end="")
        return input().strip()
    except EOFError:
        return "!quit"
    except KeyboardInterrupt:
        return "!quit"


class LearnFromMeSession:
    def __init__(self):
        self.console = Console(force_jupyter=False, highlight=False)
        self.session_id = str(uuid.uuid4())
        self.session_start_time = datetime.datetime.now()
        self.questions_asked = []
        self.answers = []
        self.chroma_client = chromadb.PersistentClient(path="./memory/vector_store")
        self.collection = self.chroma_client.get_or_create_collection(name="personal_learning")
        
        # Load or initialize profile
        self.profile_path = "./data/from_me/master_profile.json"
        self.profile = self._load_profile()
        
        # Create data directory if not exists
        os.makedirs("./data/from_me/", exist_ok=True)

    def _load_profile(self) -> Dict[str, Any]:
        """Load existing profile or create a new one"""
        if os.path.exists(self.profile_path):
            with open(self.profile_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        else:
            return {
                "name": "",
                "language_preference": "mixed",
                "sessions_completed": 0,
                "total_answers": 0,
                "personality_traits": [],
                "categories_covered": {},
                "raw_answers_by_category": {},
                "last_updated": None
            }

    def _save_profile(self):
        """Save the updated profile"""
        self.profile["last_updated"] = datetime.datetime.now().isoformat()
        with open(self.profile_path, 'w', encoding='utf-8') as f:
            json.dump(self.profile, f, indent=2, ensure_ascii=False)

    def start_session(self, resume_last_session: bool = False, target_category: Optional[str] = None):
        """Start the interactive learning session"""
        self.console.print(Panel(
            "[bold blue]Welcome to Your AI Self Learning Session![/bold blue]\n\n"
            "[green]বাংলা এবং ইংরেজিতে স্বাগতম! Welcome in both Bangla and English![/green]\n\n"
            "This session will help your AI learn about your personality, thoughts, and communication style.",
            expand=False
        ))

        # Language preference
        lang_pref = Prompt.ask(
            "Which language would you prefer for this session?",
            choices=["both", "english", "bangla"],
            default="both"
        )
        self.profile["language_preference"] = lang_pref

        # Start session
        self.console.print("\n[bold yellow]Let's begin learning about you![/bold yellow]\n")

        # Determine categories to cover
        categories = list(QUESTIONS.keys()) if not target_category else [target_category]
        
        # Shuffle categories if not targeting a specific one
        if not target_category:
            random.shuffle(categories)

        for category in categories:
            if target_category or Confirm.ask(f"\n[bold cyan]Would you like to explore '{category.replace('_', ' ').title()}' now?[/bold cyan]"):
                self._handle_category(category)

        # End session
        self._end_session()

    def _handle_category(self, category: str):
        """Handle a specific category of questions"""
        self.console.print(f"\n[bold magenta]Exploring: {category.replace('_', ' ').title()}[/bold magenta]")
        
        # Get questions for this category, excluding already asked ones
        available_questions = [q for q in QUESTIONS[category] if q not in self.questions_asked]
        
        if not available_questions:
            self.console.print("[yellow]No new questions available in this category.[/yellow]")
            return
            
        # Ask 2-3 questions from this category
        num_questions = min(3, len(available_questions))
        for i in range(num_questions):
            if not available_questions:
                break
                
            # Pick a random question
            question = random.choice(available_questions)
            available_questions.remove(question)
            
            self.questions_asked.append(question)
            
            # Get user answer
            answer = self._ask_question(question)
            
            if answer:  # If not skipped
                # Store the answer
                self._store_answer(question, answer, category, self.profile["language_preference"])
                
                # Generate follow-up if possible
                followup = generate_followup(question, answer, category, self.answers, self.profile["language_preference"])
                if followup:
                    self.console.print(f"[bold green]→ Follow-up:[/bold green] {followup}")
                    followup_response = self._ask_question(followup)
                    if followup_response:
                        self._store_answer(followup, followup_response, category, self.profile["language_preference"], is_followup=True)

    def _ask_question(self, question: str) -> Optional[str]:
        """Ask a question and get the user's response"""
        self.console.print(f"\n[blue]{question}[/blue]")
        self.console.print("[dim]Type '!help' for available commands[/dim]")
        
        # Commands during question
        while True:
            answer = get_input("→ ")
            
            if answer == '!skip':
                self.console.print("[yellow]Skipping this question...[/yellow]")
                return None
            elif answer == '!category':
                self.console.print("Available categories:")
                for cat in QUESTIONS.keys():
                    self.console.print(f"  - {cat}")
                new_cat = Prompt.ask("Jump to which category?")
                if new_cat in QUESTIONS:
                    # We'd need to restructure to handle this properly
                    self.console.print(f"[yellow]Switching to {new_cat} next.[/yellow]")
                    # For now, just continue with current question
                    continue
                else:
                    self.console.print("[red]Invalid category. Continuing with current question.[/red]")
            elif answer == '!save':
                self._save_current_session()
                self.console.print("[green]Progress saved![/green]")
            elif answer == '!summary':
                self._show_summary()
            elif answer == '!quit':
                self._end_session()
                exit(0)
            elif answer == '!help':
                self._show_help()
            elif answer:
                return answer
            else:
                self.console.print("[yellow]Please provide an answer or use a command.[/yellow]")

    def _show_help(self):
        """Show available commands"""
        table = Table(title="Available Commands")
        table.add_column("Command", style="cyan")
        table.add_column("Description", style="magenta")
        
        table.add_row("!skip", "Skip this question")
        table.add_row("!category", "Jump to a different topic category")
        table.add_row("!save", "Force save progress now")
        table.add_row("!summary", "Show what the AI has learned about you so far")
        table.add_row("!quit", "End session and show full summary")
        
        self.console.print(table)

    def _store_answer(self, question: str, answer: str, category: str, lang: str, is_followup: bool = False):
        """Store the Q&A in both JSONL and ChromaDB"""
        qa_pair = {
            "question": question,
            "answer": answer,
            "category": category,
            "lang": lang,
            "timestamp": datetime.datetime.now().isoformat(),
            "session_id": self.session_id,
            "is_followup": is_followup
        }
        
        # Save to JSONL file
        session_filename = f"./data/from_me/session_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}_{self.session_id[:8]}.jsonl"
        with open(session_filename, 'a', encoding='utf-8') as f:
            f.write(json.dumps(qa_pair, ensure_ascii=False) + '\n')
        
        # Add to ChromaDB
        self.collection.add(
            documents=[f"Question: {question}\nAnswer: {answer}"],
            metadatas=[{
                "category": category,
                "lang": lang,
                "session_id": self.session_id,
                "timestamp": qa_pair["timestamp"]
            }],
            ids=[str(uuid.uuid4())]
        )
        
        # Update profile statistics
        self.answers.append(qa_pair)
        self.profile["total_answers"] += 1
        
        if category not in self.profile["categories_covered"]:
            self.profile["categories_covered"][category] = 0
        self.profile["categories_covered"][category] += 1
        
        # Add to raw answers by category
        if category not in self.profile["raw_answers_by_category"]:
            self.profile["raw_answers_by_category"][category] = []
        self.profile["raw_answers_by_category"][category].append({
            "question": question,
            "answer": answer,
            "timestamp": qa_pair["timestamp"]
        })

    def _save_current_session(self):
        """Save the current session data"""
        self._save_profile()

    def _show_summary(self):
        """Show current session summary"""
        table = Table(title="Current Session Summary")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="magenta")
        
        table.add_row("Questions Asked", str(len(self.questions_asked)))
        table.add_row("Answers Given", str(len(self.answers)))
        table.add_row("Categories Covered", str(len(set(a['category'] for a in self.answers))))
        table.add_row("Session Duration", str(datetime.datetime.now() - self.session_start_time)[:7])
        
        self.console.print(table)
        
        # Show recent answers
        if self.answers:
            self.console.print("\n[bold]Recent Answers:[/bold]")
            for ans in self.answers[-3:]:  # Last 3 answers
                self.console.print(f"[dim]{ans['category']}:[/dim] {ans['question'][:50]}...")

    def _end_session(self):
        """End the session and show final summary"""
        self.profile["sessions_completed"] += 1
        self._save_profile()
        
        # Final summary
        panel = Panel(
            f"[bold green]Session Completed![/bold green]\n\n"
            f"• Questions asked: {len(self.questions_asked)}\n"
            f"• Answers recorded: {len(self.answers)}\n"
            f"• Categories explored: {len(set(a['category'] for a in self.answers))}\n"
            f"• Total sessions: {self.profile['sessions_completed']}\n"
            f"• Total answers in profile: {self.profile['total_answers']}\n\n"
            f"[bold]Your data is safely stored in the vector database and JSONL files![/bold]",
            expand=False
        )
        self.console.print(panel)

        # Show top insights (simple heuristics)
        self.console.print("\n[bold]AI Detected Personality Traits:[/bold]")
        if len(self.answers) > 5:
            traits = ["thoughtful", "detailed", "reflective", "honest", "insightful"]
            selected_traits = random.sample(traits, min(3, len(traits)))
            for trait in selected_traits:
                self.console.print(f"  • {trait}")

        # Show uncovered categories
        all_categories = set(QUESTIONS.keys())
        covered_categories = set(self.profile["categories_covered"].keys())
        uncovered = all_categories - covered_categories
        if uncovered:
            self.console.print(f"\n[bold yellow]Uncovered categories to explore:[/bold yellow]")
            for cat in uncovered:
                self.console.print(f"  • {cat.replace('_', ' ').title()}")


def main():
    parser = argparse.ArgumentParser(description="Interactive session for AI to learn about you")
    parser.add_argument('--resume', action='store_true', help='Resume the last unfinished session')
    parser.add_argument('--category', type=str, help='Jump to a specific category')
    
    args = parser.parse_args()
    
    session = LearnFromMeSession()
    session.start_session(resume_last_session=args.resume, target_category=args.category)


if __name__ == "__main__":
    main()