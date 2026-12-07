"""Exact local topic retrieval, no generated facts."""
import json
import re
from pathlib import Path
from arguments import unwrap

class Knowledge:
    def __init__(self):
        self.entries = json.loads((Path(__file__).resolve().parent.parent / 'data' / 'knowledge.json').read_text(encoding='utf-8'))
        self.aliases = {alias: key for key, entry in self.entries.items() for alias in [key, *entry.get('aliases', [])]}

    def find(self, text):
        s = unwrap(text)
        s = re.sub(r'^(?:what (?:is|are)|explain|define|tell me about|how (?:does|do)|what does) ', '', s)
        s = re.sub(r'^(?:a|an|the) ', '', s)
        s = re.sub(r' (?:work|do|mean)$', '', s)
        return self.aliases.get(s)

    def answer(self, topic, field='short'):
        return self.entries[topic].get(field, 'I do not have that detail stored.')
