"""Bounded, typed session memory; no transcript or extra model required."""
from dataclasses import dataclass, field
from decimal import Decimal

@dataclass(frozen=True)
class Subject:
    kind: str
    topic: str = ''
    value: Decimal | float | None = None
    unit: str = ''

@dataclass
class Context:
    active: Subject | None = None
    last_by_kind: dict[str, Subject] = field(default_factory=dict)
    last_sensor: dict[str, Subject] = field(default_factory=dict)

    def remember(self, kind, topic='', value=None, unit=''):
        subject = Subject(kind, topic, value, unit)
        self.active = subject
        if kind in ('calculator', 'sensor', 'knowledge', 'control'):
            self.last_by_kind[kind] = subject
        if kind == 'sensor' and topic in ('temperature', 'humidity', 'brightness'):
            self.last_sensor[topic] = subject
        return subject

    def recall(self, kind, topic=None):
        if kind == 'sensor' and topic is not None:
            return self.last_sensor.get(topic)
        return self.last_by_kind.get(kind)

    def focus(self, subject):
        self.active = subject

    def clear(self):
        self.active = None
        self.last_by_kind.clear()
        self.last_sensor.clear()
