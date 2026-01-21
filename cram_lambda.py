import json
import datetime
import time
import os
import dateutil.parser
import logging

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)

# constants
SLOT_PROMPTS = {
    'employeeId': {
        'slotElicitationStyle': 'SpellByWord',
        'prompts': [
            'I wasn\'t able to find that Employee ID. Can you try again?',
            'That doesn\'t seem to be an Employee ID that we have on file. Your Employee ID should be in ISSAIC or paystub. Please try one more time.',
            'Sorry, I was not able to understand your Employee ID. Maximum tries exceeded. Please hold'
        ]
    }
}

# --- Helpers that build all of the responses ---


def elicit_slot(session_attributes, active_contexts, intent, slot_to_elicit, message):
    elicitSlotResp =  {
        'sessionState': {
            # 'activeContexts':[{
            #     'name': 'get_employee_id',
            #     'contextAttributes': active_contexts,
            #     'timeToLive': {
            #         'timeToLiveInSeconds': 120,
            #         'turnsToLive': 1
            #     }
            # }],
            'sessionAttributes': session_attributes,
            'dialogAction': {
                'type': 'ElicitSlot',
                'slotToElicit': slot_to_elicit
            },
            #'intent': intent['session_state']['intent'],
            'intent': intent,
        },
        'messages': [{'contentType': 'PlainText', 'content': message}]
    }
    print(f'elicitSlotResponse: ',json.dumps(elicitSlotResp) )
    return elicitSlotResp

def buildSlotObject(slotValue):
    retObj = {'shape': 'Scalar', 
              'value': {'originalValue': slotValue, 
                        'resolvedValues': [slotValue], 
                        'interpretedValue': slotValue
                       }
             }
    print(f'slot-retObj:', json.dumps(retObj))
    return retObj

def elicit_slot_with_retries(intent, activeContexts, sessionAttributes, slotToElicit, msg):
    print(f'elicit_slot_with_retries-intent: ', intent)
    print(f'elicit_slot_with_retries-sessAttribs: ', sessionAttributes)
    print(f'elicit_slot_with_retries-slotToElicit: ', slotToElicit)
    print(f'elicit_slot_with_retries-msg: ', msg)
    # Elicit for a slot with a defined sequence of prompts.
    slot_rule = SLOT_PROMPTS.get(slotToElicit, None)
    response_message = None
    if not slot_rule:
        return elicit_slot(sessionAttributes, activeContexts, intent, slotToElicit, response_message)

    slotElicitationStyle = slot_rule.get('slotElicitationStyle', 'Default')
    prompts = slot_rule.get('prompts', None)
    
    if not prompts:
        return elicit_slot(sessionAttributes, activeContexts, intent, slotToElicit, response_message)
     
    #slots = intent['session_state']['intent']['slots'] 
    slots = intent['slots'] 
    #slot-tries:  {'shape': 'Scalar', 'value': {'originalValue': '0', 'resolvedValues': ['0'], 'interpretedValue': '0'}}
    otries = slots.get('empIdRetryCounter')
    print(f'slot-tries: ', otries['value']['interpretedValue'])
    tries = otries['value']['interpretedValue']
    oauthStatus = slots.get('authStatus')
    authStatus =  oauthStatus['value']['interpretedValue']
    #tries = sessionAttributes.get(slotToElicit+'_retries', None)
    
    #slot-tries:  {'shape': 'Scalar', 'value': {'originalValue': '0', 'resolvedValues': ['0'], 'interpretedValue': '0'}}
    print(f'slot-authStatus', authStatus)
    
    if not tries:
        tries = 0
    
    num_tries = int(tries)
    num_prompts = len(prompts)
    print(f'num_tries: ', num_tries)
    # give up with final message
    if (num_tries+1) >= num_prompts:
        #message = prompts[num_prompts-1]
        response_message = prompts[num_tries]
        #response_message = format_message_array(message, 'PlainText')
        #response_message = = 'Too many attempts to obtain the employee I D'
        #del sessionAttributes[slotToElicit+'_retries']
        intent['state'] = 'Failed'
        #intent['session_state']['intent']['slots']['authStatus'] = buildSlotObject('No')
        #intent['session_state']['intent']['slots']['empIdRetryCounter'] = buildSlotObject(str(num_tries+1))
        #intent['session_state']['intent']['state'] = 'Fulfilled'
        intent['slots']['authStatus'] = buildSlotObject('No')
        intent['slots']['empIdRetryCounter'] = buildSlotObject(str(num_tries+1))
        intent['state'] = 'Fulfilled'
        #return close(sessionAttributes, activeContexts,'Failed', intent, response_message)
        return close(sessionAttributes, activeContexts,'Fulfilled', intent, response_message)
    else:
        #sessionAttributes[slotToElicit+'_retries'] = str(num_tries+1)
        #intent['session_state']['intent']['slots']['empIdRetryCounter'] = buildSlotObject(str(num_tries+1))
        #intent['session_state']['intent']['slots']['authStatus'] = buildSlotObject('No')
        intent['slots']['empIdRetryCounter'] = buildSlotObject(str(num_tries+1))
        intent['slots']['authStatus'] = buildSlotObject('No')
        response_message = prompts[num_tries]
        # TODO: Message for this is defined in playPrompt. set message in session attrib: lexPromt and use in playPrompt
        #response_message = 'Your employeeId did not match the one found in your profile. Please re-enter your employeeId'
        return elicit_slot(sessionAttributes, activeContexts, intent, slotToElicit, response_message)


