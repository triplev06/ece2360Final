"""Small, explicitly supported conversation patterns and canned replies."""
import json
import re
from pathlib import Path
from arguments import clean, unwrap

DATA = json.loads((Path(__file__).resolve().parent / 'data' / 'responses.json').read_text(encoding='utf-8'))

def conversation(text):
    s = clean(text)
    for key, pattern in {
        'greeting': r'(?:hello|hi|hey)(?: there)?',
        'wellbeing': r'(?:hello |hi |hey )?how are you(?: doing)?(?: today)?',
        'name': r'(?:what is your name|who are you|your name)',
        'thanks': r'(?:thanks|thank you)(?: very much)?',
    }.items():
        if re.fullmatch(pattern, s): return DATA[key]
    return None

def help_reply(text):
    if re.fullmatch(r'(?:help(?: me| menu| options| with commands)?|show (?:help|commands)|what can you do|commands|options|i need help)', unwrap(text)):
        return DATA['help']
    return None
