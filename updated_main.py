import sys
import os
import time
import threading
import json
from PyQt6.QtWidgets import *
from PyQt6.QtCore import *
from PyQt6.QtGui import *
from faster_whisper import WhisperModel
import sounddevice as sd
import numpy as np
import torch
import subprocess
import pyttsx3
from universal_automation_engine import UniversalAutomationEngine
# Fix Qt DPI warnings
os.environ['QT_ENABLE_HIGHDPI_SCALING'] = '1'
os.environ['QT_AUTO_SCREEN_SCALE_FACTOR'] = '1'

# Prevent PyAutoGUI from setting DPI awareness (conflicts with Qt)
if sys.platform == "win32":
    import ctypes
    ctypes.windll.user32.SetProcessDPIAware = lambda: None
class EVAMainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("EVA - Enhanced Virtual Assistant")
        self.setGeometry(100, 100, 1200, 800)
        
        # Initialize core components
        self.automation_engine = UniversalAutomationEngine()
        self.setup_whisper()
        self.setup_tts()
        self.setup_ui()
        
        # State variables
        self.is_listening = False
        self.wake_word_detected = False
        self.last_command = ""
        
        print("🚀 EVA Universal Assistant Ready!")
    
    def setup_whisper(self):
        """Setup Whisper for speech recognition"""
        try:
            device = "cuda" if torch.cuda.is_available() else "cpu"
            compute_type = "float16" if device == "cuda" else "int8"
            
            print(f"🎤 Loading Whisper model on {device}...")
            self.whisper_model = WhisperModel(
                "base", 
                device=device, 
                compute_type=compute_type
            )
            print("✅ Whisper model loaded successfully!")
            
        except Exception as e:
            print(f"❌ Whisper setup failed: {e}")
            sys.exit(1)
    
    def setup_tts(self):
        """Setup Text-to-Speech"""
        try:
            self.tts_engine = pyttsx3.init()
            voices = self.tts_engine.getProperty('voices')
            
            # Set female voice if available
            for voice in voices:
                if 'female' in voice.name.lower() or 'zira' in voice.name.lower():
                    self.tts_engine.setProperty('voice', voice.id)
                    break
            
            self.tts_engine.setProperty('rate', 180)
            self.tts_engine.setProperty('volume', 0.9)
            
            print("🔊 TTS engine initialized!")
            
        except Exception as e:
            print(f"⚠ TTS setup failed: {e}")
            self.tts_engine = None
    
    def setup_ui(self):
        """Setup JARVIS-style UI"""
        # Main widget and layout
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout(main_widget)
        
        # Set dark theme
        self.setStyleSheet("""
            QMainWindow {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0a0a0a, stop:1 #1a1a1a);
                color: #00d4ff;
                font-family: 'Segoe UI', Arial;
            }
            QLabel {
                color: #00d4ff;
                font-weight: bold;
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #ff6b00, stop:1 #ffa500);
                color: white;
                border: 2px solid #00d4ff;
                border-radius: 15px;
                padding: 15px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #00d4ff, stop:1 #0099cc);
                border: 2px solid #ff6b00;
            }
            QTextEdit {
                background-color: rgba(0, 0, 0, 0.7);
                color: #00d4ff;
                border: 2px solid #00d4ff;
                border-radius: 10px;
                padding: 10px;
                font-size: 12px;
            }
        """)
        
        # Title
        title = QLabel("🤖 EVA - Enhanced Virtual Assistant")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 32px; margin: 20px; color: #ff6b00;")
        layout.addWidget(title)
        
        # Status display
        self.status_label = QLabel("🟢 Ready - Say 'EVA' followed by your command")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet("font-size: 18px; margin: 10px;")
        layout.addWidget(self.status_label)
        
        # Control buttons
        button_layout = QHBoxLayout()
        
        self.listen_button = QPushButton("🎤 START LISTENING")
        self.listen_button.clicked.connect(self.toggle_listening)
        button_layout.addWidget(self.listen_button)
        
        self.stop_button = QPushButton("⏹ STOP")
        self.stop_button.clicked.connect(self.stop_listening)
        button_layout.addWidget(self.stop_button)
        
        layout.addLayout(button_layout)
        
        # Command log
        log_label = QLabel("📋 Command Log:")
        log_label.setStyleSheet("font-size: 16px; margin-top: 20px;")
        layout.addWidget(log_label)
        
        self.log_text = QTextEdit()
        self.log_text.setMaximumHeight(200)
        layout.addWidget(self.log_text)
        
        # System info
        self.system_info = QLabel(self.get_system_info())
        self.system_info.setStyleSheet("font-size: 12px; margin: 10px; color: #888;")
        layout.addWidget(self.system_info)
        
        # Capabilities display
        capabilities_label = QLabel("🎯 Universal Capabilities:")
        capabilities_label.setStyleSheet("font-size: 16px; margin-top: 10px;")
        layout.addWidget(capabilities_label)
        
        capabilities_text = QLabel("""
        • 🖥️ Launch ANY application by name
        • 📁 Open files and folders anywhere on system
        • 🌐 Control browsers with specific profiles
        • 💻 Execute code in VS Code, run programs
        • 🎮 Launch games (Steam, Epic, etc.)
        • 🔧 System control (volume, screenshot, power)
        • 🎵 Media control (Spotify, YouTube, etc.)
        • 📧 Email automation and communication
        • 🔍 Universal search and file operations
        • ⚡ Custom automation learning
        """)
        capabilities_text.setStyleSheet("font-size: 12px; color: #ccc; margin: 10px;")
        layout.addWidget(capabilities_text)
        
    def get_system_info(self) -> str:
        """Get system information"""
        try:
            import psutil
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            gpu_info = "CUDA Available" if torch.cuda.is_available() else "CPU Only"
            
            apps_found = len(self.automation_engine.installed_apps)
            files_indexed = len(self.automation_engine.file_index)
            
            return f"💻 CPU: {cpu_percent:.1f}% | 🧠 RAM: {memory.percent:.1f}% | {gpu_info} | 📱 Apps: {apps_found} | 📁 Files: {files_indexed}"
        except:
            return "💻 System information unavailable"
    
    def log_message(self, message: str):
        """Log message to UI"""
        timestamp = time.strftime("%H:%M:%S")
        self.log_text.append(f"[{timestamp}] {message}")
        
        # Keep log size manageable
        if self.log_text.document().lineCount() > 100:
            cursor = self.log_text.textCursor()
            cursor.movePosition(cursor.MoveOperation.Start)
            cursor.movePosition(cursor.MoveOperation.Down, cursor.MoveMode.KeepAnchor, 10)
            cursor.removeSelectedText()
    
    def speak(self, text: str):
        """Text-to-speech output"""
        if self.tts_engine:
            try:
                self.tts_engine.say(text)
                self.tts_engine.runAndWait()
            except Exception as e:
                print(f"TTS Error: {e}")
    
    def toggle_listening(self):
        """Toggle listening state"""
        if not self.is_listening:
            self.start_listening()
        else:
            self.stop_listening()
    
    def start_listening(self):
        """Start listening for commands"""
        if self.is_listening:
            return
            
        self.is_listening = True
        self.listen_button.setText("🔴 LISTENING...")
        self.status_label.setText("🎤 Listening for 'EVA' wake word...")
        
        # Start listening thread
        self.listen_thread = threading.Thread(target=self.listen_loop, daemon=True)
        self.listen_thread.start()
        
        self.log_message("🎤 Started listening for voice commands")
        self.speak("EVA is now listening")
    
    def stop_listening(self):
        """Stop listening"""
        self.is_listening = False
        self.listen_button.setText("🎤 START LISTENING")
        self.status_label.setText("🔴 Stopped listening")
        
        self.log_message("⏹ Stopped listening")
        self.speak("Listening stopped")
    
    def listen_loop(self):
        """Enhanced listening loop with VAD and better audio handling"""
        try:
            samplerate = 16000
            chunk_duration = 8  # Increased to 8 seconds for better context
            buffer_size = int(chunk_duration * samplerate)
        
            print("🎤 Starting enhanced audio capture...")
        
            while self.is_listening:
                try:
                    # Record longer audio chunk
                    audio = sd.rec(
                    buffer_size, 
                    samplerate=samplerate, 
                    channels=1, 
                    dtype='float32'
                    )
                    sd.wait()
                
                    # Enhanced volume check
                    max_volume = np.max(np.abs(audio))
                    if max_volume < 0.02:  # Increased threshold
                        continue
                
                    print(f"🎵 Audio captured - Volume: {max_volume:.3f}")
                
                    # Transcribe with ONLY supported parameters
                    segments, info = self.whisper_model.transcribe(
                    audio.flatten(),
                    language="en",
                    beam_size=5,
                    temperature=0.0
                    )
                
                    # Convert generator to list (IMPORTANT!)
                    segments = list(segments)
                
                    # ENHANCED: Better text combination and cleaning
                    full_text = ""
                    for segment in segments:
                        text = segment.text.strip()
                        if text:  # Only add non-empty segments
                            full_text += text + " "
                
                    # Clean and normalize the text
                    full_text = self._clean_transcription(full_text)
                
                    if not full_text:
                        continue
                
                    print(f"🎤 Heard: '{full_text}'")
                
                    # ENHANCED: Better wake word detection
                    wake_word_found, command = self._detect_wake_word_and_command(full_text)
                
                    if wake_word_found:
                        if command:
                            print(f"✅ Wake word detected! Command: '{command}'")
                            QTimer.singleShot(0, lambda cmd=command: self.process_command(cmd))
                        else:
                            print("✅ Wake word detected - Waiting for command...")
                            QTimer.singleShot(0, lambda: self.status_label.setText("🎤 EVA activated - Say your command"))
                            self.speak("Yes?")
                    else:
                        print(f"❌ No wake word in: '{full_text}'")
                
                except Exception as e:
                    print(f"❌ Audio processing error: {e}")
                    time.sleep(0.5)
                    continue
                
        except Exception as e:
            print(f"❌ Listen loop failed: {e}")
            QTimer.singleShot(0, self.stop_listening)

