import requests
import json
import time
import os
from dotenv import load_dotenv

class OpenRouterClient:
    def __init__(self, api_key=None, model=None):
        load_dotenv()
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY")
        self.model = model or os.getenv("MODEL_NAME", "google/gemini-2.0-flash-001")
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"

    def complete(self, prompt, system_prompt=None, max_tokens=1000, temperature=0.1):
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY is missing.")

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-Title": "Pharma Market Intel",
        }

        data = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature
        }

        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = requests.post(self.base_url, headers=headers, data=json.dumps(data), timeout=60)
                response.raise_for_status()
                res_json = response.json()
                return res_json['choices'][0]['message']['content']
            except Exception as e:
                print(f"DEBUG: OpenRouter attempt {attempt+1} failed: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 * (attempt + 1))
                else:
                    raise e
        return None

ai_client = OpenRouterClient()
