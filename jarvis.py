import sys
import threading
import speech_recognition as sr
import edge_tts
import pygame
import webbrowser
import customtkinter as ctk
import time
import os
import io
import sounddevice as sd
import numpy as np
import scipy.io.wavfile as wav
import re
import requests

import chromadb
from sentence_transformers import SentenceTransformer

import logging
logging.getLogger("transformers").setLevel(logging.ERROR)
from transformers import pipeline

# Clean Cool-Tone Cyber Palette
BG_COLOR = "#0A0B10"       
PANEL_COLOR = "#121420"    
CYAN_GLOW = "#00F0FF"      
BLUE_MUTED = "#3A506B"     
BLUE_BRIGHT = "#1ABC9C"    
TEXT_COLOR = "#E2E8F0"     
WHITE_FLASH = "#FFFFFF"

ctk.set_appearance_mode("dark")

class JarvisDashboard(ctk.CTk):
    def get_dynamic_weather(self, city_name):
        """Fetches weather for any city dynamically without API keys."""
        try:
            # Cleans up the string and inserts it into the text-based weather utility
            city_clean = city_name.strip().replace(" ", "+")
            url = f"https://wttr.in/{city_clean}?format=3"
            response = requests.get(url, timeout=3)
            return response.text.strip()
        except:
            return f"Unable to establish connection to the radar for {city_name}."

    def get_world_news(self):
        """Pulls and parses top global headlines from an open RSS feed completely locally."""
        try:
            import xml.etree.ElementTree as ET
            # Pulling standard top world news headlines
            url = "https://news.google.com/rss/topics/CAAqJggKIiBDQkFTRWdvSUwyMHZNRGx1YlY4U00xTXRDZ0pJSURvRg?hl=en-US&gl=US&ceid=US:en"
            response = requests.get(url, timeout=4)
            
            root = ET.fromstring(response.content)
            headlines = []
            
            # Extract the top 3 global stories
            for item in root.findall('.//item')[:3]:
                title = item.find('title').text
                # Clean up source tags like " - BBC News" from the end of titles
                clean_title = title.split(" - ")[0]
                headlines.append(clean_title)
                
            return headlines
        except Exception as e:
            return ["Unable to connect to global news arrays right now."]
    def __init__(self):
        super().__init__()

        self.title("J.A.R.V.I.S. Core Interface v2.0")
        self.geometry("600x450")
        self.configure(fg_color=BG_COLOR)
        self.resizable(False, False)

        pygame.mixer.init()

        self.bind("<space>", self.trigger_barge_in)
        self.is_interrupted = False

        self.header_frame = ctk.CTkFrame(self, height=4, fg_color=CYAN_GLOW, corner_radius=0)
        self.header_frame.pack(fill="x", side="top")

        self.title_label = ctk.CTkLabel(self, text="SYSTEM STATUS: BOOTING NEURAL NET...", text_color=CYAN_GLOW, 
                                         font=ctk.CTkFont(size=13, weight="bold", family="Consolas"))
        self.title_label.pack(pady=(20, 5))

        self.visualizer = ctk.CTkFrame(self, width=220, height=220, corner_radius=110, 
                                        fg_color=PANEL_COLOR, border_width=2, border_color=CYAN_GLOW)
        self.visualizer.pack(pady=10)
        self.visualizer.pack_propagate(False)

        self.vis_status = ctk.CTkLabel(self.visualizer, text="LOADING", text_color=CYAN_GLOW,
                                        font=ctk.CTkFont(size=22, weight="bold", family="Consolas"))
        self.vis_status.place(relx=0.5, rely=0.5, anchor="center")

        self.console_frame = ctk.CTkFrame(self, width=540, height=100, fg_color=PANEL_COLOR, 
                                           border_width=1, border_color="#1F2438")
        self.console_frame.pack(pady=20)
        self.console_frame.pack_propagate(False)

        self.log_label = ctk.CTkLabel(self.console_frame, text="[SYS] Initializing Memory Core...", 
                                       text_color=TEXT_COLOR, font=ctk.CTkFont(size=12, family="Consolas"), anchor="w")
        self.log_label.pack(fill="x", padx=15, pady=(10, 2))
        
        self.user_label = ctk.CTkLabel(self.console_frame, text="[USER] Standby...", 
                                        text_color="#6272A4", font=ctk.CTkFont(size=12, family="Consolas"), anchor="w")
        self.user_label.pack(fill="x", padx=15, pady=2)

        self.recognizer = sr.Recognizer()

        # START THE BRAIN THREAD
        self.ai_thread = threading.Thread(target=self.jarvis_brain, daemon=True)
        self.ai_thread.start()

    def update_ui(self, status_text, sys_log, user_log="Standby...", color=CYAN_GLOW):
        self.vis_status.configure(text=status_text, text_color=color)
        self.visualizer.configure(border_color=color)
        self.log_label.configure(text=f"[SYS] {sys_log}")
        if user_log != "Standby...":
            self.user_label.configure(text=f"[USER] {user_log}")

    def trigger_barge_in(self, event=None):
        if pygame.mixer.music.get_busy():
            self.is_interrupted = True
            pygame.mixer.music.stop()
            self.update_ui("INTERRUPTED", "Audio stream severed. Awaiting input...", color=WHITE_FLASH)

    def speak(self, text):
        self.is_interrupted = False
        self.update_ui("SPEAKING", "Synthesizing vocal response...", color=CYAN_GLOW)
        
        sentences = [s.strip() for s in re.split(r'(?<=[.!?]) +', text) if s.strip()]
        if not sentences:
            sentences = [text]

        voice = "en-GB-RyanNeural" 
        
        for i, sentence in enumerate(sentences):
            if self.is_interrupted:
                break 
                
            output_file = f"speech_chunk_{i}.mp3"
            communicate = edge_tts.Communicate(sentence, voice)
            communicate.save_sync(output_file)
            
            if self.is_interrupted:
                break
                
            pygame.mixer.music.load(output_file)
            pygame.mixer.music.play()
            
            while pygame.mixer.music.get_busy():
                if self.is_interrupted:
                    pygame.mixer.music.stop()
                    break
                time.sleep(0.05)
                
            pygame.mixer.music.unload()
            try:
                os.remove(output_file)
            except:
                pass

    def listen_dynamic(self, is_active_mode=False):
        if is_active_mode:
            self.update_ui("LISTENING", "Awaiting your command, Mam...", color=CYAN_GLOW)
        else:
            self.update_ui("STANDBY", "Monitoring room matrix...", user_log="Passive mode", color=BLUE_MUTED)

        fs = 16000 
        blocksize = 1600 
        threshold = 300          
        pre_record_time = 0.4     
        post_speech_silence = 2.5
        
        max_silence_blocks = int(post_speech_silence / 0.1)
        pre_record_blocks = int(pre_record_time / 0.1)
        
        rolling_buffer = []
        recorded_audio = []
        speech_detected = False
        silence_counter = 0
        
        max_duration = 6.0 if is_active_mode else 3.0
        max_total_blocks = int(max_duration / 0.1)
        
        try:
            with sd.InputStream(samplerate=fs, channels=1, dtype='int16', blocksize=blocksize) as stream:
                for _ in range(max_total_blocks):
                    chunk, overflowed = stream.read(blocksize)
                    peak = np.max(np.abs(chunk))
                    
                    if not speech_detected:
                        rolling_buffer.append(chunk)
                        if len(rolling_buffer) > pre_record_blocks:
                            rolling_buffer.pop(0)
                        if peak > threshold:
                            speech_detected = True
                            recorded_audio.extend(rolling_buffer)
                            self.update_ui("RECORDING", "Capturing voice array...", color=CYAN_GLOW)
                    else:
                        recorded_audio.append(chunk)
                        if peak < threshold:
                            silence_counter += 1
                        else:
                            silence_counter = 0
                        if silence_counter >= max_silence_blocks:
                            break
        except Exception as e:
            return ""
            
        if not speech_detected:
            return ""
            
        recording = np.concatenate(recorded_audio)
        wav_io = io.BytesIO()
        wav.write(wav_io, fs, recording)
        wav_io.seek(0)
        
        try:
            self.update_ui("SYNCING", "De-serializing vocal packet...", color=BLUE_BRIGHT)
            with sr.AudioFile(wav_io) as source:
                audio = self.recognizer.record(source)
            query = self.recognizer.recognize_google(audio)
            return query.lower()
        except Exception:
            return ""

    def query_ollama(self, prompt_text):
        """Sends the injected prompt to your local Llama 3.2 model"""
        url = "http://localhost:11434/api/generate"
        payload = {
            "model": "llama3.2",
            "prompt": prompt_text,
            "stream": False
        }
        try:
            response = requests.post(url, json=payload).json()
            return response.get("response", "Error generating response.")
        except Exception as e:
            return "My local language core is offline. Please ensure Ollama is running."

    def jarvis_brain(self):
        # 1. LOAD THE INTENT CLASSIFIER (This is what went missing!)
        self.classifier = pipeline("zero-shot-classification", model="typeform/distilbert-base-uncased-mnli")
        
        # 2. LOAD THE MEMORY VAULT (RAG)
        self.encoder = SentenceTransformer("all-MiniLM-L6-v2")
        self.chroma_client = chromadb.PersistentClient(path="./jarvis_memory")
        self.collection = self.chroma_client.get_or_create_collection(name="user_facts")

        self.title_label.configure(text="SYSTEM STATUS: ONLINE")
        self.speak("All neural pathways are functional. I am online.")
        # 3. EXPAND THE INTENT VOCABULARY
        intents = ["open browser", "play music", "check weather", "read news", "exit program", "general conversation"]

        # NEW: The flag that keeps him awake during a conversation
        conversation_active = False

        while True:
            if not conversation_active:
                # STAGE 1: Passive Wake Word (Sleeping)
                audio_text = self.listen_dynamic(is_active_mode=False)
                
                if "jarvis" not in audio_text:
                    continue
                    
                command = audio_text.split("jarvis", 1)[1].strip()
                
                if command == "":
                    self.speak("Yes, Mam?")
                    command = self.listen_dynamic(is_active_mode=True)
            else:
                # STAGE 1.5: Multi-Turn Follow-Up (Already Awake)
                # He skips the wake word and just listens immediately
                command = self.listen_dynamic(is_active_mode=True)

            # If you didn't say anything, the conversation times out and he goes to sleep
            if command == "":
                conversation_active = False
                continue

            self.update_ui("ANALYZING", "Running intent classification...", user_log=command, color=BLUE_BRIGHT)
            
            # STAGE 3: Intent Routing
            ml_result = self.classifier(command, candidate_labels=intents)
            top_intent = ml_result['labels'][0]
            confidence = ml_result['scores'][0]

            # NEW: We assume the conversation is ongoing unless you exit
            conversation_active = True

            if top_intent == "open browser" and confidence > 0.45:
                self.speak("Opening browser interface.")
                webbrowser.open("https://www.google.com")
            
            elif top_intent == "play music" and confidence > 0.45:
                self.speak("Initializing audio decks.")
                webbrowser.open("https://music.youtube.com")

            # ... (KEEP ALL YOUR OTHER INTENTS EXACTLY THE SAME BELOW THIS LINE) ...        
                # NLP Named Entity Recognition via Llama 3.2
                ner_prompt = (
                    f"Task: Extract only the city name from this sentence: '{command}'. "
                    f"If no specific city or location is mentioned, reply exactly with the word 'Default'. "
                    f"Do not include punctuation, explanations, or any other text. Output single word only."
                )
                
                extracted_city = self.query_ollama(ner_prompt).strip()
                extracted_city = re.sub(r'[^a-zA-Z\s]', '', extracted_city).strip()
                
                if "Default" in extracted_city or not extracted_city:
                    target_location = "Coimbatore" 
                else:
                    target_location = extracted_city
                    
                self.speak(f"Scanning tracking metrics for {target_location}.")
                report = self.get_dynamic_weather(target_location)
                self.speak(f"Current reading: {report}")
            
            elif top_intent == "exit program" and confidence > 0.45:
                self.speak("Powering down systems. Goodbye.")
                self.quit()
                break
                
            else:
                # STAGE 4: Fallback to General Chat with RAG Memory
                self.update_ui("SEARCHING", "Scanning Vector Database...", user_log=command, color="#F39C12")
                query_vector = self.encoder.encode(command).tolist()
                results = self.collection.query(query_embeddings=[query_vector], n_results=1)
                
                retrieved_context = ""
                if results['documents'] and results['documents'][0]:
                    retrieved_context = results['documents'][0][0]
                
                if retrieved_context:
                    system_prompt = f"You are JARVIS, an advanced AI assistant. Keep response under 3 sentences. Knowledge context: '{retrieved_context}'."
                else:
                    system_prompt = "You are JARVIS, an advanced AI assistant. Keep response under 3 sentences."
                
                full_prompt = f"System: {system_prompt}\nUser: {command}\nJARVIS:"
                
                self.update_ui("THINKING", "Generating neural response...", user_log=command, color=BLUE_BRIGHT)
                llm_response = self.query_ollama(full_prompt)
                self.speak(llm_response)

if __name__ == "__main__":
    app = JarvisDashboard()
    app.mainloop()