def _clean_transcription(self, text: str) -> str:
    """Clean and normalize transcription text"""
    if not text:
        return ""
    
    # Convert to lowercase and strip
    text = text.lower().strip()
    
    # Remove extra spaces and punctuation
    import re
    text = re.sub(r'[^\w\s]', '', text)  # Remove punctuation
    text = re.sub(r'\s+', ' ', text)     # Normalize spaces
    
    # Handle common misrecognitions
    replacements = {
        'iva': 'eva',
        'yeva': 'eva', 
        'ever': 'eva',
        'ava': 'eva',
        'eva ': 'eva ',
        'watch up': 'whatsapp',
        'what sup': 'whatsapp',
        'what sap': 'whatsapp',
        'wijsup': 'whatsapp',
        'opens': 'open',
        'launch': 'open',
        'start': 'open'
    }
    
    for wrong, correct in replacements.items():
        text = text.replace(wrong, correct)
    
    return text.strip()

def _detect_wake_word_and_command(self, text: str) -> tuple:
    """Enhanced wake word detection with fuzzy matching"""
    text = text.lower().strip()
    
    # Direct wake word detection
    wake_words = ['eva', 'ava', 'iva', 'ever', 'yeva']
    
    found_wake_word = False
    command = ""
    
    for wake_word in wake_words:
        if wake_word in text:
            found_wake_word = True
            # Extract everything after the wake word
            parts = text.split(wake_word, 1)
            if len(parts) > 1:
                command = parts[1].strip()
            break
    
    return found_wake_word, command


