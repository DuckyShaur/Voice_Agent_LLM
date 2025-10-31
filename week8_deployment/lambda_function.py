import json
import boto3
import os
from datetime import datetime
import base64

# Initialize AWS services
lex_client = boto3.client('lexv2-runtime')
polly_client = boto3.client('polly')
s3_client = boto3.client('s3')

# Configuration
LEX_BOT_ID = os.environ.get('LEX_BOT_ID')
LEX_BOT_ALIAS_ID = os.environ.get('LEX_BOT_ALIAS_ID')
LEX_LOCALE_ID = os.environ.get('LEX_LOCALE_ID', 'en_US')
S3_BUCKET = os.environ.get('S3_BUCKET', 'voice-agent-audio')

def lambda_handler(event, context):
    """
    Main Lambda handler
    
    Expected event structure:
    {
        "action": "process_voice" | "process_text" | "get_schedule",
        "audio": "base64_encoded_audio" (for process_voice),
        "text": "user message" (for process_text),
        "session_id": "unique_session_id"
    }
    """
    
    try:
        action = event.get('action', 'process_text')
        session_id = event.get('session_id', generate_session_id())
        
        if action == 'process_voice':
            return handle_voice_input(event, session_id)
        
        elif action == 'process_text':
            return handle_text_input(event, session_id)
        
        elif action == 'get_schedule':
            return handle_get_schedule(event, session_id)
        
        else:
            return error_response(f"Unknown action: {action}")
    
    except Exception as e:
        print(f"Error in lambda_handler: {e}")
        return error_response(str(e))

def handle_voice_input(event, session_id):
    """Handle voice input (audio -> text -> response -> audio)"""
    
    try:
        # Get audio data
        audio_base64 = event.get('audio')
        if not audio_base64:
            return error_response("No audio data provided")
        
        # Decode audio
        audio_bytes = base64.b64decode(audio_base64)
        
        # Save to S3 for processing
        audio_key = f"sessions/{session_id}/input_{datetime.now().isoformat()}.wav"
        s3_client.put_object(
            Bucket=S3_BUCKET,
            Key=audio_key,
            Body=audio_bytes
        )
        
        # Transcribe using Amazon Transcribe (simplified)
        # In production, you'd use Transcribe service
        # For now, we'll use a placeholder
        transcribed_text = transcribe_audio(audio_bytes)
        
        # Process through Lex
        lex_response = process_with_lex(transcribed_text, session_id)
        
        # Generate speech response
        audio_response = synthesize_speech(lex_response['message'])
        
        # Save response audio to S3
        response_key = f"sessions/{session_id}/output_{datetime.now().isoformat()}.mp3"
        s3_client.put_object(
            Bucket=S3_BUCKET,
            Key=response_key,
            Body=audio_response
        )
        
        return success_response({
            'transcribed_text': transcribed_text,
            'response_text': lex_response['message'],
            'response_audio_url': get_s3_url(response_key),
            'intent': lex_response.get('intent'),
            'session_id': session_id
        })
    
    except Exception as e:
        print(f"Error in handle_voice_input: {e}")
        return error_response(str(e))

def handle_text_input(event, session_id):
    """Handle text input (text -> response -> audio)"""
    
    try:
        text = event.get('text')
        if not text:
            return error_response("No text provided")
        
        # Process through Lex
        lex_response = process_with_lex(text, session_id)
        
        # Generate speech response
        audio_response = synthesize_speech(lex_response['message'])
        
        # Save to S3
        response_key = f"sessions/{session_id}/output_{datetime.now().isoformat()}.mp3"
        s3_client.put_object(
            Bucket=S3_BUCKET,
            Key=response_key,
            Body=audio_response
        )
        
        return success_response({
            'response_text': lex_response['message'],
            'response_audio_url': get_s3_url(response_key),
            'intent': lex_response.get('intent'),
            'slots': lex_response.get('slots', {}),
            'session_id': session_id
        })
    
    except Exception as e:
        print(f"Error in handle_text_input: {e}")
        return error_response(str(e))

def handle_get_schedule(event, session_id):
    """Get schedule from DynamoDB or Google Calendar"""
    
    try:
        # In production, query DynamoDB or Calendar API
        # For now, return mock data
        schedule = {
            'today': [
                {'time': '10:00', 'title': 'Team standup', 'duration': 30},
                {'time': '14:00', 'title': 'Client meeting', 'duration': 60}
            ],
            'tomorrow': [
                {'time': '09:00', 'title': 'Project review', 'duration': 45}
            ]
        }
        
        return success_response({
            'schedule': schedule,
            'session_id': session_id
        })
    
    except Exception as e:
        print(f"Error in handle_get_schedule: {e}")
        return error_response(str(e))

def process_with_lex(text, session_id):
    """Process text through Amazon Lex"""
    
    try:
        response = lex_client.recognize_text(
            botId=LEX_BOT_ID,
            botAliasId=LEX_BOT_ALIAS_ID,
            localeId=LEX_LOCALE_ID,
            sessionId=session_id,
            text=text
        )
        
        # Extract response
        messages = response.get('messages', [])
        message_text = messages[0].get('content', '') if messages else 'I did not understand that.'
        
        intent = response.get('sessionState', {}).get('intent', {})
        slots = intent.get('slots', {})
        
        return {
            'message': message_text,
            'intent': intent.get('name'),
            'slots': slots,
            'session_state': response.get('sessionState')
        }
    
    except Exception as e:
        print(f"Error in process_with_lex: {e}")
        return {
            'message': 'Sorry, I encountered an error processing your request.',
            'intent': None,
            'slots': {}
        }

def synthesize_speech(text):
    """Convert text to speech using Amazon Polly"""
    
    try:
        response = polly_client.synthesize_speech(
            Text=text,
            OutputFormat='mp3',
            VoiceId='Joanna',  # or 'Matthew', 'Salli', etc.
            Engine='neural'  # Use neural engine for better quality
        )
        
        # Get audio stream
        audio_stream = response['AudioStream'].read()
        return audio_stream
    
    except Exception as e:
        print(f"Error in synthesize_speech: {e}")
        return b''

def transcribe_audio(audio_bytes):
    """
    Transcribe audio using Amazon Transcribe
    Note: This is simplified. In production, use TranscribeStreamingClient
    """
    # Placeholder - implement actual transcription
    # You would use boto3 transcribe client here
    return "Transcribed text placeholder"

def generate_session_id():
    """Generate unique session ID"""
    import uuid
    return str(uuid.uuid4())

def get_s3_url(key):
    """Generate S3 presigned URL"""
    try:
        url = s3_client.generate_presigned_url(
            'get_object',
            Params={'Bucket': S3_BUCKET, 'Key': key},
            ExpiresIn=3600  # 1 hour
        )
        return url
    except Exception as e:
        print(f"Error generating S3 URL: {e}")
        return None

def success_response(data):
    """Format success response"""
    return {
        'statusCode': 200,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*'
        },
        'body': json.dumps({
            'success': True,
            'data': data,
            'timestamp': datetime.now().isoformat()
        })
    }

def error_response(error_message):
    """Format error response"""
    return {
        'statusCode': 500,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*'
        },
        'body': json.dumps({
            'success': False,
            'error': error_message,
            'timestamp': datetime.now().isoformat()
        })
    }

# For local testing
if __name__ == "__main__":
    # Test event
    test_event = {
        'action': 'process_text',
        'text': 'Book a meeting for tomorrow at 2pm',
        'session_id': 'test-session-123'
    }
    
    result = lambda_handler(test_event, None)
    print(json.dumps(result, indent=2))