## TalentScout Hiring Assistant Chatbot

An intelligent hiring assistant chatbot for **TalentScout**, a fictional tech-focused recruitment agency.  
The chatbot runs on Streamlit and uses a Hugging Face hosted large language model to:

- **Greet candidates** and explain the purpose of the chat.
- **Collect key candidate details** (name, contact info, experience, desired position, location, and tech stack).
- **Generate 3–5 tailored technical questions** based on the candidate’s declared tech stack.
- **Maintain context-aware, hiring-focused conversation flow** and gracefully end the conversation when the candidate is done.

---

### Features

- **Streamlit UI** with chat-style interaction.
- **LLM-powered assistant** via Hugging Face `chat/completions` endpoint.
- **Tech-stack-aware question generation** (e.g., Python + Django ⇒ Python and Django-focused questions).
- **Conversation context** maintained in session state.
- **Fallback handling** if the model/API has issues or the user input is unclear.
- **Conversation-ending keywords** like “bye”, “exit”, “that’s all” trigger a graceful wrap-up.
- **Lightweight, privacy-aware storage** – snapshots of candidate details are logged locally with email and phone **hashed** for anonymity.

---

### Project Structure

- `app.py` – Streamlit user interface and conversation orchestration.
- `hf_client.py` – Thin client around Hugging Face chat completions API.
- `prompts.py` – System-level prompt and logic for detecting conversation end.
- `storage.py` – Simple CSV-based storage with hashing for sensitive fields.
- `test_hf_api.py` – Minimal script to test the HF API independently.
- `requirements.txt` – Python dependencies.
- `.env` – Environment variables (not committed; you create this locally).

---

### Installation & Setup

#### 1. Create and activate a virtual environment (recommended)

```bash
python -m venv .venv
.\.venv\Scripts\activate   # Windows PowerShell
# or on macOS/Linux:
# source .venv/bin/activate
```

#### 2. Install dependencies

```bash
pip install -r requirements.txt
```

#### 3. Configure environment variables

Create a `.env` file in the project root (same folder as `app.py`) with:

```bash
HF_TOKEN=your_huggingface_api_token_here
HF_MODEL=HuggingFaceH4/zephyr-7b-beta
```

- **Never commit `.env` to version control** (it contains secrets).
- You can choose a different compatible chat model by changing `HF_MODEL`.

#### 4. (Optional) Test the HF API quickly

```bash
python test_hf_api.py
```

You should see a model response in the terminal; if not, verify your token and internet access.

#### 5. Run the Streamlit app

```bash
streamlit run app.py
```

Open the printed URL in your browser to interact with the chatbot.

---

### Usage Guide

1. **Open the app in your browser.**  
   You’ll see the TalentScout header and description.

2. **Start chatting.**  
   The assistant greets you and explains that it will:
   - Collect your background and key details.
   - Ask about your **tech stack** (languages, frameworks, databases, tools).
   - Generate **3–5 tailored technical questions** once it understands your stack.

3. **Provide your details.**  
   Share information in natural language:
   - Full Name  
   - Email Address  
   - Phone Number  
   - Years of Experience  
   - Desired Position(s)  
   - Current Location  
   - Tech Stack (e.g., “Python, Django, PostgreSQL, Docker”)

4. **Answer questions / ask clarifications.**  
   The assistant uses conversation context to stay on topic and guide you.

5. **End the conversation.**  
   Say something like “bye”, “exit”, or “that’s all”.  
   The assistant thanks you, summarizes next steps, and the session is closed.  
   (You can refresh the page to start a new session.)

---

### Technical Details

#### Libraries & Tools

- **Python 3.9+** (recommended)
- **Streamlit** – web UI and session management.
- **requests** – HTTP client to call Hugging Face API.
- **python-dotenv** – loads `.env` for `HF_TOKEN` and `HF_MODEL`.
- **cryptography / hashlib** – hashing sensitive values (email, phone) in storage.
- **CSV file storage** – simple local persistence for demo purposes.

#### LLM & API

- The app uses the Hugging Face **Chat Completions** endpoint:
  - URL: `https://router.huggingface.co/v1/chat/completions`
  - API key: `HF_TOKEN` from `.env`.
  - Model: configurable via `HF_MODEL` (default: `HuggingFaceH4/zephyr-7b-beta`).

`hf_client.py` wraps this endpoint in a function `chat_completion(messages, ...)` that:

- Accepts a list of `{role: "system" | "user" | "assistant", content: str}`.
- Sends the payload to HF.
- Returns the assistant’s message text or raises a helpful error.

#### Prompt Design

The **system prompt** in `prompts.py` defines:

- The assistant persona: **TalentScout hiring assistant**.
- Allowed scope: **only** hiring, candidate information, and technical screening.
- Required data fields to gather:
  - Full Name, Email, Phone, Years of Experience, Desired Positions, Location, Tech Stack.
- Behavior rules:
  - Stay focused on hiring and screening.
  - Politely handle off-topic messages and steer back to the hiring context.
  - Avoid highly sensitive information (passwords, government IDs).
  - Generate **3–5 technical questions** based on the declared tech stack.
  - Maintain context and avoid repeating already collected info.
  - Gracefully wrap up when the user indicates they are done.

This prompt is passed as a **system-level message**, followed by the conversation history, so the LLM always has the full context and behavior constraints.

---

### Data Handling & Privacy

- **Local-only, simulated storage**: `storage.py` writes a CSV file `candidate_sessions.csv`.
- Each row is a snapshot of a session:
  - `session_id` (random UUID)
  - Timestamp (UTC)
  - Full name
  - **Hashed** email address (`sha256`)
  - **Hashed** phone number (`sha256`)
  - Years of experience, desired positions, location, tech stack
- The app **never stores raw email or phone** – they are hashed before persistence.
- This project is for **demonstration purposes**; in production you should:
  - Use a proper database with access controls.
  - Implement explicit user consent and deletion workflows.
  - Align with regulations such as **GDPR** and your local privacy laws.

---

### Architectural Decisions

- **Streamlit + Session State**:  
  Chosen for quick development of an interactive, stateful chat UI.  
  `st.session_state` stores:
  - Conversation messages.
  - A minimal candidate snapshot.
  - A `conversation_ended` flag and `session_id`.

- **Hugging Face Chat API** instead of local models:  
  - Simple REST interface, no heavy local compute requirements.
  - Easy to swap models by changing `HF_MODEL`.

- **System-prompt-driven logic**:  
  The LLM handles:
  - Asking for missing fields.
  - Generating stack-specific questions.
  - Maintaining conversation flow and tone.

- **Lightweight CSV storage**:  
  - Adequate for this coding assignment and local demos.
  - Keeps implementation simple while showing privacy-aware handling of sensitive fields.

---

### Challenges & Solutions

- **Maintaining context without complex state machines**  
  - Solution: Use a strong system prompt and pass full chat history to the LLM.  
  - Streamlit session state keeps the conversation in memory for each user session.

- **Keeping the assistant on-purpose**  
  - Solution: Clear rules in the system prompt:
    - Focus strictly on hiring/screening.
    - Politely redirect off-topic questions.

- **Handling unpredictable user input / API errors**  
  - Solution:
    - A fallback message is returned if the HF API fails or response parsing breaks.
    - The system prompt instructs the model to ask for clarification when user input is unclear.

- **Managing sensitive information**  
  - Solution:
    - Email and phone are **never stored in plain text**.
    - Hashing is applied before writing to CSV.
    - Prompt explicitly forbids asking for highly sensitive identifiers (passwords, IDs).

---

### Deployment Notes

This project is designed for **local deployment**, but can easily be deployed to a cloud platform:

- **Streamlit Cloud**, **Render**, **Heroku**, or a basic **VM** on AWS/GCP/Azure:
  - Install dependencies.
  - Set environment variables (e.g., `HF_TOKEN`, `HF_MODEL`) through the platform UI.
  - Run `streamlit run app.py` as the startup command.

For a demo video, you can:

- Record a short walkthrough (e.g., with Loom or OBS).
- Show:
  - Starting the app.
  - A candidate entering details and tech stack.
  - The assistant generating tailored technical questions.
  - The conversation ending gracefully on a keyword.

---

### Version Control

To put this project into a Git repository:

```bash
git init
git add app.py hf_client.py prompts.py storage.py test_hf_api.py requirements.txt README.md
git commit -m "Initial commit: TalentScout hiring assistant chatbot"
```

**Important**: add a `.gitignore` file containing at least:

```bash
.venv/
__pycache__/
.env
candidate_sessions.csv
```

This prevents secrets and local data from being committed.

