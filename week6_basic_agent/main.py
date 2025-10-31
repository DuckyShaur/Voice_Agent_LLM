import asyncio
import sounddevice as sd
import numpy as np
from asr_service import DeepgramASR
from nlp_service import OpenAINLP
from tts_service import CoquiTTS
from scheduler_logic import SchedulerLogic
from config import Config
import json

class VoiceAgent:
    def __init__(self):
        self.config = Config()
        self.asr = DeepgramASR(self.config.DEEPGRAM_API_KEY)
        self.nlp = OpenAINLP(self.config.OPENAI_API_KEY)
        self.tts = CoquiTTS()
        self.scheduler = SchedulerLogic()
        self.conversation_history = []
        self.is_listening = False
        
    async def listen(self, duration=5, sample_rate=16000):
        """Capture audio from microphone"""
        print("🎤 Listening...")
        recording = sd.rec(
            int(duration * sample_rate),
            samplerate=sample_rate,
            channels=1,
            dtype='int16'
        )
        sd.wait()
        print("✓ Audio captured")
        return recording.flatten()
    
    async def process_audio(self, audio_data):
        """Send audio to Deepgram for transcription"""
        transcript = await self.asr.transcribe(audio_data)
        print(f"📝 You said: {transcript}")
        return transcript
    
    async def generate_response(self, user_input):
        """Generate intelligent response using OpenAI"""
        # Add context about scheduler capabilities
        system_context = {
            "role": "You are a helpful scheduling assistant. You can:",
            "capabilities": [
                "Book appointments",
                "Reschedule existing appointments",
                "Cancel appointments",
                "Check availability"
            ],
            "current_bookings": self.scheduler.get_all_appointments()
        }
        
        # Get NLP response (removed await - now synchronous)
        response = self.nlp.get_response(
            user_input,
            self.conversation_history,
            system_context
        )
        
        # Check if scheduling action is needed
        action = self.nlp.extract_intent(user_input, response)
        
        if action['type'] != 'none':
            result = self.scheduler.handle_action(action)
            response = f"{response}\n\n{result}"
        
        return response
    
    async def speak(self, text):
        """Convert text to speech and play"""
        print(f"🔊 Agent: {text}")
        audio = await self.tts.synthesize(text)
        sd.play(audio, samplerate=22050)
        sd.wait()
    
    async def conversation_loop(self):
        """Main conversation loop"""
        print("\n" + "="*60)
        print("🤖 Voice Agent Started (OneByzero Style)")
        print("="*60)
        
        # Welcome message
        welcome = "Hello! I'm your scheduling assistant. How can I help you today?"
        await self.speak(welcome)
        
        while True:
            try:
                # Listen for user input
                audio = await self.listen(duration=5)
                
                # Transcribe
                user_input = await self.process_audio(audio)
                
                if not user_input or user_input.strip() == "":
                    continue
                
                # Check for exit commands
                if any(word in user_input.lower() for word in ['exit', 'quit', 'goodbye', 'bye']):
                    farewell = "Goodbye! Have a great day!"
                    await self.speak(farewell)
                    break
                
                # Add to conversation history
                self.conversation_history.append({
                    "role": "user",
                    "content": user_input
                })
                
                # Generate response
                response = await self.generate_response(user_input)
                
                # Add to conversation history
                self.conversation_history.append({
                    "role": "assistant",
                    "content": response
                })
                
                # Speak response
                await self.speak(response)
                
            except KeyboardInterrupt:
                print("\n\n👋 Shutting down gracefully...")
                break
            except Exception as e:
                print(f"❌ Error: {e}")
                await self.speak("I'm sorry, I encountered an error. Could you please repeat that?")

async def main():
    """Entry point"""
    agent = VoiceAgent()
    await agent.conversation_loop()

if __name__ == "__main__":
    asyncio.run(main())