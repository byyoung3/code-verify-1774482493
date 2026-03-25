import os
import cohere

co = cohere.ClientV2(api_key=os.environ["COHERE_API_KEY"])

response = co.chat(
    model="command-a-03-2025",
    messages=[
        {
            "role": "user",
            "content": "Summarize the trade-offs between free tiers and trial credits for LLM APIs."
        }
    ],
)

print(response.message.content[0].text)
