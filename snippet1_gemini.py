import os
from google import genai

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents="Summarize why free LLM APIs are useful for prototype AI agents in 3 bullets."
)

print(response.text)
