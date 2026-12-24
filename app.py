import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types
import re
import os
import time

# --- Page Configuration & SEO ---
st.set_page_config(
    page_title="YouTube AI Content Repurposer - Free Video Summarizer & Blog Generator",
    page_icon="🎥",
    layout="centered"
)

# --- Google Analytics / Tag Manager Verification ---
components.html(
    """
    <script async src="https://googletagmanager.com"></script>
    <script>
      window.dataLayer = window.dataLayer || [];
      function gtag(){dataLayer.push(arguments);}
      gtag('js', new Date());
    </script>
    """,
    height=0,
    width=0
)

# --- API Key Setup ---
API_KEY = os.getenv("GEMINI_API_KEY", "PASTE_YOUR_API_KEY_HERE")
client = genai.Client(api_key=API_KEY)

# --- Paid Users Access Codes ---
VALID_PASSWORDS = ["PRO2026", "VIP999", "LIFETIME10"]

# --- Initialize Session & Read Browser State ---
if "usage_count" not in st.session_state:
    st.session_state.usage_count = 0
if "reset_ts" not in st.session_state:
    st.session_state.reset_ts = int(time.time()) + 86400
if "last_result" not in st.session_state:
    st.session_state.last_result = ""

params = st.query_params
if "u" in params and "t" in params:
    try:
        saved_u = int(params["u"])
        saved_t = int(params["t"])
        if int(time.time()) < saved_t:
            st.session_state.usage_count = max(st.session_state.usage_count, saved_u)
            st.session_state.reset_ts = saved_t
        else:
            st.session_state.usage_count = 0
            st.session_state.reset_ts = int(time.time()) + 86400
            st.query_params.clear()
    except ValueError:
        pass

# --- Helper Functions ---
def is_valid_youtube_url(url):
    pattern = r"(?:https?:\/\/)?(?:www\.)?(?:youtube\.com\/(?:watch\?v=|embed\/|v\/|shorts\/)|youtu\.be\/)([0-9A-Za-z_-]{11})"
    return re.search(pattern, url) is not None

def generate_ai_content(video_url, content_format):
    models_to_try = ["gemini-3.5-flash-lite", "gemini-3-flash-preview"]
    prompt = f"You are an expert content creator. Watch and analyze this YouTube video carefully and create a {content_format}. Write in clear, engaging English."
    last_error = ""
    
    for model_name in models_to_try:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=[
                    types.Part.from_uri(file_uri=video_url, mime_type="video/*"),
                    prompt
                ]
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
    elif not is_valid_youtube_url(youtube_url):
        st.error("❌ Invalid YouTube link. Please check the URL and try again.")
    else:
        with st.spinner("AI is watching and analyzing the video... Please wait..."):
            result_text, error_msg = generate_ai_content(youtube_url.strip(), option)
            
            if result_text:
                if not is_paid_user:
                    st.session_state.usage_count += 1
                    st.query_params["u"] = str(st.session_state.usage_count)
                    st.query_params["t"] = str(st.session_state.reset_ts)
                st.session_state.last_result = result_text
                st.success("✅ Generated successfully!")
            else:
                st.error(f"❌ Service temporarily busy or video unavailable. Please try another public YouTube video. ({error_msg})")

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
