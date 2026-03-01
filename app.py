import uuid
import re
from typing import Dict, List, Optional, Tuple

import streamlit as st
from dotenv import load_dotenv
from langdetect import DetectorFactory, LangDetectException, detect

from hf_client import chat_completion
from jobs import build_jobs_prompt_block
from prompts import SYSTEM_PROMPT, should_end_conversation
from resume_parser import extract_resume_info
from sentiment import SentimentLabel, analyze_sentiment
from storage import save_session_snapshot, save_session_snapshot_to_excel


load_dotenv()
DetectorFactory.seed = 0  


def init_session_state() -> None:
    if "messages" not in st.session_state:
        st.session_state.messages: List[Dict[str, str]] = []
    if "candidate" not in st.session_state:
        st.session_state.candidate: Dict[str, str] = {
            "full_name": "",
            "email_address": "",
            "phone_number": "",
            "years_experience": "",
            "desired_positions": "",
            "location": "",
            "tech_stack": "",
        }
    if "conversation_ended" not in st.session_state:
        st.session_state.conversation_ended = False
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())
    if "system_initialized" not in st.session_state:
        st.session_state.system_initialized = False
    if "just_got_tech_stack" not in st.session_state:
        st.session_state.just_got_tech_stack = False
    if "just_got_details" not in st.session_state:
        st.session_state.just_got_details = False
    if "preferred_language" not in st.session_state:
        st.session_state.preferred_language: Optional[str] = None
    if "latest_sentiment" not in st.session_state:
        st.session_state.latest_sentiment: Tuple[SentimentLabel, float] = ("neutral", 0.0)
    if "jobs_suggested" not in st.session_state:
        st.session_state.jobs_suggested = False
    if "processed_upload_id" not in st.session_state:
        st.session_state.processed_upload_id: Optional[str] = None


def add_initial_greeting() -> None:
    if st.session_state.system_initialized:
        return

    st.session_state.messages.append({"role": "system", "content": SYSTEM_PROMPT})

    greeting = (
        "👋 Hello, I’m **TalentScout**, your hiring assistant chatbot.\n\n"
        "I’ll collect a few details about your background and tech stack, then ask "
        "you some **tailored technical questions** for an initial screening."
    )
    st.session_state.messages.append({"role": "assistant", "content": greeting})
    st.session_state.system_initialized = True


