import streamlit as st
from google import genai

TEXT_MODEL = "gemini-3.8-flash"           # has a free tier
IMAGE_MODEL = "gemini-nano-banana-2.1"    # needs billing turned on

st.title("My AI Assistant")
client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

if st.button("New chat") or "messages" not in st.session_state:
    st.session_state.messages = []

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
                result = client.models.generate_content(
                    model=IMAGE_MODEL, contents=prompt[6:].strip())
                images = [p.inline_data.data for p in (result.parts or []) if p.inline_data]
                if not images:
                    raise ValueError("No picture came back. Try another description.")
                reply = {"role": "assistant", "image": images[-1]}
                st.image(images[-1])
            else:
                history = [
                    {"role": "model" if m["role"] == "assistant" else "user",
                     "parts": [{"text": m["text"]}]}
                    for m in st.session_state.messages if "text" in m
                ]
                history.append({"role": "user", "parts": [{"text": prompt}]})
                result = client.models.generate_content(model=TEXT_MODEL, contents=history)
                reply = {"role": "assistant", "text": result.text}
                st.write(result.text)
            st.session_state.messages += [{"role": "user", "text": prompt}, reply]
        except Exception as e:
            st.error(f"Something went wrong: {e}")