def elicit_intent(intent, activeContexts, sessionAttributes, message, requestAttributes):
    response = \
    {
        'messages': message,
        'requestAttributes': requestAttributes,
        'sessionState': {
            #'activeContexts': activeContexts,
            #'intent': intent['session_state']['intent'],
            'intent': intent,
            'sessionAttributes': sessionAttributes,
            'dialogAction': {
                'type': 'ElicitIntent'
            }
        }
    }
    logger.debug(' <<lambda_function>> elicit_intent response = ' + json.dumps(response))
    return response


def confirm_intent(active_contexts, session_attributes, intent, message):
    return {
        'sessionState': {
            # 'activeContexts': [active_contexts],
            'sessionAttributes': session_attributes,
            'dialogAction': {
                'type': 'ConfirmIntent'
            },
            #'intent': intent['session_state']['intent']
            'intent': intent
        }
    }


def close(session_attributes, active_contexts, fulfillment_state, intent, message):
    response = {
        'sessionState': {
            # 'activeContexts':[{
            #     'name': 'intentContext',
            #     'contextAttributes': active_contexts,
            #     'timeToLive': {
            #         'timeToLiveInSeconds': 600,
            #         'turnsToLive': 1
            #     }
            # }],
            'sessionAttributes': session_attributes,
            'dialogAction': {
                'type': 'Close',
                'fulfillmentState': "Fulfilled"
            },
            #'intent': intent['session_state']['intent']
            'intent': intent
        },
        'messages': [{'contentType': 'PlainText', 'content': message}]
    }
    print(f'close-Response: ',json.dumps(response) )
    return response


def delegate(session_attributes, active_contexts, intent, message):
    response = {
        'sessionState': {
            # 'activeContexts':[{
            #     'name': 'intentContext',
            #     'contextAttributes': active_contexts,
            #     'timeToLive': {
            #         'timeToLiveInSeconds': 600,
            #         'turnsToLive': 1
            #     }
            # }],
            'sessionAttributes': session_attributes,
            'dialogAction': {
                'type': 'Delegate',
            },
            'intent': intent
        },
        'messages': [{'contentType': 'PlainText', 'content': message}]
    }
    print(f'delegate-Response: ',json.dumps(response) )
    return response

def initial_message(intent_name):
    response = {
            'sessionState': {
                'dialogAction': {
                    'type': 'ElicitSlot',
                    'slotToElicit': 'employeeId' if intent_name=='challengeResponse' else ''
                },
                'intent': {
                    'confirmationState': 'None',
                    'name': intent_name,
                    'state': 'InProgress'
                }
            }
    }
    print(f'initial_message Response: ', json.dumps(response) )
    return response

# --- Helper Functions ---


def safe_int(n):
    """
    Safely convert n value to int.
    """
    if n is not None:
        return int(n)
    return n


def try_ex(value):
    """
    Call passed in function in try block. If KeyError is encountered return None.
    This function is intended to be used to safely access dictionary of the Slots section in the payloads.
    Note that this function would have negative impact on performance.
    """

    if value is not None:
        return value['value']['interpretedValue']
    else:
        return None


#--- Functions that control the bot's behavior ---
def build_validation_result(isvalid, violated_slot, message_content):
    return {
        'isValid': isvalid,
        'violatedSlot': violated_slot,
        'message': message_content
        #'message': {'contentType': 'PlainText', 'content': message_content}
    }


