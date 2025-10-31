from openai import OpenAI  # Changed from AsyncOpenAI to avoid compatibility issues
import json
import re
from datetime import datetime

class OpenAINLP:
    def __init__(self, api_key):
        self.client = OpenAI(api_key=api_key)  # Using synchronous client
        self.model = "gpt-4"  # or "gpt-3.5-turbo" for cost savings
        
        self.system_prompt = """You are a professional scheduling assistant voice agent.
        
Your capabilities:
- Book new appointments
- Reschedule existing appointments
- Cancel appointments
- Check availability
- Answer questions about scheduling

Guidelines:
- Be concise and natural in your responses (suitable for voice)
- Always confirm details before booking
- Ask for missing information (date, time, purpose)
- Be friendly and professional
- Keep responses under 3 sentences when possible

When handling appointments, extract:
- Action: book/reschedule/cancel/check
- Date and time
- Duration (default 30 minutes)
- Purpose/description
- Participant name if mentioned
"""
    
    def get_response(self, user_input, conversation_history, context=None):
        """
        Generate response using OpenAI GPT
        
        Args:
            user_input: User's current message
            conversation_history: Previous conversation
            context: Additional context (current bookings, etc.)
        
        Returns:
            str: AI response
        """
        try:
            messages = [{"role": "system", "content": self.system_prompt}]
            
            # Add context if provided
            if context:
                context_msg = f"\nCurrent context:\n{json.dumps(context, indent=2)}"
                messages[0]["content"] += context_msg
            
            # Add conversation history (last 10 messages)
            messages.extend(conversation_history[-10:])
            
            # Add current message
            if not conversation_history or conversation_history[-1].get('content') != user_input:
                messages.append({"role": "user", "content": user_input})
            
            # Generate response (synchronous call)
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.7,
                max_tokens=150
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            print(f"❌ OpenAI Error: {e}")
            return "I apologize, I'm having trouble processing that right now."
    
    def extract_intent(self, user_input, ai_response):
        """
        Extract scheduling intent and parameters
        
        Returns:
            dict: {
                'type': 'book'/'reschedule'/'cancel'/'check'/'none',
                'date': datetime or None,
                'time': str,
                'duration': int (minutes),
                'purpose': str,
                'participant': str
            }
        """
        intent = {
            'type': 'none',
            'date': None,
            'time': None,
            'duration': 30,
            'purpose': '',
            'participant': ''
        }
        
        combined_text = f"{user_input} {ai_response}".lower()
        
        # Detect action type
        if any(word in combined_text for word in ['book', 'schedule', 'create', 'set up', 'arrange']):
            intent['type'] = 'book'
        elif any(word in combined_text for word in ['reschedule', 'move', 'change']):
            intent['type'] = 'reschedule'
        elif any(word in combined_text for word in ['cancel', 'delete', 'remove']):
            intent['type'] = 'cancel'
        elif any(word in combined_text for word in ['check', 'available', 'free', 'show']):
            intent['type'] = 'check'
        
        # Extract date patterns
        date_patterns = [
            r'tomorrow',
            r'next (monday|tuesday|wednesday|thursday|friday|saturday|sunday)',
            r'(\d{1,2})[/-](\d{1,2})',
            r'(january|february|march|april|may|june|july|august|september|october|november|december) (\d{1,2})'
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, combined_text)
            if match:
                # Parse date (simplified - you'd want more robust parsing)
                intent['date'] = match.group(0)
                break
        
        # Extract time patterns
        time_patterns = [
            r'(\d{1,2}):(\d{2})\s*(am|pm)?',
            r'(\d{1,2})\s*(am|pm)',
            r'at\s+(\d{1,2})',
        ]
        
        for pattern in time_patterns:
            match = re.search(pattern, combined_text)
            if match:
                intent['time'] = match.group(0)
                break
        
        # Extract duration
        duration_match = re.search(r'(\d+)\s*(minute|hour)', combined_text)
        if duration_match:
            value = int(duration_match.group(1))
            unit = duration_match.group(2)
            intent['duration'] = value * 60 if unit == 'hour' else value
        
        return intent
    
    async def clarify_missing_info(self, intent):
        """Generate clarifying question for missing information"""
        questions = []
        
        if not intent['date']:
            questions.append("What date would you like?")
        if not intent['time']:
            questions.append("What time works for you?")
        if not intent['purpose'] and intent['type'] == 'book':
            questions.append("What is the purpose of this appointment?")
        
        if questions:
            return " ".join(questions)
        return None

# Test function
def test_nlp():
    """Test OpenAI NLP"""
    from config import Config
    
    config = Config()
    nlp = OpenAINLP(config.OPENAI_API_KEY)
    
    test_input = "I need to book an appointment for tomorrow at 2pm"
    response = nlp.get_response(test_input, [])
    print(f"Response: {response}")
    
    intent = nlp.extract_intent(test_input, response)
    print(f"Intent: {json.dumps(intent, indent=2)}")

if __name__ == "__main__":
    test_nlp()