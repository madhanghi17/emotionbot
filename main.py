# main.py
"""
Simple Emotion-Control Chatbot for Replit using Gradio.
Paste this file into your Replit project and set the run command to `python main.py`
(or hit the green Run button if Replit auto-detects it).
"""

import re
import time
import gradio as gr
from datetime import datetime

# ---------- Simple keyword-based emotion detector ----------
EMOTION_KEYWORDS = {
    "happy": ["happy", "glad", "joy", "great", "excited", "yay", "cheerful", "delighted"],
    "sad": ["sad", "unhappy", "down", "depressed", "cry", "lonely", "tear"],
    "angry": ["angry", "mad", "furious", "annoyed", "irritated", "hate", "frustrat"],
    "anxious": ["anxious", "anxiety", "nervous", "worried", "scared", "panic", "fear"],
    "tired": ["tired", "exhausted", "sleepy", "drained", "fatigue"],
}

def detect_emotion(text: str) -> str:
    """Return the most likely emotion label based on simple keyword matching."""
    text_lower = text.lower()
    scores = {k:0 for k in EMOTION_KEYWORDS}
    for emotion, keywords in EMOTION_KEYWORDS.items():
        for kw in keywords:
            # word boundary match
            if re.search(r"\b" + re.escape(kw) + r"\b", text_lower):
                scores[emotion] += 1
    # choose highest score or 'neutral' if none found
    best = max(scores, key=lambda k: scores[k])
    if scores[best] == 0:
        return "neutral"
    return best

# ---------- Replies & emotion-control suggestions ----------
RESPONSES = {
    "happy": [
        "That's wonderful to hear! 🎉 Want to share what made you feel this way?",
        "Love that energy — celebrate it! If you want, I'll suggest ways to make it last."
    ],
    "sad": [
        "I'm sorry you're feeling sad. It's okay to feel that way — do you want a short coping step?",
        "I hear you. Would you like a quick breathing exercise or a small grounding step?"
    ],
    "angry": [
        "I can sense anger — that can be intense. Shall we try a 60-second cooling exercise together?",
        "Anger is valid. A quick breathing pause often helps. Want to try?"
    ],
    "anxious": [
        "Anxiety is tough — let's try a 4-4-4 breathing or a grounding technique. Which would you prefer?",
        "I understand. Small steps help: focus on five things you can see right now. Want me to guide you?"
    ],
    "tired": [
        "Tiredness can build up quickly. A short stretch, a glass of water, or a 10-min nap might help.",
        "If you're tired, a micro-break might reset you — would you like a guided mini-break?"
    ],
    "neutral": [
        "I'm here — tell me more, or pick an option: 'breathe', 'ground', 'reframe', or 'praise'.",
        "Thanks for sharing. If you want emotion tools, try typing 'breathe' or 'ground'."
    ]
}

SUGGESTIONS = {
    "breathe": "Breathing exercise: inhale for 4 seconds, hold 4, exhale 4. Repeat 4 times. 🧘‍♀️",
    "ground": "Grounding: name 5 things you can see, 4 you can touch, 3 you can hear, 2 you can smell, 1 you can taste.",
    "reframe": "Reframing: what's one alternative way to see this situation? (Small perspective shifts help.)",
    "praise": "Appreciation: name 1 thing you did well today — even small wins count!"
}

# ---------- Chat behavior ----------
MAX_HISTORY = 12  # keep last 12 messages

def generate_reply(user_message: str, history: list) -> tuple:
    """
    Analyze user_message, produce a reply, and append to history.
    Returns: (updated_history, detection_label)
    history is a list of tuples [(role, text, timestamp_str), ...] where role in {'user','bot'}
    """
    timestamp = datetime.now().strftime("%H:%M")
    # detect emotion
    emotion = detect_emotion(user_message)

    # special commands: if user asks for a tool by name
    command = user_message.strip().lower()
    if command in SUGGESTIONS:
        bot_text = SUGGESTIONS[command]
    else:
        # choose a friendly response based on detected emotion
        bot_choices = RESPONSES.get(emotion, RESPONSES["neutral"])
        # choose first best and append a small suggestion
        bot_text = bot_choices[0]
        # add short actionable tip depending on emotion
        if emotion == "sad":
            bot_text += " " + SUGGESTIONS["ground"]
        elif emotion == "angry":
            bot_text += " " + SUGGESTIONS["breathe"]
        elif emotion == "anxious":
            bot_text += " " + SUGGESTIONS["breathe"]
        elif emotion == "tired":
            bot_text += " Try a quick stretch or a sip of water."
        elif emotion == "happy":
            bot_text += " Want to reflect on what made this moment great?"
        elif emotion == "neutral":
            bot_text += " You can type 'breathe', 'ground', 'reframe', or 'praise' for tools."

    # Add some small personalization / appreciation
    if len(user_message.strip()) < 3:
        bot_text = "Say a little more so I can help — even a few words are fine."

    # update history
    history.append(("user", user_message, timestamp))
    history.append(("bot", bot_text, timestamp))
    # trim history
    if len(history) > MAX_HISTORY * 2:
        history = history[-MAX_HISTORY*2:]
    return history, emotion

# ---------- Gradio UI helpers ----------
def history_to_display(history):
    """Convert history list to a format Gradio Chatbot expects: list of [user, bot] pairs."""
    pairs = []
    temp_user = None
    for role, text, ts in history:
        if role == "user":
            temp_user = f"{text}  \n[{ts}]"
        else:
            if temp_user is None:
                # bot message without preceding user; show anyway
                pairs.append(["", f"{text}  \n[{ts}]"])
            else:
                pairs.append([temp_user, f"{text}  \n[{ts}]"])
                temp_user = None
    # if trailing user message with no bot yet, pair with empty bot
    if temp_user is not None:
        pairs.append([temp_user, ""])
    return pairs

# Start with an empty memory
GLOBAL_HISTORY = []

def chat_fn(user_message, chat_history):
    """
    This function is connected to Gradio. It receives user message and chat_history
    (Gradio's built-in chat history) and returns the updated chat display and a label.
    """
    # Use our own GLOBAL_HISTORY to persist across runs in this instance
    global GLOBAL_HISTORY
    if not user_message:
        return history_to_display(GLOBAL_HISTORY), "No input"
    GLOBAL_HISTORY, detected = generate_reply(user_message, GLOBAL_HISTORY)
    display_pairs = history_to_display(GLOBAL_HISTORY)
    label = f"Detected: {detected}"
    return display_pairs, label

# ---------- Build Gradio interface ----------
with gr.Blocks(title="Emotion Control Chatbot") as demo:
    gr.Markdown("## Emotion Control Chatbot\nA simple friendly bot to notice emotions and suggest short tools (breathing, grounding, reframe).")
    chatbot = gr.Chatbot(elem_id="chatbot", label="Chat").style(height=400)
    user_input = gr.Textbox(placeholder="Type how you feel or a short message... (try: 'I'm anxious', 'I am so happy', or 'breathe')", show_label=False)
    detected_label = gr.Label(value="Detected: none", label="Emotion Detection")
    with gr.Row():
        send_btn = gr.Button("Send")
        clear_btn = gr.Button("Clear")

    def submit_message(msg, history):
        return chat_fn(msg, history)

    send_btn.click(fn=submit_message, inputs=[user_input, chatbot], outputs=[chatbot, detected_label])
    user_input.submit(fn=submit_message, inputs=[user_input, chatbot], outputs=[chatbot, detected_label])
    clear_btn.click(lambda: ([], "Detected: none"), None, [chatbot, detected_label])

# Run app
if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=8080, share=False)