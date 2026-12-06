import os
import subprocess
import threading
import speech_recognition as sr
import customtkinter as ctk
import pygame
import queue
import tempfile
import time
from gtts import gTTS
from ollama import chat

# ---------- THEME ----------
BG_MAIN = "#F4FBF6"
HEADER_GREEN = "#A8D5B5"
BUBBLE_BOT = "#C8E6C9"
BUBBLE_USER = "#A8D5B5"
TEXT_DARK = "#2E3A32"
FONT = ("Segoe UI", 13)

# ---------- APPLICATIONS ----------
APPS = {
    "ubisoft": (r"C:\Program Files (x86)\Ubisoft\Ubisoft Game Launcher\UbisoftConnect.exe", "UbisoftConnect.exe"),
    "apex": (r"C:\Program Files\EA Games\Apex\r5apex_dx12.exe", "r5apex_dx12.exe"),
    "steam": (r"C:\Program Files (x86)\Steam\steam.exe", "steam.exe"),
    "windows mp": (r"C:\Program Files (x86)\Windows Media Player\wmplayer.exe", "wmplayer.exe"),
    "internet explorer": (r"C:\Program Files (x86)\Internet Explorer\iexplore.exe", "iexplore.exe"),
    "ms copilot": (r"C:\Program Files (x86)\Microsoft\WindowsApps\Microsoft.Copilot_8wekyb3d8bbwe.exe", "Microsoft.Copilot_8wekyb3d8bbd8b3d8.exe"),
    "vscode": (r"C:\Users\cahar\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Visual Studio Code\Visual Studio Code.lnk", "Code.exe"),
    "windows images": (r"C:\Program Files (x86)\Windows Photo Viewer\ImagingDevices.exe", "ImagingDevices.exe"),
    "notepad": (r"C:\Windows\notepad.exe", "notepad.exe"),
    "cyberpunk 2077": (r"C:\Users\cahar\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Steam\Cyberpunk 2077.url", "Cyberpunk 2077.url"),
}

recognizer = sr.Recognizer()
microphone = sr.Microphone()


# ---------- OPEN APPLICATION ----------
def open_app(name):
    path = os.path.expandvars(APPS[name][0])
    if not os.path.exists(path):
        return f"Error: {name} not found at {path}"
    try:
        subprocess.Popen([path], shell=True)
        return f"Opened {name.title()}"
    except Exception as e:
        return f"Error opening {name}: {e}"


# ---------- CLOSE APPLICATION ----------
def close_app(name):
    process = APPS[name][1]
    result = subprocess.run(
        ["taskkill", "/IM", process],
        capture_output=True,
        text=True
    )
    if result.returncode == 0:
        return f"Closed {name.title()}"
    return f"{name.title()} is not running or could not be closed"


# ---------- AVATARS ----------
def make_avatar(master, kind):
    avatar_color = HEADER_GREEN if kind == "bot" else BUBBLE_USER
    return ctk.CTkLabel(
        master,
        text="🤖" if kind == "bot" else "👤",
        width=40,
        height=40,
        fg_color=avatar_color,
        corner_radius=20,
        font=("Segoe UI Emoji", 20)
    )


# ---------- CHAT BUBBLES ----------
class ChatBubble(ctk.CTkFrame):
    def __init__(self, master, text, sender="bot"):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(1, weight=1)

        avatar = make_avatar(self, sender)
        bubble = ctk.CTkLabel(
            self,
            text=text,
            font=FONT,
            text_color=TEXT_DARK,
            fg_color=BUBBLE_BOT if sender == "bot" else BUBBLE_USER,
            corner_radius=18,
            wraplength=280,
            justify="left",
            padx=14,
            pady=10,
        )

        if sender == "bot":
            avatar.grid(row=0, column=0, padx=(6, 6), pady=4, sticky="n")
            bubble.grid(row=0, column=1, padx=(0, 6), pady=4, sticky="w")
        else:
            avatar.grid(row=0, column=2, padx=(6, 6), pady=4, sticky="n")
            bubble.grid(row=0, column=1, padx=(6, 0), pady=4, sticky="e")


