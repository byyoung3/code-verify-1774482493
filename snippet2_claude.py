import os
from anthropic import Anthropic

client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

message = client.messages.create(
    model="claude-sonnet-4-20250514",
    max_tokens=300,
    messages=[
        {
            "role": "user",
            "content": "Write a concise checklist for evaluating a free LLM API for research assistants."
        }
    ],
)

print(message.content[0].text)
