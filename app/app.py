import base64
import requests
import streamlit as st
from google import genai

TEXT_MODEL = "gemini-3.5-flash-lite"    # fast model
IMAGE_MODEL = "@cf/black-forest-labs/flux-1-schnell"  # Cloudflare Workers AI

st.title("My AI Assistant")
client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

if st.button("New chat") or "messages" not in st.session_state:
    st.session_state.messages = []

MODES = {
    "General": "You are a helpful assistant. Keep answers short unless asked for detail.",
    "Ideas": "You are a creative brainstormer. Give fresh, practical ideas.",
    "Study helper": "Explain in simple steps with an example.",
    "Code helper": "Help with code and explain it for a beginner.",
    "Telugu": "Reply in simple Telugu.",
}
mode = st.sidebar.selectbox("Mode", list(MODES))
download_box = st.sidebar.empty()

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        if "image" in m:
            st.image(m["image"])
        else:
            st.write(m["text"])

st.caption("For pictures, start with /image (example: /image a cat on the moon)")
prompt = st.chat_input("Ask anything")

if prompt:
    st.chat_message("user").write(prompt)
    with st.chat_message("assistant"):
        try:
            if prompt.lower().startswith("/image"):
                url = ("https://api.cloudflare.com/client/v4/accounts/"
                       f"{st.secrets['CF_ACCOUNT_ID']}/ai/run/{IMAGE_MODEL}")
                r = requests.post(url, timeout=60,
                    headers={"Authorization": f"Bearer {st.secrets['CF_API_TOKEN']}"},
                    json={"prompt": prompt[6:].strip()})
                if not r.ok:
                    raise ValueError(f"Cloudflare error {r.status_code}: {r.text[:200]}")
                images = [base64.b64decode(r.json()["result"]["image"])]
                reply = {"role": "assistant", "image": images[-1]}
                st.image(images[-1])
            else:
                history = [
                    {"role": "model" if m["role"] == "assistant" else "user",
                     "parts": [{"text": m["text"]}]}
                    for m in st.session_state.messages[-10:] if "text" in m
                ]
                history.append({"role": "user", "parts": [{"text": prompt}]})
                box = st.empty()
                for model in [TEXT_MODEL, "gemini-3.8-flash"]:
                    try:
                        stream = client.models.generate_content_stream(
                            model=model, contents=history,
                            config={"system_instruction": MODES[mode]})
                        text = box.write_stream(c.text or "" for c in stream)
                        break
                    except Exception as e:
                        if getattr(e, "code", None) != 503 or model != TEXT_MODEL:
                            raise
                reply = {"role": "assistant", "text": text}
            st.session_state.messages += [{"role": "user", "text": prompt}, reply]
        except Exception as e:
            st.error(f"Something went wrong: {e}")

chat_text = "\n\n".join(f"{m['role']}: {m['text']}"
                        for m in st.session_state.messages if "text" in m)
if chat_text:
    download_box.download_button("Download chat", chat_text, "chat.txt")
