from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from datetime import datetime, timedelta
import os
import json

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/calendar']

class GoogleCalendarService:
    def __init__(self, credentials_file='credentials.json', token_file='token.json'):
        """
        Initialize Google Calendar service
        
        Setup instructions:
        1. Go to https://console.cloud.google.com/
        2. Create a new project or select existing
        3. Enable Google Calendar API
        4. Create OAuth 2.0 credentials (Desktop app)
        5. Download credentials.json
        """
        self.credentials_file = credentials_file
        self.token_file = token_file
        self.service = None
        self._authenticate()
    
    def _authenticate(self):
        """Authenticate with Google Calendar API"""
        creds = None
        
        # Load existing token
        if os.path.exists(self.token_file):
            creds = Credentials.from_authorized_user_file(self.token_file, SCOPES)
        
        # If no valid credentials, let user log in
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not os.path.exists(self.credentials_file):
                    raise FileNotFoundError(
                        f"Credentials file not found: {self.credentials_file}\n"
                        "Please download from Google Cloud Console"
                    )
                
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_file, SCOPES
                )
                creds = flow.run_local_server(port=0)
            
            # Save credentials for next run
            with open(self.token_file, 'w') as token:
                token.write(creds.to_json())
        
        self.service = build('calendar', 'v3', credentials=creds)
        print("✓ Connected to Google Calendar")
    
    def create_event(self, summary, start_datetime, duration_minutes=30, 
                    description="", location="", attendees=None):
        """
        Create a calendar event
        
        Args:
            summary: Event title
            start_datetime: datetime object for start time
            duration_minutes: Duration in minutes
            description: Event description
            location: Event location
            attendees: List of email addresses
        
        Returns:
            dict: Created event details
        """
        try:
            end_datetime = start_datetime + timedelta(minutes=duration_minutes)
            
            event = {
                'summary': summary,
                'location': location,
                'description': description,
                'start': {
                    'dateTime': start_datetime.isoformat(),
                    'timeZone': 'America/New_York',  # Adjust as needed
                },
                'end': {
                    'dateTime': end_datetime.isoformat(),
                    'timeZone': 'America/New_York',
                },
                'reminders': {
                    'useDefault': False,
                    'overrides': [
                        {'method': 'email', 'minutes': 24 * 60},
                        {'method': 'popup', 'minutes': 10},
                    ],
                },
            }
            
            # Add attendees if provided
            if attendees:
                event['attendees'] = [{'email': email} for email in attendees]
            
            # Create event
            event = self.service.events().insert(
                calendarId='primary',
                body=event
            ).execute()
            
            return {
                'id': event['id'],
                'link': event.get('htmlLink'),
                'summary': event['summary'],
                'start': event['start']['dateTime']
            }
            
        except HttpError as error:
            print(f"❌ Calendar API Error: {error}")
            return None
    
    def get_events(self, time_min=None, time_max=None, max_results=10):
        """
        Get calendar events
        
        Args:
            time_min: Start time (datetime)
            time_max: End time (datetime)
            max_results: Maximum number of events to return
        
        Returns:
            list: List of events
        """
        try:
            if not time_min:
                time_min = datetime.utcnow()
            if not time_max:
                time_max = time_min + timedelta(days=7)
            
            events_result = self.service.events().list(
                calendarId='primary',
                timeMin=time_min.isoformat() + 'Z',
                timeMax=time_max.isoformat() + 'Z',
                maxResults=max_results,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            
            # Format events
            formatted_events = []
            for event in events:
                start = event['start'].get('dateTime', event['start'].get('date'))
                formatted_events.append({
                    'id': event['id'],
                    'summary': event.get('summary', 'No title'),
                    'start': start,
                    'link': event.get('htmlLink')
                })
            
            return formatted_events
            
        except HttpError as error:
            print(f"❌ Calendar API Error: {error}")
            return []
    
    def update_event(self, event_id, **kwargs):
        """
        Update an existing event
        
        Args:
            event_id: Event ID to update
            **kwargs: Fields to update (summary, start_datetime, etc.)
        """
        try:
            # Get existing event
            event = self.service.events().get(
                calendarId='primary',
                eventId=event_id
            ).execute()
            
            # Update fields
            if 'summary' in kwargs:
                event['summary'] = kwargs['summary']
            
            if 'start_datetime' in kwargs:
                start_dt = kwargs['start_datetime']
                duration = kwargs.get('duration_minutes', 30)
                end_dt = start_dt + timedelta(minutes=duration)
                
                event['start'] = {
                    'dateTime': start_dt.isoformat(),
                    'timeZone': 'America/New_York',
                }
                event['end'] = {
                    'dateTime': end_dt.isoformat(),
                    'timeZone': 'America/New_York',
                }
            
            # Update event
            updated_event = self.service.events().update(
                calendarId='primary',
                eventId=event_id,
                body=event
            ).execute()
            
            return {
                'id': updated_event['id'],
                'link': updated_event.get('htmlLink'),
                'summary': updated_event['summary']
            }
            
        except HttpError as error:
            print(f"❌ Calendar API Error: {error}")
            return None
    
    def delete_event(self, event_id):
        """Delete a calendar event"""
        try:
            self.service.events().delete(
                calendarId='primary',
                eventId=event_id
            ).execute()
            return True
        except HttpError as error:
            print(f"❌ Calendar API Error: {error}")
            return False
    
    def check_availability(self, date, time_min="09:00", time_max="17:00"):
        """
        Check availability for a specific date
        
        Returns:
            list: Available time slots
        """
        try:
            # Parse date and create time range
            start = datetime.strptime(f"{date} {time_min}", "%Y-%m-%d %H:%M")
            end = datetime.strptime(f"{date} {time_max}", "%Y-%m-%d %H:%M")
            
            # Get events for the day
            events = self.get_events(time_min=start, time_max=end)
            
            # Find gaps (simplified)
            if not events:
                return [f"All day free ({time_min} - {time_max})"]
            
            busy_times = []
            for event in events:
                start_time = datetime.fromisoformat(event['start'].replace('Z', '+00:00'))
                busy_times.append(start_time.strftime("%H:%M"))
            
            return busy_times
            
        except Exception as error:
            print(f"❌ Error checking availability: {error}")
            return []

# Test function
def test_calendar():
    """Test Google Calendar integration"""
    print("Testing Google Calendar Integration\n" + "="*60)
    
    try:
        cal = GoogleCalendarService()
        
        # Get upcoming events
        print("\n1. Fetching upcoming events:")
        events = cal.get_events(max_results=5)
        for event in events:
            print(f"  • {event['summary']} - {event['start']}")
        
        # Create test event
        print("\n2. Creating test event:")
        tomorrow = datetime.now() + timedelta(days=1)
        test_time = tomorrow.replace(hour=14, minute=0, second=0, microsecond=0)
        
        result = cal.create_event(
            summary="Voice Agent Test Meeting",
            start_datetime=test_time,
            duration_minutes=30,
            description="Test event created by voice agent"
        )
        
        if result:
            print(f"  ✓ Created: {result['summary']}")
            print(f"  Link: {result['link']}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print("\nMake sure you have:")
        print("1. credentials.json from Google Cloud Console")
        print("2. Enabled Google Calendar API")

if __name__ == "__main__":
    test_calendar()