from gtts import gTTS
from IPython.display import Audio, display, clear_output

print("Continuous Text-to-Speech active. Type 'exit' or 'quit' to end.\n")

while True:
    text = input("Type something for me to say: ")
    if text.strip().lower() in ("exit", "quit"):
        print("Exiting loop.")
        break
    
    if not text.strip():
        continue
        
    speech = gTTS(text)
    speech.save("speech.mp3")
    
    # Clear previous widget outputs to prevent double playback
    clear_output(wait=True)
    display(Audio("speech.mp3", autoplay=True))