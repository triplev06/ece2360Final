"""Replace this simulated backend with DHT11 and ADC readings on ESP32."""
import re
from arguments import unwrap

PATTERNS = {
    'temperature': r'(?:(?:what is|read|show|check|get) (?:the )?)?(?:(?:room|ambient|current) )?(?:temperature|temp)(?: (?:in here|in the room|right now))?|how (?:hot|warm|cold) is it(?: in here)?|is it (?:hot|warm|cold)',
    'humidity': r'(?:(?:what is|read|show|check|get|what about) (?:the )?)?(?:(?:room|relative|current) )?(?:humidity)(?: in here)?|is it humid|how humid is it',
    'brightness': r'(?:(?:what is|read|show|check|get) (?:the )?)?(?:light level|brightness|ambient light)|how bright is (?:it|the room|the light)|is (?:it|the room) dark',
}

def sensor_topic(text):
    s = unwrap(text)
    return next((name for name, pattern in PATTERNS.items() if re.fullmatch(pattern, s)), None)

class SimulatedSensors:
    def read(self, topic):
        return {'temperature': (24.0, 'C'), 'humidity': (56.0, '%'), 'brightness': (65.0, '% relative')}[topic]

def display_reading(topic, value, unit):
    return f'{topic.capitalize()}: {value:g} {unit} (simulated).'