# ---------- MAIN CHAT APPLICATION ----------
class ChatApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # ---------- AI CONVERSATION HISTORY ----------
        self.chat_history = [
            {
                "role": "system",
                "content": "You are a helpful, friendly assistant. Give clear and useful answers."
            }
        ]

        # ---------- TEXT-TO-SPEECH QUEUE ----------
        self.speech_queue = queue.Queue()
        threading.Thread(target=self.speech_worker, daemon=True).start()

        self.title("Online Chart")
        self.geometry("420x720")
        self.configure(fg_color=BG_MAIN)
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # --- HEADER ---
        header = ctk.CTkFrame(self, fg_color=HEADER_GREEN, corner_radius=0, height=55)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)

        ctk.CTkLabel(
            header, text="✕", font=("Segoe UI", 18), text_color="white"
        ).pack(side="left", padx=15)

        ctk.CTkLabel(
            header, text="ONLINE CHART",
            font=("Segoe UI", 15, "bold"), text_color="white"
        ).pack(side="left", expand=True)

        # --- CHAT AREA ---
        self.chat_frame = ctk.CTkScrollableFrame(
            self, fg_color="#FFFFFF", corner_radius=20
        )
        self.chat_frame.grid(row=1, column=0, padx=12, pady=10, sticky="nsew")
        self.chat_frame.grid_columnconfigure(0, weight=1)

        # --- BOTTOM INPUT BAR ---
        bottom = ctk.CTkFrame(
            self, fg_color=HEADER_GREEN, corner_radius=0, height=60
        )
        bottom.grid(row=2, column=0, sticky="ew")
        bottom.grid_propagate(False)
        bottom.grid_columnconfigure(0, weight=1)

        self.entry = ctk.CTkEntry(
            bottom,
            placeholder_text="Type a message…",
            fg_color="white",
            text_color=TEXT_DARK,
            border_width=0,
            corner_radius=18,
        )
        self.entry.grid(row=0, column=0, padx=(12, 6), pady=12, sticky="ew")
        self.entry.bind("<Return>", lambda event: self.send_typed())

        # --- SEND BUTTON ---
        self.send_btn = ctk.CTkButton(
            bottom,
            text="➤",
            width=45,
            height=38,
            fg_color="white",
            text_color=HEADER_GREEN,
            hover_color="#E8F5E9",
            corner_radius=18,
            font=("Segoe UI", 16, "bold"),
            command=self.send_typed,
        )
        self.send_btn.grid(row=0, column=1, padx=(0, 12))

        # --- MICROPHONE BUTTON ---
        self.mic_btn = ctk.CTkButton(
            bottom,
            text="🎤",
            width=45,
            height=38,
            fg_color="white",
            text_color=HEADER_GREEN,
            hover_color="#E8F5E9",
            corner_radius=18,
            font=("Segoe UI", 16),
            command=self.start_listening,
        )
        self.mic_btn.grid(row=0, column=2, padx=(0, 12))

        # --- WELCOME MESSAGE ---
        self.add_bubble("Hi! I'm a chat bot. How can I help you?", "bot")

    # ---------- LOCAL AI RESPONSE ----------
    def ask_ollama(self, text):
        self.chat_history.append({"role": "user", "content": text})
        threading.Thread(target=self.ollama_worker, daemon=True).start()

    # ---------- OLLAMA BACKGROUND WORKER ----------
    def ollama_worker(self):
        try:
            # Pass a snapshot so the worker uses a consistent conversation.
            messages = list(self.chat_history)
            response = chat(model="llama3.2", messages=messages)
            answer = response.message.content
            self.chat_history.append({"role": "assistant", "content": answer})
            self.after(0, lambda answer=answer: self.add_bubble(answer, "bot"))
        except Exception as e:
            error_message = f"AI error: {e}"
            self.after(0, lambda msg=error_message: self.add_bubble(msg, "bot"))

    # ---------- TEXT TO SPEECH ----------
    def speech_worker(self):
        try:
            pygame.mixer.init()
        except Exception as e:
            print("Audio initialization error:", e)
            return

        while True:
            text = self.speech_queue.get()
            if text is None:
                self.speech_queue.task_done()
                break

            audio_file = None
            try:
                speech = gTTS(text=text, lang="en")
                with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as temp_file:
                    audio_file = temp_file.name

                speech.save(audio_file)
                pygame.mixer.music.load(audio_file)
                pygame.mixer.music.play()

                while pygame.mixer.music.get_busy():
                    time.sleep(0.1)

                pygame.mixer.music.unload()

            except Exception as e:
                print("Text-to-speech error:", e)
            finally:
                if audio_file and os.path.exists(audio_file):
                    try:
                        os.remove(audio_file)
                    except OSError:
                        pass
                self.speech_queue.task_done()

        pygame.mixer.quit()

    # ---------- UI HELPERS ----------
    def add_bubble(self, text, sender):
        row = ChatBubble(self.chat_frame, text, sender)
        row.pack(fill="x", pady=2)

        self.after(
            30,
            lambda: self.chat_frame._parent_canvas.yview_moveto(1.0)
        )

        if sender == "bot" and text != "🎤 Listening…":
            self.speech_queue.put(text)

    # ---------- TYPED INPUT ----------
    def send_typed(self):
        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, "end")
        self.handle_input(text)

    # ---------- VOICE INPUT ----------
    def start_listening(self):
        self.mic_btn.configure(state="disabled")
        self.add_bubble("🎤 Listening…", "bot")

        threading.Thread(target=self._listen_worker, daemon=True).start()

    def _listen_worker(self):
        try:
            with microphone as source:
                recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = recognizer.listen(source, timeout=5, phrase_time_limit=5)

            text = recognizer.recognize_google(audio).lower()
            self.after(0, lambda text=text: self.handle_input(text, from_voice=True))

        except sr.UnknownValueError:
            self.after(0, lambda: self.add_bubble(
                "Sorry, I couldn't understand you.", "bot"
            ))
        except sr.RequestError:
            self.after(0, lambda: self.add_bubble(
                "Speech service unavailable.", "bot"
            ))
        except Exception as e:
            error_message = f"Mic error: {e}"
            self.after(0, lambda msg=error_message: self.add_bubble(msg, "bot"))
        finally:
            self.after(0, lambda: self.mic_btn.configure(state="normal"))

    # ---------- COMMAND HANDLING ----------
    def handle_input(self, text, from_voice=False):
        text = text.strip()
        if not text:
            return

        self.add_bubble(("🎤 " if from_voice else "") + text, "user")
        command_text = text.lower().strip()

        # Exit command
        if command_text in ("quit", "exit"):
            self.add_bubble("Goodbye!", "bot")
            self.after(800, self.destroy)
            return

        parts = command_text.split(maxsplit=1)

        # Open or close applications
        if parts[0] in ("open", "close"):
            if len(parts) != 2:
                self.add_bubble("Please provide an application name.", "bot")
                return

            action, app = parts
            if app not in APPS:
                self.add_bubble(f"Unknown app '{app}'.", "bot")
                return

            result = open_app(app) if action == "open" else close_app(app)
            self.add_bubble(result, "bot")
            return

        # Send everything else to local AI
        self.ask_ollama(text)


# ---------- RUN APPLICATION ----------
if __name__ == "__main__":
    ChatApp().mainloop()
