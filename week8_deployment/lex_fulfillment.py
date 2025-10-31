"""
Lex Fulfillment Handler - lex_fulfillment.py
Handles intent fulfillment for Amazon Lex
"""
import json
import boto3
from datetime import datetime, timedelta
import os

# Initialize services
dynamodb = boto3.resource('dynamodb')
table_name = os.environ.get('DYNAMODB_TABLE', 'appointments-dev')
appointments_table = dynamodb.Table(table_name)

def handler(event, context):
    """
    Lex fulfillment handler
    
    Event structure from Lex:
    {
        "sessionState": {
            "intent": {
                "name": "BookAppointment",
                "slots": {...}
            }
        }
    }
    """
    
    print(f"Received event: {json.dumps(event)}")
    
    intent_name = event['sessionState']['intent']['name']
    slots = event['sessionState']['intent']['slots']
    session_id = event['sessionId']
    
    # Route to appropriate handler
    if intent_name == 'BookAppointment':
        return handle_book_appointment(slots, session_id)
    
    elif intent_name == 'CheckSchedule':
        return handle_check_schedule(slots, session_id)
    
    elif intent_name == 'RescheduleAppointment':
        return handle_reschedule(slots, session_id)
    
    elif intent_name == 'CancelAppointment':
        return handle_cancel(slots, session_id)
    
    else:
        return close_intent(
            intent_name,
            'Failed',
            f"Unknown intent: {intent_name}"
        )

def handle_book_appointment(slots, session_id):
    """Handle booking a new appointment"""
    
    # Extract slot values
    date = get_slot_value(slots, 'Date')
    time = get_slot_value(slots, 'Time')
    purpose = get_slot_value(slots, 'Purpose') or 'General appointment'
    
    # Validate
    if not date or not time:
        return elicit_slot(
            'BookAppointment',
            slots,
            'Date' if not date else 'Time',
            'What date and time would you like?'
        )
    
    # Parse and validate date/time
    try:
        appointment_datetime = parse_datetime(date, time)
        
        # Check if in the past
        if appointment_datetime < datetime.now():
            return close_intent(
                'BookAppointment',
                'Failed',
                "I can't book appointments in the past. Please choose a future date and time."
            )
        
        # Check business hours (9 AM - 5 PM)
        hour = appointment_datetime.hour
        if hour < 9 or hour >= 17:
            return close_intent(
                'BookAppointment',
                'Failed',
                f"That time is outside business hours (9 AM - 5 PM). Please choose a time between 9 AM and 5 PM."
            )
        
        # Check for conflicts
        conflict = check_conflicts(session_id, appointment_datetime)
        if conflict:
            return close_intent(
                'BookAppointment',
                'Failed',
                f"You already have an appointment at {time} on {date}. Would you like a different time?"
            )
        
        # Save to DynamoDB
        appointment_id = save_appointment(
            session_id,
            appointment_datetime,
            purpose
        )
        
        # Success message
        formatted_date = appointment_datetime.strftime('%A, %B %d')
        formatted_time = appointment_datetime.strftime('%I:%M %p')
        
        message = f"✅ I've booked {purpose} for {formatted_date} at {formatted_time}. You'll receive a confirmation shortly."
        
        return close_intent('BookAppointment', 'Fulfilled', message)
    
    except ValueError as e:
        return close_intent(
            'BookAppointment',
            'Failed',
            f"I couldn't understand the date or time. {str(e)}"
        )

