import os

import requests
from dotenv import load_dotenv


load_dotenv()


API_URL = "https://router.huggingface.co/v1/chat/completions"
headers = {
    "Authorization": f"Bearer {os.getenv('HF_TOKEN')}",
}


def query(payload):
    response = requests.post(API_URL, headers=headers, json=payload)
    try:
        data = response.json()
    except ValueError:
        print("Error decoding JSON:", response.text)
        return None
    return data
response = query({
    "messages": [
        {"role": "user", "content": "What is the capital of France?"}
    ],
    "model": "meta-llama/Llama-3.1-8B-Instruct"
})
if response and "choices" in response:
    print(response["choices"][0]["message"]["content"])
else:
    print("Error or no choices returned:", response)
