import asyncio
from datetime import datetime, timedelta
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from week6_basic_agent.asr_service import DeepgramASR
from week6_basic_agent.nlp_service import OpenAINLP
from week6_basic_agent.tts_service import CoquiTTS
from week6_basic_agent.scheduler_logic import SchedulerLogic
from week6_basic_agent.config import Config
from week7_integration.calendar_service import GoogleCalendarService
import sounddevice as sd
import json

class EnhancedVoiceAgent:
    """Voice agent with Google Calendar integration"""
    
    def __init__(self):
        self.config = Config()
        self.asr = DeepgramASR(self.config.DEEPGRAM_API_KEY)
        self.nlp = OpenAINLP(self.config.OPENAI_API_KEY)
        self.tts = CoquiTTS()
        self.scheduler = SchedulerLogic()
        self.conversation_history = []
        self.is_listening = False
        self.should_exit = False  # Flag for auto-exit after booking
        
        # Initialize Google Calendar
        try:
            self.calendar = GoogleCalendarService()
            print("✓ Google Calendar connected")
        except Exception as e:
            print(f"⚠️  Calendar not available: {e}")
            self.calendar = None
    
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
    
    async def speak(self, text):
        """Convert text to speech and play"""
        print(f"🔊 Agent: {text}")
        audio = await self.tts.synthesize(text)
        sd.play(audio, samplerate=22050)
        sd.wait()
    
    async def generate_response(self, user_input):
        """Enhanced response generation with calendar context"""
        
        # Get calendar context if available
        calendar_context = None
        if self.calendar:
            try:
                # Get upcoming events for context
                upcoming = self.calendar.get_events(max_results=5)
                calendar_context = {
                    "upcoming_events": upcoming,
                    "has_calendar": True
                }
            except:
                calendar_context = {"has_calendar": False}
        
        # Build enhanced system context
        system_context = {
            "role": "You are a helpful scheduling assistant with calendar access",
            "capabilities": [
                "Book appointments in Google Calendar",
                "Check real calendar availability",
                "Reschedule existing calendar events",
                "Cancel calendar appointments",
                "View upcoming events"
            ],
            "calendar_status": "connected" if self.calendar else "disconnected"
        }
        
        if calendar_context:
            system_context["calendar_data"] = calendar_context
        
        # Get NLP response (synchronous - no await)
        response = self.nlp.get_response(
            user_input,
            self.conversation_history,
            system_context
        )
        
        # Extract intent and handle calendar actions
        action = self.nlp.extract_intent(user_input, response)
        
        if action['type'] != 'none' and self.calendar:
            result = await self.handle_calendar_action(action)
            if result:
                response = f"{response}\n\n{result}"
        
        return response
    
    async def handle_calendar_action(self, action):
        """Handle calendar-specific actions"""
        action_type = action.get('type')
        
        try:
            if action_type == 'book':
                result = await self.book_to_calendar(action)
                # Auto-exit after successful booking
                if result and "Successfully booked" in result:
                    # Add exit message that won't be read
                    print("\n🎉 Appointment confirmed! Session will end after this message.\n")
                    self.should_exit = True
                return result
            
            elif action_type == 'check':
                return await self.check_calendar(action)
            
            elif action_type == 'reschedule':
                return await self.reschedule_calendar(action)
            
            elif action_type == 'cancel':
                return await self.cancel_calendar(action)
        
        except Exception as e:
            print(f"❌ Calendar action error: {e}")
            import traceback
            traceback.print_exc()
            return "I encountered an issue with the calendar. Let me try again."
        
        return None
    
    async def book_to_calendar(self, action):
        """Book appointment to Google Calendar"""
        date = action.get('date')
        time = action.get('time')
        duration = action.get('duration', 30)
        purpose = action.get('purpose', 'Meeting')
        doctor_name = action.get('doctor_name', '')
        
        # Build comprehensive title
        if doctor_name:
            title = f"{purpose} with Dr. {doctor_name}"
        elif purpose and purpose.strip():
            title = purpose
        else:
            title = 'Appointment'
        
        if not date or not time:
            return "I need both a date and time to book the appointment."
        
        # Parse date and time
        try:
            date_str = self.scheduler._parse_date(date)
            time_str = self.scheduler._parse_time(time)
            
            print(f"\n🔍 DEBUG - Booking Details:")
            print(f"   Date: {date_str}")
            print(f"   Time: {time_str}")
            print(f"   Duration: {duration} minutes")
            print(f"   Purpose: '{purpose}'")
            print(f"   Doctor: '{doctor_name}'")
            print(f"   Final Title: '{title}'")
            
            # Combine into datetime
            dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
            print(f"   Final datetime: {dt.strftime('%Y-%m-%d %H:%M %p')}")
            
            # Check for conflicts
            events = self.calendar.get_events(
                time_min=dt,
                time_max=dt + timedelta(minutes=duration)
            )
            
            if events:
                return f"⚠️  You already have an event at that time: {events[0]['summary']}"
            
            # Build description
            description_parts = [f"Booked via voice agent on {datetime.now().strftime('%Y-%m-%d at %H:%M')}"]
            if doctor_name:
                description_parts.append(f"Doctor: Dr. {doctor_name}")
            description_parts.append(f"Duration: {duration} minutes")
            
            # Create event in Google Calendar
            print(f"\n📤 Creating calendar event...")
            result = self.calendar.create_event(
                summary=title,
                start_datetime=dt,
                duration_minutes=duration,
                description="\n".join(description_parts)
            )
            
            if result:
                print(f"✅ Calendar event created successfully!")
                print(f"   Event ID: {result['id']}")
                print(f"   Calendar link: {result['link']}\n")
                
                formatted_date = dt.strftime('%A, %B %d')
                formatted_time = dt.strftime('%I:%M %p')
                duration_str = f"{duration} minutes" if duration < 60 else f"{duration // 60} hour{'s' if duration > 60 else ''}"
                
                # Response for console (with details)
                console_response = f"✅ Booked to Google Calendar!\n\n"
                console_response += f"📋 {title}\n"
                console_response += f"📅 {formatted_date} at {formatted_time}\n"
                console_response += f"⏱️  Duration: {duration_str}\n"
                if doctor_name:
                    console_response += f"👨‍⚕️ Doctor: Dr. {doctor_name}\n"
                console_response += f"\n🔗 View in calendar: {result['link']}"
                
                # Response for voice (short and natural)
                voice_response = f"Successfully booked {title} for {formatted_date} at {formatted_time}"
                if duration != 30:
                    voice_response += f" for {duration_str}"
                voice_response += ". Your appointment has been added to your calendar."
                
                # Print detailed version to console
                print(console_response)
                
                # Return voice-friendly version
                return voice_response
            else:
                return "Sorry, I couldn't create the calendar event. Please check your calendar permissions."
        
        except Exception as e:
            print(f"\n❌ Error booking to calendar: {e}")
            import traceback
            traceback.print_exc()
            return f"Error booking to calendar: {str(e)}"
    
    async def check_calendar(self, action):
        """Check calendar availability"""
        date = action.get('date')
        
        try:
            if not date:
                # Show upcoming events
                events = self.calendar.get_events(max_results=5)
                
                if not events:
                    return "📅 No upcoming events scheduled."
                
                lines = ["📅 Your upcoming events:"]
                for event in events:
                    dt = datetime.fromisoformat(event['start'].replace('Z', '+00:00'))
                    lines.append(f"  • {event['summary']} - {dt.strftime('%B %d at %I:%M %p')}")
                
                return "\n".join(lines)
            
            else:
                # Check specific date
                date_str = self.scheduler._parse_date(date)
                dt_start = datetime.strptime(f"{date_str} 00:00", "%Y-%m-%d %H:%M")
                dt_end = dt_start + timedelta(days=1)
                
                events = self.calendar.get_events(
                    time_min=dt_start,
                    time_max=dt_end
                )
                
                if not events:
                    formatted_date = dt_start.strftime('%A, %B %d')
                    return f"✅ You're completely free on {formatted_date}."
                
                formatted_date = dt_start.strftime('%A, %B %d')
                lines = [f"📅 Events on {formatted_date}:"]
                for event in events:
                    dt = datetime.fromisoformat(event['start'].replace('Z', '+00:00'))
                    lines.append(f"  • {event['summary']} at {dt.strftime('%I:%M %p')}")
                
                return "\n".join(lines)
        
        except Exception as e:
            print(f"❌ Error checking calendar: {e}")
            return f"Error checking calendar: {str(e)}"
    
    async def reschedule_calendar(self, action):
        """Reschedule calendar event"""
        # Get recent events
        events = self.calendar.get_events(max_results=5)
        
        if not events:
            return "No events found to reschedule."
        
        # For simplicity, reschedule the next event
        event_id = events[0]['id']
        
        new_date = action.get('date')
        new_time = action.get('time')
        
        if new_date and new_time:
            try:
                date_str = self.scheduler._parse_date(new_date)
                time_str = self.scheduler._parse_time(new_time)
                new_dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
                
                result = self.calendar.update_event(
                    event_id,
                    start_datetime=new_dt
                )
                
                if result:
                    formatted_date = new_dt.strftime('%A, %B %d')
                    formatted_time = new_dt.strftime('%I:%M %p')
                    return f"✅ Rescheduled: {result['summary']} to {formatted_date} at {formatted_time}"
            except Exception as e:
                return f"Error rescheduling: {str(e)}"
        
        return "I need a new date and time to reschedule."
    
    async def cancel_calendar(self, action):
        """Cancel calendar event"""
        # Get recent events
        events = self.calendar.get_events(max_results=5)
        
        if not events:
            return "No events found to cancel."
        
        # Cancel the first upcoming event
        event_id = events[0]['id']
        event_name = events[0]['summary']
        
        if self.calendar.delete_event(event_id):
            return f"✅ Cancelled: {event_name}"
        
        return "Failed to cancel the event."
    
    async def conversation_loop(self):
        """Main conversation loop with voice"""
        print("\n" + "="*60)
        print("🤖 Enhanced Voice Agent with Calendar (OneByzero Style)")
        print("="*60)
        
        # Welcome message
        welcome = "Hello! I'm your scheduling assistant with calendar access. How can I help you today?"
        await self.speak(welcome)
        
        while True:
            try:
                # Check if we should exit after successful booking
                if self.should_exit:
                    print("\n👋 Exiting after successful booking...")
                    await asyncio.sleep(2)  # Give time for message to finish
                    break
                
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
                
                # Exit after successful booking with a goodbye
                if self.should_exit:
                    await asyncio.sleep(1)
                    farewell = "Goodbye! Have a great day."
                    await self.speak(farewell)
                    await asyncio.sleep(1)
                    break
                
            except KeyboardInterrupt:
                print("\n\n👋 Shutting down gracefully...")
                break
            except Exception as e:
                print(f"❌ Error: {e}")
                import traceback
                traceback.print_exc()
                await self.speak("I'm sorry, I encountered an error. Could you please repeat that?")

async def main():
    """Entry point for voice agent"""
    agent = EnhancedVoiceAgent()
    await agent.conversation_loop()

if __name__ == "__main__":
    asyncio.run(main())