def handle_check_schedule(slots, session_id):
    """Handle checking schedule"""
    
    date = get_slot_value(slots, 'Date')
    
    try:
        if date:
            # Check specific date
            target_date = parse_date(date)
            appointments = get_appointments_by_date(session_id, target_date)
            
            if not appointments:
                formatted_date = target_date.strftime('%A, %B %d')
                message = f"You're completely free on {formatted_date}."
            else:
                formatted_date = target_date.strftime('%A, %B %d')
                message = f"On {formatted_date}, you have:\n"
                for apt in appointments:
                    apt_time = datetime.fromisoformat(apt['appointmentDate'])
                    formatted_time = apt_time.strftime('%I:%M %p')
                    message += f"\n• {apt['purpose']} at {formatted_time}"
        else:
            # Show upcoming appointments
            appointments = get_upcoming_appointments(session_id)
            
            if not appointments:
                message = "You have no upcoming appointments."
            else:
                message = "Your upcoming appointments:\n"
                for apt in appointments[:5]:  # Show next 5
                    apt_time = datetime.fromisoformat(apt['appointmentDate'])
                    formatted_date = apt_time.strftime('%A, %B %d')
                    formatted_time = apt_time.strftime('%I:%M %p')
                    message += f"\n• {apt['purpose']} on {formatted_date} at {formatted_time}"
        
        return close_intent('CheckSchedule', 'Fulfilled', message)
    
    except Exception as e:
        return close_intent(
            'CheckSchedule',
            'Failed',
            f"I had trouble checking your schedule: {str(e)}"
        )

def handle_reschedule(slots, session_id):
    """Handle rescheduling appointment"""
    
    new_date = get_slot_value(slots, 'NewDate')
    new_time = get_slot_value(slots, 'NewTime')
    
    if not new_date or not new_time:
        return elicit_slot(
            'RescheduleAppointment',
            slots,
            'NewDate' if not new_date else 'NewTime',
            'What new date and time would you like?'
        )
    
    try:
        # Get most recent appointment
        appointments = get_upcoming_appointments(session_id)
        
        if not appointments:
            return close_intent(
                'RescheduleAppointment',
                'Failed',
                "You don't have any appointments to reschedule."
            )
        
        # Reschedule the first one
        old_appointment = appointments[0]
        new_datetime = parse_datetime(new_date, new_time)
        
        # Update in DynamoDB
        update_appointment(
            session_id,
            old_appointment['appointmentId'],
            new_datetime
        )
        
        formatted_date = new_datetime.strftime('%A, %B %d')
        formatted_time = new_datetime.strftime('%I:%M %p')
        
        message = f"✅ I've rescheduled {old_appointment['purpose']} to {formatted_date} at {formatted_time}."
        
        return close_intent('RescheduleAppointment', 'Fulfilled', message)
    
    except Exception as e:
        return close_intent(
            'RescheduleAppointment',
            'Failed',
            f"I couldn't reschedule the appointment: {str(e)}"
        )

def handle_cancel(slots, session_id):
    """Handle canceling appointment"""
    
    try:
        # Get upcoming appointments
        appointments = get_upcoming_appointments(session_id)
        
        if not appointments:
            return close_intent(
                'CancelAppointment',
                'Failed',
                "You don't have any appointments to cancel."
            )
        
        # Cancel the first one
        appointment = appointments[0]
        
        # Delete from DynamoDB
        delete_appointment(session_id, appointment['appointmentId'])
        
        apt_time = datetime.fromisoformat(appointment['appointmentDate'])
        formatted_date = apt_time.strftime('%A, %B %d at %I:%M %p')
        
        message = f"✅ I've cancelled {appointment['purpose']} scheduled for {formatted_date}."
        
        return close_intent('CancelAppointment', 'Fulfilled', message)
    
    except Exception as e:
        return close_intent(
            'CancelAppointment',
            'Failed',
            f"I couldn't cancel the appointment: {str(e)}"
        )

# Helper functions

def get_slot_value(slots, slot_name):
    """Extract slot value from Lex slots"""
    if slot_name in slots and slots[slot_name]:
        value = slots[slot_name].get('value', {}).get('interpretedValue')
        return value
    return None

def parse_date(date_str):
    """Parse date string to datetime"""
    # Lex returns dates in YYYY-MM-DD format
    return datetime.strptime(date_str, '%Y-%m-%d')

