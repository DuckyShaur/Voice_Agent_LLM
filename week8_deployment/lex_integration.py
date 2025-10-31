import boto3
import json
from datetime import datetime

class LexBotManager:
    """Manage Amazon Lex bot configuration and intents"""
    
    def __init__(self, region='us-east-1'):
        self.lex_models = boto3.client('lexv2-models', region_name=region)
        self.lex_runtime = boto3.client('lexv2-runtime', region_name=region)
        self.region = region
    
    def create_scheduling_bot(self, bot_name='SchedulingAssistant'):
        """
        Create a Lex bot for scheduling
        
        Bot Structure:
        - BookAppointment intent
        - RescheduleAppointment intent
        - CancelAppointment intent
        - CheckSchedule intent
        """
        
        try:
            # Create bot
            response = self.lex_models.create_bot(
                botName=bot_name,
                description='Voice scheduling assistant',
                roleArn=self._get_or_create_lex_role(),
                dataPrivacy={'childDirected': False},
                idleSessionTTLInSeconds=300
            )
            
            bot_id = response['botId']
            print(f"✓ Created bot: {bot_id}")
            
            # Create locale
            locale_response = self.lex_models.create_bot_locale(
                botId=bot_id,
                botVersion='DRAFT',
                localeId='en_US',
                nluIntentConfidenceThreshold=0.4
            )
            
            print(f"✓ Created locale: en_US")
            
            # Create intents
            self._create_book_appointment_intent(bot_id)
            self._create_reschedule_intent(bot_id)
            self._create_cancel_intent(bot_id)
            self._create_check_schedule_intent(bot_id)
            
            # Build bot
            self.lex_models.build_bot_locale(
                botId=bot_id,
                botVersion='DRAFT',
                localeId='en_US'
            )
            
            print(f"✓ Building bot... (this takes a few minutes)")
            print(f"Bot ID: {bot_id}")
            
            return bot_id
        
        except Exception as e:
            print(f"Error creating bot: {e}")
            return None
    
    def _create_book_appointment_intent(self, bot_id):
        """Create BookAppointment intent"""
        
        intent = {
            'intentName': 'BookAppointment',
            'description': 'Book a new appointment',
            'sampleUtterances': [
                {'utterance': 'Book an appointment'},
                {'utterance': 'Schedule a meeting'},
                {'utterance': 'I need to book a meeting for {Date} at {Time}'},
                {'utterance': 'Can you schedule {Purpose} for {Date}'},
                {'utterance': 'Set up a {Purpose} meeting tomorrow'},
            ],
            'intentConfirmationSetting': {
                'promptSpecification': {
                    'messageGroupsList': [
                        {
                            'message': {
                                'plainTextMessage': {
                                    'value': 'I will book {Purpose} for {Date} at {Time}. Is this correct?'
                                }
                            }
                        }
                    ]
                },
                'declinationResponse': {
                    'messageGroupsList': [
                        {
                            'message': {
                                'plainTextMessage': {
                                    'value': 'Okay, I have cancelled the booking. What would you like to do?'
                                }
                            }
                        }
                    ]
                }
            },
            'fulfillmentCodeHook': {'enabled': True}
        }
        
        # Add slots
        slots = [
            {
                'slotName': 'Date',
                'slotTypeName': 'AMAZON.Date',
                'valueElicitationSetting': {
                    'slotConstraint': 'Required',
                    'promptSpecification': {
                        'messageGroupsList': [
                            {
                                'message': {
                                    'plainTextMessage': {
                                        'value': 'What date would you like?'
                                    }
                                }
                            }
                        ]
                    }
                }
            },
            {
                'slotName': 'Time',
                'slotTypeName': 'AMAZON.Time',
                'valueElicitationSetting': {
                    'slotConstraint': 'Required',
                    'promptSpecification': {
                        'messageGroupsList': [
                            {
                                'message': {
                                    'plainTextMessage': {
                                        'value': 'What time works for you?'
                                    }
                                }
                            }
                        ]
                    }
                }
            },
            {
                'slotName': 'Purpose',
                'slotTypeName': 'AMAZON.AlphaNumeric',
                'valueElicitationSetting': {
                    'slotConstraint': 'Optional',
                    'promptSpecification': {
                        'messageGroupsList': [
                            {
                                'message': {
                                    'plainTextMessage': {
                                        'value': 'What is the purpose of this meeting?'
                                    }
                                }
                            }
                        ]
                    }
                }
            }
        ]
        
        try:
            self.lex_models.create_intent(
                botId=bot_id,
                botVersion='DRAFT',
                localeId='en_US',
                **intent
            )
            
            # Add slots
            for slot in slots:
                self.lex_models.create_slot(
                    botId=bot_id,
                    botVersion='DRAFT',
                    localeId='en_US',
                    intentId=intent['intentName'],
                    **slot
                )
            
            print(f"✓ Created intent: BookAppointment")
        
        except Exception as e:
            print(f"Error creating BookAppointment intent: {e}")
    
    def _create_reschedule_intent(self, bot_id):
        """Create RescheduleAppointment intent"""
        
        intent = {
            'intentName': 'RescheduleAppointment',
            'description': 'Reschedule existing appointment',
            'sampleUtterances': [
                {'utterance': 'Reschedule my appointment'},
                {'utterance': 'Move my meeting to {NewDate}'},
                {'utterance': 'Change my appointment to {NewTime}'},
            ],
            'fulfillmentCodeHook': {'enabled': True}
        }
        
        try:
            self.lex_models.create_intent(
                botId=bot_id,
                botVersion='DRAFT',
                localeId='en_US',
                **intent
            )
            print(f"✓ Created intent: RescheduleAppointment")
        except Exception as e:
            print(f"Error creating RescheduleAppointment intent: {e}")
    
    def _create_cancel_intent(self, bot_id):
        """Create CancelAppointment intent"""
        
        intent = {
            'intentName': 'CancelAppointment',
            'description': 'Cancel an appointment',
            'sampleUtterances': [
                {'utterance': 'Cancel my appointment'},
                {'utterance': 'Delete my meeting'},
                {'utterance': 'Remove the appointment for {Date}'},
            ],
            'fulfillmentCodeHook': {'enabled': True}
        }
        
        try:
            self.lex_models.create_intent(
                botId=bot_id,
                botVersion='DRAFT',
                localeId='en_US',
                **intent
            )
            print(f"✓ Created intent: CancelAppointment")
        except Exception as e:
            print(f"Error creating CancelAppointment intent: {e}")
    
    def _create_check_schedule_intent(self, bot_id):
        """Create CheckSchedule intent"""
        
        intent = {
            'intentName': 'CheckSchedule',
            'description': 'Check schedule and availability',
            'sampleUtterances': [
                {'utterance': 'What do I have scheduled'},
                {'utterance': 'Show my calendar'},
                {'utterance': 'Am I free on {Date}'},
                {'utterance': 'What meetings do I have tomorrow'},
            ],
            'fulfillmentCodeHook': {'enabled': True}
        }
        
        try:
            self.lex_models.create_intent(
                botId=bot_id,
                botVersion='DRAFT',
                localeId='en_US',
                **intent
            )
            print(f"✓ Created intent: CheckSchedule")
        except Exception as e:
            print(f"Error creating CheckSchedule intent: {e}")
    
    def _get_or_create_lex_role(self):
        """Get or create IAM role for Lex"""
        # This should return an existing IAM role ARN
        # Format: arn:aws:iam::ACCOUNT_ID:role/aws-service-role/lexv2.amazonaws.com/AWSServiceRoleForLexV2Bots
        # You need to create this role in IAM or use an existing one
        return 'arn:aws:iam::YOUR_ACCOUNT_ID:role/LexV2Role'
    
    def test_bot(self, bot_id, bot_alias_id, text, session_id='test-session'):
        """Test bot with text input"""
        
        try:
            response = self.lex_runtime.recognize_text(
                botId=bot_id,
                botAliasId=bot_alias_id,
                localeId='en_US',
                sessionId=session_id,
                text=text
            )
            
            return response
        
        except Exception as e:
            print(f"Error testing bot: {e}")
            return None

