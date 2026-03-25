import os
from openai import OpenAI

client = OpenAI(
    api_key=os.environ["GROQ_API_KEY"],
    base_url="https://api.groq.com/openai/v1",
)

response = client.chat.completions.create(
    model="llama-3.3-70b-versatile",
    messages=[
        {"role": "user", "content": "Respond with JSON listing 3 risks of relying only on free-tier APIs."}
    ],
    temperature=0,
)

print(response.choices[0].message.content)
