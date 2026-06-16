import sys
sys.path.append('unified_kg')
import query_agent
from unittest.mock import patch
import io

questions = [
    "What breaks if I change parse_pipeline? Show me functions that call it or requirements it implements.",
    "Which functions implement requirements with 'authentication' in their description? Limit 5."
]

def mock_input(prompt):
    if questions:
        q = questions.pop(0)
        print(f"Mocking user input: {q}")
        return q
    return "exit"

with patch('builtins.input', side_effect=mock_input):
    old_stdout = sys.stdout
    new_stdout = io.StringIO()
    sys.stdout = new_stdout
    try:
        query_agent.run_chat_loop()
    finally:
        sys.stdout = old_stdout
        
with open('query_agent_test_log2.txt', 'w') as f:
    f.write(new_stdout.getvalue())