def parse_time(time_str):
    """Parse time string"""
    # Lex returns times in HH:MM format
    return datetime.strptime(time_str, '%H:%M').time()

def parse_datetime(date_str, time_str):
    """Combine date and time"""
    date = parse_date(date_str)
    time = parse_time(time_str)
    return datetime.combine(date.date(), time)

def check_conflicts(user_id, appointment_datetime):
    """Check for scheduling conflicts"""
    # Query DynamoDB for appointments within 30 minutes
    start_time = appointment_datetime - timedelta(minutes=30)
    end_time = appointment_datetime + timedelta(minutes=30)
    
    response = appointments_table.query(
        KeyConditionExpression='userId = :uid',
        FilterExpression='appointmentDate BETWEEN :start AND :end',
        ExpressionAttributeValues={
            ':uid': user_id,
            ':start': start_time.isoformat(),
            ':end': end_time.isoformat()
        }
    )
    
    return len(response.get('Items', [])) > 0

def save_appointment(user_id, appointment_datetime, purpose):
    """Save appointment to DynamoDB"""
    import uuid
    
    appointment_id = str(uuid.uuid4())
    ttl = int((appointment_datetime + timedelta(days=30)).timestamp())
    
    appointments_table.put_item(
        Item={
            'userId': user_id,
            'appointmentId': appointment_id,
            'appointmentDate': appointment_datetime.isoformat(),
            'purpose': purpose,
            'createdAt': datetime.now().isoformat(),
            'ttl': ttl
        }
    )
    
    return appointment_id

def get_appointments_by_date(user_id, target_date):
    """Get appointments for a specific date"""
    start_of_day = target_date.replace(hour=0, minute=0, second=0)
    end_of_day = target_date.replace(hour=23, minute=59, second=59)
    
    response = appointments_table.query(
        IndexName='DateIndex',
        KeyConditionExpression='userId = :uid AND appointmentDate BETWEEN :start AND :end',
        ExpressionAttributeValues={
            ':uid': user_id,
            ':start': start_of_day.isoformat(),
            ':end': end_of_day.isoformat()
        }
    )
    
    return response.get('Items', [])

def get_upcoming_appointments(user_id):
    """Get upcoming appointments"""
    now = datetime.now()
    
    response = appointments_table.query(
        KeyConditionExpression='userId = :uid',
        FilterExpression='appointmentDate >= :now',
        ExpressionAttributeValues={
            ':uid': user_id,
            ':now': now.isoformat()
        },
        ScanIndexForward=True
    )
    
    return sorted(
        response.get('Items', []),
        key=lambda x: x['appointmentDate']
    )

def update_appointment(user_id, appointment_id, new_datetime):
    """Update appointment datetime"""
    appointments_table.update_item(
        Key={
            'userId': user_id,
            'appointmentId': appointment_id
        },
        UpdateExpression='SET appointmentDate = :date',
        ExpressionAttributeValues={
            ':date': new_datetime.isoformat()
        }
    )

def delete_appointment(user_id, appointment_id):
    """Delete appointment"""
    appointments_table.delete_item(
        Key={
            'userId': user_id,
            'appointmentId': appointment_id
        }
    )

# Lex response builders

def close_intent(intent_name, fulfillment_state, message):
    """Close intent with message"""
    return {
        'sessionState': {
            'dialogAction': {
                'type': 'Close'
            },
            'intent': {
                'name': intent_name,
                'state': fulfillment_state
            }
        },
        'messages': [
            {
                'contentType': 'PlainText',
                'content': message
            }
        ]
    }

def elicit_slot(intent_name, slots, slot_to_elicit, message):
    """Elicit a specific slot"""
    return {
        'sessionState': {
            'dialogAction': {
                'type': 'ElicitSlot',
                'slotToElicit': slot_to_elicit
            },
            'intent': {
                'name': intent_name,
                'slots': slots
            }
        },
        'messages': [
            {
                'contentType': 'PlainText',
                'content': message
            }
        ]
    }