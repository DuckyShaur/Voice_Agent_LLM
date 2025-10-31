from datetime import datetime, timedelta
import json
from typing import List, Dict, Optional
import uuid

class Appointment:
    def __init__(self, date, time, duration, purpose, participant=""):
        self.id = str(uuid.uuid4())
        self.date = date  # "YYYY-MM-DD"
        self.time = time  # "HH:MM"
        self.duration = duration  # minutes
        self.purpose = purpose
        self.participant = participant
        self.created_at = datetime.now().isoformat()
        
    def to_dict(self):
        return {
            'id': self.id,
            'date': self.date,
            'time': self.time,
            'duration': self.duration,
            'purpose': self.purpose,
            'participant': self.participant,
            'created_at': self.created_at
        }
    
    def __str__(self):
        return f"{self.purpose} on {self.date} at {self.time} ({self.duration}min)"

class SchedulerLogic:
    def __init__(self):
        self.appointments: List[Appointment] = []
        self.business_hours = {
            'start': '09:00',
            'end': '17:00'
        }
        
    def handle_action(self, action: Dict) -> str:
        """
        Handle scheduling actions
        
        Args:
            action: Dictionary with action details from NLP
        
        Returns:
            str: Result message
        """
        action_type = action.get('type', 'none')
        
        if action_type == 'book':
            return self.book_appointment(action)
        elif action_type == 'reschedule':
            return self.reschedule_appointment(action)
        elif action_type == 'cancel':
            return self.cancel_appointment(action)
        elif action_type == 'check':
            return self.check_availability(action)
        
        return ""
    
    def book_appointment(self, action: Dict) -> str:
        """Book a new appointment"""
        date = action.get('date')
        time = action.get('time')
        duration = action.get('duration', 30)
        purpose = action.get('purpose', 'General appointment')
        participant = action.get('participant', '')
        
        # Validate required fields
        if not date or not time:
            return "⚠️ I need both a date and time to book the appointment."
        
        # Parse and validate date/time
        try:
            parsed_date = self._parse_date(date)
            parsed_time = self._parse_time(time)
        except ValueError as e:
            return f"⚠️ {str(e)}"
        
        # Check for conflicts
        if self._has_conflict(parsed_date, parsed_time, duration):
            return f"⚠️ There's already an appointment scheduled for {parsed_date} at {parsed_time}. Would you like a different time?"
        
        # Check business hours
        if not self._is_within_business_hours(parsed_time, duration):
            return f"⚠️ This time is outside business hours ({self.business_hours['start']} - {self.business_hours['end']})."
        
        # Create appointment
        appointment = Appointment(
            date=parsed_date,
            time=parsed_time,
            duration=duration,
            purpose=purpose,
            participant=participant
        )
        
        self.appointments.append(appointment)
        
        return f"✅ Booked: {appointment}"
    
    def reschedule_appointment(self, action: Dict) -> str:
        """Reschedule an existing appointment"""
        # Find appointment by date/time or purpose
        old_date = action.get('old_date')
        new_date = action.get('date')
        new_time = action.get('time')
        
        if not self.appointments:
            return "⚠️ No appointments found to reschedule."
        
        # For simplicity, reschedule the most recent appointment
        appointment = self.appointments[-1]
        
        if new_date:
            appointment.date = self._parse_date(new_date)
        if new_time:
            appointment.time = self._parse_time(new_time)
        
        return f"✅ Rescheduled to: {appointment}"
    
    def cancel_appointment(self, action: Dict) -> str:
        """Cancel an appointment"""
        if not self.appointments:
            return "⚠️ No appointments found to cancel."
        
        # For simplicity, cancel the most recent appointment
        appointment = self.appointments.pop()
        return f"✅ Cancelled: {appointment}"
    
    def check_availability(self, action: Dict) -> str:
        """Check availability for a date/time"""
        date = action.get('date')
        
        if not date:
            # Show all appointments
            return self._format_appointments_list()
        
        parsed_date = self._parse_date(date)
        
        # Find appointments on this date
        day_appointments = [
            apt for apt in self.appointments 
            if apt.date == parsed_date
        ]
        
        if not day_appointments:
            return f"✅ You're completely free on {parsed_date}."
        
        times = [apt.time for apt in day_appointments]
        return f"📅 On {parsed_date}, you have appointments at: {', '.join(times)}"
    
    def get_all_appointments(self) -> List[Dict]:
        """Get all appointments"""
        return [apt.to_dict() for apt in self.appointments]
    
    def _format_appointments_list(self) -> str:
        """Format all appointments for display"""
        if not self.appointments:
            return "📅 No appointments scheduled."
        
        sorted_apts = sorted(self.appointments, key=lambda x: (x.date, x.time))
        
        lines = ["📅 Your upcoming appointments:"]
        for apt in sorted_apts:
            lines.append(f"  • {apt}")
        
        return "\n".join(lines)
    
    def _parse_date(self, date_str: str) -> str:
        """Parse date string to YYYY-MM-DD format"""
        date_str = date_str.lower().strip()
        
        today = datetime.now()
        
        # Handle relative dates
        if date_str == 'today':
            return today.strftime('%Y-%m-%d')
        
        elif date_str == 'tomorrow':
            return (today + timedelta(days=1)).strftime('%Y-%m-%d')
        
        elif 'next' in date_str:
            # Handle "next monday", etc.
            days = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
            for i, day in enumerate(days):
                if day in date_str:
                    days_ahead = i - today.weekday()
                    if days_ahead <= 0:
                        days_ahead += 7
                    return (today + timedelta(days=days_ahead)).strftime('%Y-%m-%d')
        
        # Remove common suffixes (1st, 2nd, 3rd, 4th, etc.)
        date_str = date_str.replace('st', '').replace('nd', '').replace('rd', '').replace('th', '')
        date_str = date_str.strip()
        
        # Try parsing month names
        months = {
            'january': 1, 'jan': 1,
            'february': 2, 'feb': 2,
            'march': 3, 'mar': 3,
            'april': 4, 'apr': 4,
            'may': 5,
            'june': 6, 'jun': 6,
            'july': 7, 'jul': 7,
            'august': 8, 'aug': 8,
            'september': 9, 'sep': 9, 'sept': 9,
            'october': 10, 'oct': 10,
            'november': 11, 'nov': 11,
            'december': 12, 'dec': 12
        }
        
        # Try "October 6" or "Oct 6" format
        for month_name, month_num in months.items():
            if month_name in date_str:
                # Extract the day number
                parts = date_str.split()
                for part in parts:
                    if part.isdigit():
                        day = int(part)
                        # Use current year, or next year if date has passed
                        try_date = datetime(today.year, month_num, day)
                        if try_date < today:
                            try_date = datetime(today.year + 1, month_num, day)
                        return try_date.strftime('%Y-%m-%d')
        
        # Try to parse as date
        try:
            # Try various formats
            for fmt in ['%Y-%m-%d', '%m/%d/%Y', '%m-%d-%Y', '%m/%d', '%m-%d']:
                try:
                    parsed = datetime.strptime(date_str, fmt)
                    if parsed.year == 1900:  # No year provided
                        parsed = parsed.replace(year=today.year)
                    return parsed.strftime('%Y-%m-%d')
                except ValueError:
                    continue
        except:
            pass
        
        raise ValueError(f"Could not parse date: {date_str}")
    
    def _parse_time(self, time_str: str) -> str:
        """Parse time string to HH:MM format"""
        time_str = time_str.lower().strip().replace('at', '').strip()
        
        # Handle AM/PM
        is_pm = 'pm' in time_str
        is_am = 'am' in time_str
        time_str = time_str.replace('pm', '').replace('am', '').strip()
        
        try:
            # Try HH:MM format
            if ':' in time_str:
                parts = time_str.split(':')
                hour = int(parts[0])
                minute = int(parts[1])
            else:
                # Just hour
                hour = int(time_str)
                minute = 0
            
            # Convert to 24-hour format
            if is_pm and hour != 12:
                hour += 12
            elif is_am and hour == 12:
                hour = 0
            
            return f"{hour:02d}:{minute:02d}"
        except:
            raise ValueError(f"Could not parse time: {time_str}")
    
    def _has_conflict(self, date: str, time: str, duration: int) -> bool:
        """Check if appointment conflicts with existing ones"""
        new_start = datetime.strptime(f"{date} {time}", '%Y-%m-%d %H:%M')
        new_end = new_start + timedelta(minutes=duration)
        
        for apt in self.appointments:
            if apt.date != date:
                continue
            
            existing_start = datetime.strptime(f"{apt.date} {apt.time}", '%Y-%m-%d %H:%M')
            existing_end = existing_start + timedelta(minutes=apt.duration)
            
            # Check for overlap
            if (new_start < existing_end) and (new_end > existing_start):
                return True
        
        return False
    
    def _is_within_business_hours(self, time: str, duration: int) -> bool:
        """Check if time is within business hours"""
        start_time = datetime.strptime(time, '%H:%M').time()
        end_time = (datetime.strptime(time, '%H:%M') + timedelta(minutes=duration)).time()
        
        business_start = datetime.strptime(self.business_hours['start'], '%H:%M').time()
        business_end = datetime.strptime(self.business_hours['end'], '%H:%M').time()
        
        return start_time >= business_start and end_time <= business_end

# Test function
def test_scheduler():
    """Test scheduler logic"""
    scheduler = SchedulerLogic()
    
    print("Testing Scheduler Logic\n" + "="*50)
    
    # Test booking
    print("\n1. Book appointment:")
    result = scheduler.book_appointment({
        'date': 'tomorrow',
        'time': '2pm',
        'duration': 30,
        'purpose': 'Team meeting'
    })
    print(result)
    
    # Test checking availability
    print("\n2. Check all appointments:")
    result = scheduler.check_availability({})
    print(result)
    
    # Test conflict
    print("\n3. Try to book conflicting appointment:")
    result = scheduler.book_appointment({
        'date': 'tomorrow',
        'time': '2:15pm',
        'duration': 30,
        'purpose': 'Client call'
    })
    print(result)
    
    # Test non-conflicting
    print("\n4. Book non-conflicting appointment:")
    result = scheduler.book_appointment({
        'date': 'tomorrow',
        'time': '3pm',
        'duration': 60,
        'purpose': 'Project review'
    })
    print(result)
    
    # Show all
    print("\n5. All appointments:")
    print(scheduler._format_appointments_list())

if __name__ == "__main__":
    test_scheduler()