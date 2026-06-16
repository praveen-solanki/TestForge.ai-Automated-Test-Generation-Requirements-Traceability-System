import sys
sys.path.append('unified_kg')
import query_agent
from unittest.mock import patch
import io

questions = [
    "Which requirements have no implementing code? Show limit 5.",
    "What breaks if I change parse_pipeline?",
    "Show me all untested requirements limit 5",
    "How many requirements are covered overall?",
    "Which functions implement the authentication requirement limit 5?"
]

def mock_input(prompt):
    if questions:
        q = questions.pop(0)
        print(f"Mocking user input: {q}")
        return q
    return "exit"

with patch('builtins.input', side_effect=mock_input):
    # Capture print output
    old_stdout = sys.stdout
    new_stdout = io.StringIO()
    sys.stdout = new_stdout
    try:
        query_agent.run_chat_loop()
    finally:
        sys.stdout = old_stdout
        
with open('query_agent_test_log.txt', 'w') as f:
    f.write(new_stdout.getvalue())