def render_header() -> None:
    st.set_page_config(page_title="TalentScout Hiring Assistant", page_icon="🧑‍💻", layout="centered")

    
    st.markdown(
        """
        <style>
        .stApp {
            background: radial-gradient(circle at top left, #111827, #020617);
            color: #e5e7eb;
        }
        .talentscout-header {
            text-align: center;
            padding: 0.75rem 0 0.25rem 0;
        }
        .talentscout-title {
            font-size: 2.4rem;
            font-weight: 800;
            background: linear-gradient(90deg, #38bdf8, #a855f7, #f97316);
            -webkit-background-clip: text;
            color: transparent;
        }
        .talentscout-subtitle {
            font-size: 0.95rem;
            color: #9ca3af;
        }
        .talentscout-card {
            background: rgba(15, 23, 42, 0.9);
            border-radius: 0.9rem;
            padding: 0.9rem 1.1rem;
            border: 1px solid rgba(148, 163, 184, 0.35);
            box-shadow: 0 18px 45px rgba(15, 23, 42, 0.8);
        }
        .talentscout-metric-label {
            font-size: 0.75rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: #9ca3af;
        }
        .talentscout-metric-value {
            font-size: 1rem;
            font-weight: 600;
            color: #e5e7eb;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    with st.container():
        st.markdown(
            """
            <div class="talentscout-header">
                <div class="talentscout-title">TalentScout Hiring Assistant</div>
                <div class="talentscout-subtitle">
                    Your friendly AI recruiter for technology roles – share your story, stack, and shine.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        
        st.markdown(
            f"""
            <div class="talentscout-card">
                <div class="talentscout-metric-label">Session</div>
                <div class="talentscout-metric-value">🧾 {st.session_state.session_id[:8]}...</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with st.sidebar:
        st.markdown("### 🌈 Session vibes")
        st.markdown(
            "- 💼 Share your **background**\n"
            "- 🧠 Describe your **tech stack**\n"
            "- 🧩 Answer tailored **tech questions**\n"
            "- ✨ Say *bye* to wrap up gracefully"
        )

        st.markdown("---")
        st.markdown("**🌍 Conversation language**")
        language_map = {
            "Auto-detect": None,
            "English": "en",
            "Spanish": "es",
            "French": "fr",
            "German": "de",
            "Italian": "it",
            "Portuguese": "pt",
            "Hindi": "hi",
        }
        current_lang = st.session_state.preferred_language
        
        reverse_map = {v: k for k, v in language_map.items()}
        selected_label = reverse_map.get(current_lang, "Auto-detect")
        new_label = st.selectbox(
            "Choose the language you’d like TalentScout to use:",
            options=list(language_map.keys()),
            index=list(language_map.keys()).index(selected_label),
        )
        st.session_state.preferred_language = language_map[new_label]

        
        st.markdown("---")
        st.markdown("**📎 Upload your résumé (PDF or text)**")
        uploaded = st.file_uploader(
            "Drop your CV here to pre-fill details and tech stack.",
            type=["pdf", "txt"],
            key="resume_uploader",
        )
        if uploaded is not None:
           
            file_id = f"{getattr(uploaded, 'name', 'file')}_{getattr(uploaded, 'size', 0)}"
            if st.session_state.processed_upload_id != file_id:
                st.session_state.processed_upload_id = file_id
                info = extract_resume_info(uploaded)
                candidate = st.session_state.candidate
                before = dict(candidate)
                for field in ["full_name", "email_address", "phone_number", "tech_stack"]:
                    value = info.get(field)
                    if value and not candidate.get(field):
                        candidate[field] = value

                if before["tech_stack"] == "" and candidate["tech_stack"]:
                    st.session_state.just_got_tech_stack = True
                detail_fields = ["full_name", "email_address", "phone_number"]
                if any(before[f] == "" and candidate[f] for f in detail_fields):
                    st.session_state.just_got_details = True

                
                trigger_text = (
                    "I have just uploaded my résumé. Using the skills and tech stack you see in my profile, "
                    "please generate 3-5 technical questions that best reflect my experience."
                )
                with st.spinner("Generating questions based on your skills..."):
                    handle_user_input(trigger_text)
                st.rerun()

            st.success(
                "📎 **File uploaded.** Text and skills were extracted. "
                "Questions are shown in the chat above."
            )

        
        st.markdown("---")
        st.markdown("**📝 Conversation history (this session)**")
        if st.session_state.messages:
            lines = []
            for msg in st.session_state.messages:
                if msg["role"] == "system":
                    continue
                lines.append(f"{msg['role'].upper()}: {msg['content']}")
            conv_text = "\n\n".join(lines)
            st.download_button(
                "Download chat as .txt",
                data=conv_text,
                file_name=f"talentscout_session_{st.session_state.session_id[:8]}.txt",
                mime="text/plain",
            )
        else:
            st.caption("Chat history will appear here after you start or upload a file.")

      
        lang = st.session_state.preferred_language or "auto"
        sentiment_label, _ = st.session_state.latest_sentiment
        sentiment_emoji = {"positive": "😄", "neutral": "🙂", "negative": "😟"}.get(sentiment_label, "🙂")

        st.markdown("---")
        st.markdown(f"**🌍 Language:** `{lang}`")
        st.markdown(f"**🫶 Mood sensed:** {sentiment_emoji} *{sentiment_label}*")

        st.markdown("---")
        st.markdown("Made for TalentScout tech screenings with a creative twist. 🎨")


def render_chat_history() -> None:
    for msg in st.session_state.messages:
        if msg["role"] == "system":
            
            continue
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])


def _extract_name_only(user_text: str) -> str:
    """
    Extract only the name from a message like "My name is Maria Rose and I am from Chennai".
    Do NOT treat "I am from X" as a name (that is location).
    """
    text = user_text.strip()
    if not text:
        return ""
    lower = text.lower()
    
    for cue in ["my name is", "name is ", "this is ", "called ", "i'm ", "i am "]:
        if cue in lower:
            idx = lower.find(cue) + len(cue)
            rest = text[idx:].strip()
            
            if rest.lower().startswith(("from ", "in ", "at ", "based ")):
                continue
            
            for sep in [" and ", " , ", ", ", " i'm ", " i am ", " and i ", " . "]:
                if sep in rest.lower():
                    rest = re.split(re.escape(sep), rest, 1, flags=re.IGNORECASE)[0].strip()
            words = re.findall(r"[A-Za-z\-]+", rest)[:5]
            if words:
                return " ".join(words).strip()
    
    words = re.findall(r"[A-Za-z\-]+", text)
    if 2 <= len(words) <= 5 and "@" not in text and not re.search(r"\d{5,}", text):
        if lower.startswith(("from ", "in ", "at ", "based ")):
            return ""
        return " ".join(words).strip()
    return ""


def update_candidate_snapshot_from_text(user_text: str) -> None:
    """
    Extract only the relevant piece of information (name, email, phone, etc.) from user text.
    Stores clean values only so CSV/Excel get one field per column.
    """
    text = user_text.lower()
    candidate = st.session_state.candidate
    before = dict(candidate)

    
    if not candidate["full_name"]:
        extracted = _extract_name_only(user_text)
        if extracted:
            candidate["full_name"] = extracted

    # Email: store only the email address, or "NA" when user declines
    if not candidate["email_address"]:
        decline_phrases = ("no", "skip", "prefer not", "rather not", "don't want", "don't have", "n/a", "na", "none")
        if any(p in text for p in decline_phrases) and len(text.split()) <= 8:
            candidate["email_address"] = "NA"
        else:
            email_match = re.search(
                r"\b[a-zA-Z0-9._%+\-]+\s*@\s*[a-zA-Z0-9.\-]+\s*\.\s*[a-zA-Z]{2,}\b",
                user_text,
            )
            if email_match:
                candidate["email_address"] = re.sub(r"\s+", "", email_match.group(0))

    # Phone: store only normalized digits, or "NA" when user declines
    if not candidate["phone_number"]:
        decline_phrases = ("no", "skip", "prefer not", "rather not", "don't want", "don't have", "n/a", "na", "none")
        if any(p in text for p in decline_phrases) and len(text.split()) <= 8:
            candidate["phone_number"] = "NA"
        else:
            phone_match = re.search(r"(\+?\d[\d\s\-]{7,}\d)", user_text)
            if phone_match:
                candidate["phone_number"] = re.sub(r"[^\d+]", "", phone_match.group(0))

    # Years of experience: store only the number
    if not candidate["years_experience"]:
        years_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:\+?\s*)?(years?|yrs?)\b", text)
        if years_match:
            candidate["years_experience"] = years_match.group(1)

    # Tech stack: only when message clearly mentions technologies (never store city names like Chennai)
    tech_keywords = (
        "python", "javascript", "java", "react", "angular", "vue", "django", "flask", "node",
        "sql", "mongodb", "postgresql", "aws", "docker", "kubernetes", "git", "rest", "api",
    )
    tech_triggers = (
        "tech stack", "stack:", "technologies", "skills", "i work with", "i use",
        "experience with", "proficient in", "familiar with",
    )
    has_tech_word = any(kw in text for kw in tech_keywords)
    only_place = text.strip() in ("chennai", "bangalore", "mumbai", "hyderabad", "delhi", "remote", "india")
    if not candidate["tech_stack"] and any(t in text for t in tech_triggers) and has_tech_word and not only_place:
        candidate["tech_stack"] = user_text.strip()[:500]

    # Location: only real places (city/country/remote), NOT job roles like "Data Science"
    job_role_words = (
        "data science", "engineering", "developer", "computer science", "background",
        "department", "degree", "role", "position", "analyst", "scientist",
    )
    if not candidate["location"]:
        loc_match = re.search(r"\b(based in|location is|i am from|from|based at)\b[:\s\-]*([^\n,.]+)", text)
        if loc_match:
            value = loc_match.group(2).strip().title()
            if value and not any(j in value.lower() for j in job_role_words):
                candidate["location"] = value

    # Desired position: only the role part after cues (not location)
    if not candidate["desired_positions"]:
        pos_match = re.search(
            r"\b(desired position|position|role|applying for|apply for|looking for)\b[:\s\-]*([^\n,]+)",
            text,
        )
        if pos_match:
            value = pos_match.group(2).strip().title()
            # Don't store city names as desired position
            if value and value.lower() not in ("chennai", "bangalore", "mumbai", "hyderabad", "delhi", "remote", "india"):
                candidate["desired_positions"] = value

    # Celebration flags
    if before["tech_stack"] == "" and candidate["tech_stack"]:
        st.session_state.just_got_tech_stack = True

    detail_fields = [
        "full_name",
        "email_address",
        "phone_number",
        "years_experience",
        "desired_positions",
        "location",
    ]
    if any(before[f] == "" and candidate[f] for f in detail_fields):
        st.session_state.just_got_details = True


def detect_language_safe(text: str) -> Optional[str]:
    """
    Detect the language of the user's message using langdetect.
    Returns a short language code (e.g., 'en', 'es') or None if detection fails.
    """
    try:
        lang = detect(text)
        return lang
    except LangDetectException:
        return None


def handle_user_input(user_text: str) -> None:
    if not user_text:
        return

    
    if should_end_conversation(user_text):
        st.session_state.conversation_ended = True

   
    if not st.session_state.preferred_language:
        lang = detect_language_safe(user_text)
        if lang:
            st.session_state.preferred_language = lang

   
    st.session_state.latest_sentiment = analyze_sentiment(user_text)

    st.session_state.messages.append({"role": "user", "content": user_text})
    update_candidate_snapshot_from_text(user_text)

    messages_for_llm = st.session_state.messages.copy()

    
    lower_text = user_text.lower()
    wants_jobs = any(
        keyword in lower_text
        for keyword in ["job", "opening", "opportunities", "roles", "position"]
    )
    candidate = st.session_state.candidate
    has_location = bool((candidate.get("location") or "").strip())
    has_profile = bool((candidate.get("tech_stack") or "").strip()) and bool((candidate.get("desired_positions") or "").strip())
    ready_to_recommend = (
        wants_jobs
        or (has_location and has_profile and not st.session_state.jobs_suggested)
        or (st.session_state.conversation_ended and not st.session_state.jobs_suggested)
    )

    if ready_to_recommend and not st.session_state.jobs_suggested:
        jobs_block = build_jobs_prompt_block(
            candidate_location=candidate.get("location", ""),
            candidate_tech_stack=candidate.get("tech_stack", ""),
            desired_positions=candidate.get("desired_positions", ""),
        )
        messages_for_llm.append(
            {
                "role": "system",
                "content": (
                    "[RELEVANT_JOB_OPENINGS]\n"
                    f"{jobs_block}\n"
                    "[END_JOB_OPENINGS]\n"
                    "Use these openings when recommending specific roles to the candidate."
                ),
            }
        )
        st.session_state.jobs_suggested = True

    # Add a lightweight meta system message to steer multilingual + sentiment-aware behavior
    lang = st.session_state.preferred_language or "auto"
    sentiment_label, _ = st.session_state.latest_sentiment
    meta_instruction = (
        f"[Meta info for assistant only] Candidate preferred language: '{lang}'. "
        f"Latest sentiment detected: '{sentiment_label}'. "
        f"Respond in the candidate's language and adjust tone accordingly, "
        f"while staying focused on hiring/screening and relevant job opportunities."
    )
    messages_for_llm.append({"role": "system", "content": meta_instruction})

    try:
        assistant_reply = chat_completion(messages_for_llm)
    except Exception:
        assistant_reply = (
            "⚠️ I’m sorry, I ran into an issue while generating a response.\n\n"
            "Please rephrase your last message or try again in a moment. "
            "I’m here strictly to help with your hiring screening, "
            "including your background, tech stack, and technical questions."
        )

    st.session_state.messages.append({"role": "assistant", "content": assistant_reply})

    # If the conversation was just ended by the user, persist a snapshot to CSV and Excel
    if st.session_state.conversation_ended:
        save_session_snapshot(st.session_state.session_id, st.session_state.candidate)
        save_session_snapshot_to_excel(st.session_state.session_id, st.session_state.candidate)


def main() -> None:
    init_session_state()
    render_header()
    add_initial_greeting()
    render_chat_history()

   
    if st.session_state.just_got_tech_stack:
        st.success("👏 Love that tech stack! I’ll craft questions that match it.")
        st.balloons()
        st.session_state.just_got_tech_stack = False

    if st.session_state.just_got_details:
        st.info("😊 Thanks for sharing your details — this helps us match you better.")
        st.snow()
        st.session_state.just_got_details = False

    if st.session_state.conversation_ended:
        st.info(
            "✨ This conversation has ended. Refresh the page to start a new session if you’d like to continue."
        )
        return

    user_input = st.chat_input("Share your background, tech stack, or any questions to get started...")
    if user_input is not None:
        handle_user_input(user_input)
        st.rerun()


if __name__ == "__main__":
    main()

