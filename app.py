import streamlit as st
from youtube_transcript_api import YouTubeTranscriptApi
from google import genai
import streamlit.components.v1 as components
import re
import os
import time

# --- Page Configuration ---
st.set_page_config(page_title="YouTube AI Content Repurposer", page_icon="🎥", layout="centered")

# --- API Key Setup ---
API_KEY = os.getenv("GEMINI_API_KEY", "PASTE_YOUR_API_KEY_HERE")
client = genai.Client(api_key=API_KEY)

# --- Paid Users Access Codes ---
VALID_PASSWORDS = ["PRO2026", "VIP999", "LIFETIME10"]

# --- Initialize Session & Read Browser LocalStorage ---
if "usage_count" not in st.session_state:
    st.session_state.usage_count = 0
if "reset_ts" not in st.session_state:
    st.session_state.reset_ts = int(time.time()) + 86400  # 24 hours in seconds
if "last_result" not in st.session_state:
    st.session_state.last_result = ""

# Sync from URL query params (persists across F5 refreshes!)
params = st.query_params
if "u" in params and "t" in params:
    try:
        saved_u = int(params["u"])
        saved_t = int(params["t"])
        if int(time.time()) < saved_t:
            st.session_state.usage_count = max(st.session_state.usage_count, saved_u)
            st.session_state.reset_ts = saved_t
        else:
            # 24 hours passed, reset!
            st.session_state.usage_count = 0
            st.session_state.reset_ts = int(time.time()) + 86400
            st.query_params.clear()
    except ValueError:
        pass

# --- Helper Functions ---
def get_video_id(url):
    pattern = r"(?:v=|\/)([0-9A-Za-z_-]{11}).*"
    match = re.search(pattern, url)
    return match.group(1) if match else None

def get_transcript(video_id):
    try:
        ytt_api = YouTubeTranscriptApi()
        transcript_list = ytt_api.fetch(video_id)
        return " ".join([snippet.text for snippet in transcript_list])
    except Exception:
        return None

def generate_ai_content(prompt):
    models_to_try = ["gemini-3-flash-preview", "gemini-2.5-flash-lite", "gemini-3.5-flash-lite"]
    last_error = ""
    for model_name in models_to_try:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt
            )
            return response.text, None
        except Exception as e:
            last_error = str(e)
            continue
    return None, last_error

# --- Sidebar: Account Access ---
with st.sidebar:
    st.header("🔑 Account Access")
    access_code = st.text_input("Have a Lifetime Access Code?", type="password")
    is_paid_user = access_code in VALID_PASSWORDS
    sidebar_placeholder = st.empty()

# --- Main Website Interface ---
st.title("🎥 YouTube Video to AI Content Tool")
st.write("Turn any YouTube video into a crisp summary, SEO blog post, or viral Twitter/X thread in seconds!")

youtube_url = st.text_input("Paste YouTube Video URL here:")
option = st.selectbox(
    "Select content format:",
    ("Short Summary (Bullet Points)", "SEO Blog Article", "Viral Twitter/X Thread")
)

if st.button("Generate Content ✨"):
    if not is_paid_user and st.session_state.usage_count >= 3:
        st.error("🚫 Daily limit of 3 free generations reached! Enter a VIP Access Code in the sidebar or purchase Lifetime Access.")
    elif not youtube_url:
        st.warning("⚠️ Please paste a valid YouTube link first!")
    else:
        video_id = get_video_id(youtube_url)
        if not video_id:
            st.error("❌ Invalid YouTube link. Please check the URL and try again.")
        else:
            with st.spinner("Analyzing video transcript... Please wait..."):
                transcript_text = get_transcript(video_id)
                
                if not transcript_text:
                    st.error("❌ Captions/subtitles are disabled for this video, so it cannot be processed. Please try another video.")
                else:
                    prompt = f"You are an expert content creator. Based on the following YouTube video transcript, create a {option}. Write in clear, engaging English:\n\n{transcript_text[:15000]}"
                    
                    result_text, error_msg = generate_ai_content(prompt)
                    
                    if result_text:
                        if not is_paid_user:
                            st.session_state.usage_count += 1
                            # Save count & 24hr timestamp in browser URL state so refresh never resets it
                            st.query_params["u"] = str(st.session_state.usage_count)
                            st.query_params["t"] = str(st.session_state.reset_ts)
                        st.session_state.last_result = result_text
                        st.success("✅ Generated successfully!")
                    else:
                        st.error(f"❌ Service temporarily busy. Please try again in a moment. ({error_msg})")

# Display generated result
if st.session_state.last_result:
    st.markdown(st.session_state.last_result)

# --- Update Sidebar Live ---
with sidebar_placeholder.container():
    if is_paid_user:
        st.success("✅ VIP Lifetime Access Unlocked! (Unlimited Use)")
    elif access_code != "":
        st.error("❌ Invalid Access Code.")
    else:
        remaining = max(0, 3 - st.session_state.usage_count)
        st.info(f"🆓 Free Plan: **{remaining} / 3** generations left today.")
        st.markdown("---")
        st.subheader("🚀 Want Unlimited Access?")
        st.write("Unlock **Lifetime Unlimited Access** for a one-time payment of **$9.99**!")
        st.markdown("[👉 **Buy Lifetime Access ($9.99)**](https://gumroad.com)")