def _clean_transcription(self, text: str) -> str:
    """Clean and normalize transcription text"""
    if not text:
        return ""
    
    # Convert to lowercase and strip
    text = text.lower().strip()
    
    # Remove extra spaces and punctuation
    import re
    text = re.sub(r'[^\w\s]', '', text)  # Remove punctuation
    text = re.sub(r'\s+', ' ', text)     # Normalize spaces
    
    # Handle common misrecognitions
    replacements = {
        'iva': 'eva',
        'yeva': 'eva', 
        'ever': 'eva',
        'ava': 'eva',
        'eva ': 'eva ',
        'watch up': 'whatsapp',
        'what sup': 'whatsapp',
        'what sap': 'whatsapp',
        'wijsup': 'whatsapp',
        'opens': 'open',
        'launch': 'open',
        'start': 'open'
    }
    
    for wrong, correct in replacements.items():
        text = text.replace(wrong, correct)
    
    return text.strip()

def _detect_wake_word_and_command(self, text: str) -> tuple:
    """Enhanced wake word detection with fuzzy matching"""
    text = text.lower().strip()
    
    # Direct wake word detection
    wake_words = ['eva', 'ava', 'iva', 'ever', 'yeva']
    
    found_wake_word = False
    command = ""
    
    for wake_word in wake_words:
        if wake_word in text:
            found_wake_word = True
            # Extract everything after the wake word
            parts = text.split(wake_word, 1)
            if len(parts) > 1:
                command = parts[1].strip()
            break
    
    return found_wake_word, command


    
    def process_command(self, command: str):
        """Process voice command with enhanced debugging"""
        if not command.strip():
            print("❌ Empty command received")
            return
        
        self.last_command = command
        print(f"🎯 Processing command: '{command}'")
        self.log_message(f"🎯 Command: {command}")
        self.status_label.setText(f"⚡ Processing: {command}")
    
        try:
            # Use universal automation engine with debugging
            print(f"🔄 Calling automation engine with: '{command}'")
            success = self.automation_engine.execute_any_command(command)
            print(f"🔄 Automation engine returned: {success}")
        
            if success:
                response = f"✅ Command executed successfully"
                self.status_label.setText("✅ Command completed successfully")
            else:
                response = f"❌ Could not execute command"
                self.status_label.setText("❌ Command failed")
        
            self.log_message(response)
            self.speak("Done" if success else "Sorry, I couldn't do that")
        
            # Reset status after delay
            QTimer.singleShot(3000, lambda: self.status_label.setText("🎤 Ready for next command"))
        
        except Exception as e:
            error_msg = f"❌ Error processing command: {str(e)}"
            print(f"❌ Exception in process_command: {e}")
            import traceback
            traceback.print_exc()
            self.log_message(error_msg)
            self.status_label.setText("❌ Processing error")
            self.speak("Sorry, there was an error")


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("EVA Universal Assistant")
    
    # Set application icon
    app.setWindowIcon(QIcon("eva_icon.png") if os.path.exists("eva_icon.png") else QIcon())
    
    window = EVAMainWindow()
    window.show()
    
    try:
        sys.exit(app.exec())
    except KeyboardInterrupt:
        print("\n👋 EVA shutting down...")
        window.automation_engine.close_database()

if __name__ == "__main__":
    main()