"""
"sessionState": {
        "sessionAttributes": {
            "ConnectEmployeeID": "234567",
            "employeeId": ""
        },
        "intent": {
            "confirmationState": "None",
            "name": "challengeResponse",
            "slots": {
                "ConnectEmployeeID": null,
                "employeeId": {
                    "shape": "Scalar",
                    "value": {
                        "originalValue": "six two zero two one one",
                        "resolvedValues": [
                            "620211"
                        ],
                        "interpretedValue": "620211"
                    }
                }
            },
            "state": "ReadyForFulfillment"
        },
        "originatingRequestId": "c4e02e21-b59b-4038-b3d4-4800f53e8812"
    }
"""

def isMatching(lexEmpId, connectEmpId):
    return lexEmpId == connectEmpId


def validate_employeeId(slots, connectEmpId):
    empId = try_ex(slots['employeeId'])
    #TODO get contact attributes and compare with given empId.
    print(f'to compare empid from lex: ', empId)
    print(f' from connect: ', connectEmpId)
    profileEmpId = connectEmpId
    if empId is not None and connectEmpId is not None and not isMatching(empId,connectEmpId):
        return build_validation_result(
            False,
            'employeeId',
            'We currently do not support {} as a valid employee I D.  Can you re-enter your employee I D?'.format(empId)
        )   
    return {'isValid': True}

def challengeResponse(intent_request):
    """
    Performs dialog management and fulfillment for CRAM.
    Beyond fulfillment, the implementation for this intent demonstrates the following:
    1) Use of elicitSlot in slot validation and re-prompting
    2) Use of sessionAttributes to pass information that can be used to guide conversation
    """

    intent = intent_request['sessionState']['intent']
    
    session_attributes = {}
    session_attributes['sessionId'] = intent_request['sessionId']
    session_attributes['ConnectEmployeeID'] = None
    try:
        print(f'trying to access session attribute from connect:',intent_request['sessionState']['sessionAttributes']['ConnectEmployeeID'])
        session_attributes['ConnectEmployeeID'] = intent_request['sessionState']['sessionAttributes']['ConnectEmployeeID']
        print(f'Value obtained from session attrib: ', session_attributes['ConnectEmployeeID'])
    except Exception as error:
        print(f'An error occurred:', type(error).__name__, '–', error)
        session_attributes['ConnectEmployeeID'] = intent_request['sessionState']['intent']['slots']['ConnectEmployeeID']['value']['interpretedValue']
        print(f'Value obtained from slot: ', session_attributes['ConnectEmployeeID'])
     
    #session_attributes['employeeId_retries'] = intent_request.get('employeeId_retries', None)
    #session_attributes['last_employeeId_mentioned'] = intent_request.get('last_employeeId_mentioned', None)
    
    active_contexts = {}
    
    confirmation_status = intent_request['sessionState']['intent']['confirmationState']
    print(f'confirmation_status: ', confirmation_status)
    # Validate any slots which have been specified.  If any are invalid, re-elicit for their value
    try:
        validation_result = validate_employeeId(intent_request['sessionState']['intent']['slots'], intent_request['sessionState']['sessionAttributes']['ConnectEmployeeID'])
    except: 
        validation_result = validate_employeeId(intent_request['sessionState']['intent']['slots'], session_attributes['ConnectEmployeeID'])
        
        
    if not validation_result['isValid']:
        slots = intent_request['sessionState']['intent']['slots']
        slots[validation_result['violatedSlot']] = None
        slots['empIdRetryCounter'] = slots.get('empIdRetryCounter', 0)
        slots['authStatus'] = slots.get('authStatus', 'No')
        print(f' Returning elicit_slot()')
        """
        "intent": {
            "name": "challengeResponse",
            "slots": {
                "ConnectEmployeeID": null,
                "employeeId": {
                    "shape": "Scalar",
                    "value": {
                        "originalValue": "six two zero two one one",
                        "resolvedValues": [
                            "620211"
                        ],
                        "interpretedValue": "620211"
                    }
                }
            },
            "state": "ReadyForFulfillment",
            "confirmationState": "None"
        }
        """
        elicit_intent = {}
        # elicit_intent['session_state'] = {}
        # elicit_intent['session_state']['intent'] = {}
        # elicit_intent['session_state']['intent'] = intent_request['sessionState']['intent']
        # elicit_intent['session_state']['intent']['state'] = 'InProgress'
        # elicit_intent['session_state']['intent']['slots'] = slots
        # elicit_intent.pop('state', None)
        elicit_intent = intent_request['sessionState']['intent']
        elicit_intent['state'] = 'InProgress'
        elicit_intent['slots'] = slots
        #intent['session_state']['intent']['slots'] =  slots
        #intent['state'] = 'InProgress'
        #intent.pop('state', None)
        return elicit_slot_with_retries(elicit_intent, active_contexts, session_attributes, validation_result['violatedSlot'], validation_result['message'])
        #return elicit_slot_with_retries(intent, active_contexts, session_attributes, validation_result['violatedSlot'], validation_result['message'])

        # return elicit_slot(
        #     session_attributes,
        #     active_contexts,
        #     #intent_request['sessionState']['intent'],
        #     elicit_intent,
        #     validation_result['violatedSlot'],
        #     validation_result['message']
        # )

    # Otherwise, let native DM rules determine how to elicit for slots and prompt for confirmation.  Pass empId
    # back in sessionAttributes once it can be calculated; otherwise clear any setting from sessionAttributes.
    else:
        empId = try_ex(intent_request['sessionState']['intent']['slots']['employeeId'])
        print(f' Passed validation. call next function in line. confirmation_status: ', confirmation_status)
        if empId:
            # Load confirmation history
            active_contexts['employeeId'] = empId
            # The employeeId has yet to be confirmed.
            session_attributes['currentempId'] = empId
        
            if confirmation_status == 'None':
                print(f' Passed validation. confirmation_status=None. calling delegate() method.')
                #return delegate(session_attributes, active_contexts, intent, 'Confirmed Employee I D')
                intent['slots']['authStatus'] = buildSlotObject('Yes')
                intent['state']="Fulfilled"
                return close(session_attributes, active_contexts, 'Fulfilled', intent,
                    'Thanks, Your given employee I D matches your profile.')
                #return close(session_attributes, active_contexts, 'Fulfilled', intent,
                #    'Thanks, Your given employeeId matches your profile.'
                #)
            elif confirmation_status == 'Confirmed':
                print(f' Passed validation. confirmation_status=Confirmed. call close()')
                logger.debug('CRAM with empId={}'.format(empId))
                intent['confirmationState']="Confirmed"
                intent['state']="Fulfilled"
                intent['slots']['authStatus'] = buildSlotObject('Yes')
                return close(session_attributes, active_contexts, 'Fulfilled', intent,
                    'Thanks, Your given employee I D matches your profile.'
                )
                