# Deployment configuration
def get_lex_bot_export_config():
    """
    Export configuration for Lex bot
    This can be used to recreate the bot
    """
    return {
        "name": "SchedulingAssistant",
        "intents": [
            {
                "name": "BookAppointment",
                "slots": ["Date", "Time", "Purpose"],
                "samples": [
                    "Book an appointment",
                    "Schedule a meeting for {Date} at {Time}",
                    "I need to book {Purpose}"
                ]
            },
            {
                "name": "RescheduleAppointment",
                "slots": ["NewDate", "NewTime"],
                "samples": [
                    "Reschedule my appointment",
                    "Move it to {NewDate}"
                ]
            },
            {
                "name": "CancelAppointment",
                "samples": [
                    "Cancel my appointment",
                    "Delete my meeting"
                ]
            },
            {
                "name": "CheckSchedule",
                "slots": ["Date"],
                "samples": [
                    "What's on my schedule",
                    "Am I free {Date}"
                ]
            }
        ]
    }

if __name__ == "__main__":
    # Create and configure bot
    manager = LexBotManager()
    
    print("\nLex Bot Configuration")
    print("="*60)
    print("\nTo create a new bot, run:")
    print("bot_id = manager.create_scheduling_bot()")
    print("\nNote: You need proper IAM permissions to create Lex bots")
    print("\nBot configuration:")
    print(json.dumps(get_lex_bot_export_config(), indent=2))