import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Configuration class for all API keys and settings"""
    
    # API Keys
    DEEPGRAM_API_KEY = os.getenv('DEEPGRAM_API_KEY', '')
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')
    
    # Week 7: Google Calendar
    GOOGLE_CALENDAR_CREDENTIALS_FILE = os.getenv('GOOGLE_CALENDAR_CREDENTIALS', 'credentials.json')
    GOOGLE_CALENDAR_TOKEN_FILE = os.getenv('GOOGLE_CALENDAR_TOKEN', 'token.json')
    
    # Week 8: AWS
    AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')
    AWS_ACCESS_KEY_ID = os.getenv('AWS_ACCESS_KEY_ID', '')
    AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY', '')
    
    # Audio Settings
    SAMPLE_RATE = 16000
    AUDIO_CHANNELS = 1
    LISTEN_DURATION = 5  # seconds
    
    # TTS Settings
    TTS_MODEL = "tts_models/en/ljspeech/tacotron2-DDC"
    TTS_SAMPLE_RATE = 22050
    
    # Scheduler Settings
    BUSINESS_HOURS_START = "09:00"
    BUSINESS_HOURS_END = "17:00"
    DEFAULT_APPOINTMENT_DURATION = 30  # minutes
    
    # Conversation Settings
    MAX_CONVERSATION_HISTORY = 10
    
    @classmethod
    def validate(cls):
        """Validate that required API keys are present"""
        errors = []
        
        if not cls.DEEPGRAM_API_KEY:
            errors.append("DEEPGRAM_API_KEY is not set")
        if not cls.OPENAI_API_KEY:
            errors.append("OPENAI_API_KEY is not set")
        
        if errors:
            print("⚠️  Configuration Errors:")
            for error in errors:
                print(f"  - {error}")
            print("\nPlease set these in your .env file")
            return False
        
        return True
    
    @classmethod
    def print_config(cls):
        """Print current configuration (hiding sensitive data)"""
        print("\n" + "="*60)
        print("Current Configuration")
        print("="*60)
        print(f"Deepgram API Key: {'✓ Set' if cls.DEEPGRAM_API_KEY else '✗ Not set'}")
        print(f"OpenAI API Key: {'✓ Set' if cls.OPENAI_API_KEY else '✗ Not set'}")
        print(f"Sample Rate: {cls.SAMPLE_RATE} Hz")
        print(f"TTS Model: {cls.TTS_MODEL}")
        print(f"Business Hours: {cls.BUSINESS_HOURS_START} - {cls.BUSINESS_HOURS_END}")
        print("="*60 + "\n")

if __name__ == "__main__":
    Config.print_config()
    if Config.validate():
        print("✅ Configuration is valid!")
    else:
        print("❌ Configuration has errors!")