# --- Intents ---

def dispatch(intent_request):
    """
    Called when the user specifies an intent for this bot.
    """
    logger.debug(intent_request)
    
    
    slots = intent_request['sessionState']['intent']['slots']
    
    empId = slots['employeeId'] if 'employeeId' in slots else None
    
    intent_name = intent_request['sessionState']['intent']['name']
    
    print(f'intentName: ', intent_name)
    print(f'employeeId: ', empId)
    #Ignoring initial invocation, which happens after the first interaction of the end user with the intents in the testing interface
    if not isinstance(empId, type(None)):
        logger.debug('dispatch sessionId={}, intentName={}'.format(intent_request['sessionId'], intent_request['sessionState']['intent']['name']))


        # Dispatch to your bot's intent handlers
        if intent_name == 'challengeResponse':
            return challengeResponse(intent_request)
        raise Exception('Intent with name ' + intent_name + ' not supported') 
        intent['slots'] = slots
        logger.debug('Confirm with context values')       
        return confirm_intent(active_contexts, session_attributes, intent, message)
    logger.debug('Conversation initiated')  
    return initial_message(intent_name)


#====Main Handler function -----#
def lambda_handler(event, context):
    """
    Route the incoming request based on intent.
    The JSON body of the request is provided in the event slot.
    """
    os.environ['TZ'] = 'America/New_York'
    time.tzset()
    print(f'event: {json.dumps(event)}')
    
    # get the employeeId from the event
    slots = event['sessionState']['intent']['slots']
    current_intent = event['sessionState']['intent']['name'] 
    print(f'current_intenet', current_intent);
    lex_ai_question = event['inputTranscript']
    
    
    # By default, treat the user request as coming from the America/New_York time zone.
   
    #logger.debug('event.bot.name={}'.format(event['bot']['name']))
    return dispatch(event)
    
