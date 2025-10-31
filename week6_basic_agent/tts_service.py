from TTS.api import TTS
import numpy as np
import soundfile as sf
import io

class CoquiTTS:
    def __init__(self, model_name="tts_models/en/ljspeech/tacotron2-DDC"):
        """
        Initialize Coqui TTS
        
        Recommended models:
        - tts_models/en/ljspeech/tacotron2-DDC (fast, good quality)
        - tts_models/en/vctk/vits (multi-speaker)
        - tts_models/en/ljspeech/fast_pitch (very fast)
        """
        print(f"Loading TTS model: {model_name}")
        self.tts = TTS(model_name=model_name)
        self.sample_rate = 22050
        
    async def synthesize(self, text, output_path=None):
        """
        Convert text to speech
        
        Args:
            text: Text to synthesize
            output_path: Optional path to save audio file
        
        Returns:
            numpy array: Audio samples
        """
        try:
            # Generate audio
            if output_path:
                self.tts.tts_to_file(text=text, file_path=output_path)
                # Load the file
                audio, sr = sf.read(output_path)
            else:
                # Generate to memory
                audio = self.tts.tts(text=text)
                audio = np.array(audio)
            
            return audio
            
        except Exception as e:
            print(f"❌ TTS Error: {e}")
            return np.array([])
    
    async def synthesize_streaming(self, text):
        """
        Stream audio generation for long text
        (Useful for reducing latency)
        """
        # Split text into sentences
        sentences = text.split('.')
        
        for sentence in sentences:
            if sentence.strip():
                audio = await self.synthesize(sentence.strip() + '.')
                yield audio
    
    def list_available_models(self):
        """List all available TTS models"""
        return TTS.list_models()
    
    def set_voice(self, speaker_idx=None, language_idx=None):
        """
        Set voice for multi-speaker models
        
        Args:
            speaker_idx: Speaker index for multi-speaker models
            language_idx: Language index for multi-lingual models
        """
        # This depends on the model
        pass

# Alternative: Use faster TTS for production
class FastTTS:
    """Alternative implementation using pyttsx3 for faster response"""
    def __init__(self):
        import pyttsx3
        self.engine = pyttsx3.init()
        
        # Configure voice
        voices = self.engine.getProperty('voices')
        # Set to first English voice
        for voice in voices:
            if 'english' in voice.name.lower():
                self.engine.setProperty('voice', voice.id)
                break
        
        # Set properties
        self.engine.setProperty('rate', 175)  # Speed
        self.engine.setProperty('volume', 0.9)  # Volume
    
    async def synthesize(self, text):
        """Quick synthesis using pyttsx3"""
        # Save to temp file
        import tempfile
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
            temp_path = f.name
        
        self.engine.save_to_file(text, temp_path)
        self.engine.runAndWait()
        
        # Load audio
        audio, sr = sf.read(temp_path)
        
        import os
        os.remove(temp_path)
        
        return audio

# Test function
async def test_tts():
    """Test TTS synthesis"""
    print("Testing Coqui TTS...")
    tts = CoquiTTS()
    
    test_text = "Hello! I'm your scheduling assistant. How can I help you today?"
    audio = await tts.synthesize(test_text)
    
    print(f"Generated audio: {len(audio)} samples")
    
    # Save test output
    sf.write("test_output.wav", audio, 22050)
    print("Saved to test_output.wav")

async def test_fast_tts():
    """Test fast TTS"""
    print("Testing Fast TTS...")
    tts = FastTTS()
    
    test_text = "This is a faster alternative using pyttsx3."
    audio = await tts.synthesize(test_text)
    
    print(f"Generated audio: {len(audio)} samples")

if __name__ == "__main__":
    import asyncio
    
    print("Choose TTS to test:")
    print("1. Coqui TTS (better quality, slower)")
    print("2. Fast TTS (faster, good quality)")
    
    choice = input("Enter choice (1 or 2): ")
    
    if choice == "1":
        asyncio.run(test_tts())
    else:
        asyncio.run(test_fast_tts())