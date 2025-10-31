from deepgram import DeepgramClient, PrerecordedOptions, FileSource
import asyncio
import io
import wave

class DeepgramASR:
    def __init__(self, api_key):
        self.client = DeepgramClient(api_key)
        self.options = PrerecordedOptions(
            model="nova-2",
            language="en-US",
            punctuate=True,
            utterances=True,
            smart_format=True,
            diarize=False
        )
    
    async def transcribe(self, audio_data, sample_rate=16000):
        """
        Transcribe audio data to text
        
        Args:
            audio_data: numpy array of audio samples
            sample_rate: sample rate of audio
        
        Returns:
            str: Transcribed text
        """
        try:
            # Convert numpy array to WAV bytes
            wav_buffer = io.BytesIO()
            with wave.open(wav_buffer, 'wb') as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)  # 16-bit
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(audio_data.tobytes())
            
            wav_buffer.seek(0)
            audio_bytes = wav_buffer.read()
            
            # Create file source
            payload: FileSource = {
                "buffer": audio_bytes,
            }
            
            # Transcribe
            response = self.client.listen.prerecorded.v("1").transcribe_file(
                payload,
                self.options
            )
            
            # Extract transcript
            if response.results and response.results.channels:
                transcript = response.results.channels[0].alternatives[0].transcript
                return transcript.strip()
            
            return ""
            
        except Exception as e:
            print(f"❌ Deepgram Error: {e}")
            return ""
    
    async def transcribe_streaming(self, audio_stream):
        """
        For real-time streaming transcription
        (Advanced implementation for future use)
        """
        # This would use Deepgram's streaming API
        # Implementation depends on your audio pipeline
        pass

# Test function
async def test_deepgram():
    """Test Deepgram ASR with sample audio"""
    import numpy as np
    from config import Config
    
    config = Config()
    asr = DeepgramASR(config.DEEPGRAM_API_KEY)
    
    # Generate test audio (1 second of silence)
    test_audio = np.zeros(16000, dtype=np.int16)
    
    print("Testing Deepgram ASR...")
    result = await asr.transcribe(test_audio)
    print(f"Result: {result}")

if __name__ == "__main__":
    asyncio.run(test_deepgram())