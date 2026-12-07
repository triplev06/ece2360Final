"""EdgeMind: quantized neural routing plus deterministic tools."""
import argparse
import re
from decimal import Decimal
from chat_quantized import QuantizedAssistant
from arguments import preflight, clean, unwrap, NUM, COLOR
from tokenizer import NEG_RE
from context import Context
from responses import conversation, help_reply
from tools.calculator import calculate, equation, format_number
from tools.sensors import SimulatedSensors, sensor_topic, display_reading
from tools.hardware import SimulatedHardware
from tools.knowledge import Knowledge
from tools.diagnostics import status

UNKNOWN = 'I do not know how to answer that. Try help.'
CLARIFY = 'Please clarify your request. No action taken.'

class EdgeMind:
    def __init__(self, model=None):
        self.model = model if model is not None else QuantizedAssistant()
        self.context = Context()
        self.sensors = SimulatedSensors()
        self.hardware = SimulatedHardware()
        self.knowledge = Knowledge()

    def math(self, args):
        op, a, b = (args[k] for k in ('operation', 'a', 'b'))
        result = calculate(op, a, b)
        self.context.remember('calculator', value=result)
        return equation(op, a, b, result)

    def control(self, args):
        reply = self.hardware.execute(args)
        if 'No action taken' not in reply:
            device = 'led' if args['device'] in ('led', 'light') else args['device']
            self.context.remember('control', device)
        return reply

    def followup(self, text):
        s = unwrap(text)
        c = self.context
        active = c.active
        if NEG_RE.search(s):
            return None

        # A bare pronoun refers to the active subject, not a stale value.
        # Explicit references to a named domain may retrieve its last result.
        if s in ('in fahrenheit', 'what is that in fahrenheit', 'what is it in fahrenheit', 'fahrenheit',
                 'convert it to fahrenheit', 'convert that to fahrenheit'):
            if active is None or active.kind != 'sensor' or active.topic != 'temperature':
                return 'Which temperature? Ask for the temperature first.'
            return f'{active.value * 9 / 5 + 32:g} F (from simulated reading).'
        if s in ('convert the earlier temperature to fahrenheit', 'earlier temperature in fahrenheit',
                 'temperature in fahrenheit', 'convert the temperature to fahrenheit'):
            subject = c.recall('sensor', 'temperature')
            if subject is None:
                return 'Ask for the temperature first.'
            c.focus(subject)
            return f'{subject.value * 9 / 5 + 32:g} F (from simulated reading).'

        if s in ('explain more', 'tell me more', 'what is its formula', "what's its formula", 'formula', 'what is the formula'):
            if active is None or active.kind != 'knowledge':
                return 'Which electronics topic?'
            return self.knowledge.answer(active.topic, 'formula' if 'formula' in s else 'long')

        # Explicit math references work across topic changes. Only the latest
        # successful calculation is retained; older numbered results are not.
        explicit = r'(?:the (?:math|calculation|result)(?: we had)? earlier|(?:the |our )?(?:last|previous|earlier) (?:math|calculation|result)|the math we had earlier)'
        target = fr'(it|that|{explicit})'
        m = re.fullmatch(fr'(multiply|divide) {target} by ({NUM})', s)
        if m:
            op, ref, operand = m.groups()
        else:
            m = re.fullmatch(fr'(add|subtract) ({NUM}) (to|from) {target}', s)
            if m:
                op, operand, join, ref = m.groups()
                if join != ('to' if op == 'add' else 'from'):
                    return CLARIFY
            else:
                m = re.fullmatch(fr'(?:take|use) ({explicit}) and (multiply|divide) by ({NUM})', s)
                if m:
                    ref, op, operand = m.groups()
                else:
                    m = re.fullmatch(fr'(?:take|use) ({explicit}) and (add|subtract) ({NUM})', s)
                    if m:
                        ref, op, operand = m.groups()
        if m:
            subject = active if ref in ('it', 'that') else c.recall('calculator')
            if subject is None or subject.kind != 'calculator':
                return 'Which number? Say the number or refer to the last calculation.'
            if len(operand) > 16:
                return CLARIFY
            return self.math({'operation': op, 'a': format_number(subject.value), 'b': operand})

        # Only an active LED can resolve a pronoun into a device command.
        # Use the same hardware validator as explicit commands.
        m = re.fullmatch(fr'(?:now )?(?:make|set|change) (?:it|that)(?: to)? ({COLOR})', s)
        power = re.fullmatch(r'(?:now )?(?:turn|switch) (?:it|that) (on|off)', s)
        if m or power:
            if active is None or active.kind != 'control' or active.topic != 'led':
                return 'Which device? Name the LED explicitly. No action taken.'
            expanded = f'led {m[1]}' if m else f'turn the led {power[1]}'
            intent, args = preflight(expanded, 'control')
            return self.control(args) if intent == 'control' else CLARIFY
        return None

    def respond(self, text, debug=False):
        if not text.strip() or len(text) > 256:
            return 'Enter a question of 1 to 256 characters.'
        try:
            follow = self.followup(text)
            if follow is not None:
                if debug: print('[Context follow-up; no new neural inference]')
                return follow
            r = self.model.predict(text)
            intent, args = preflight(text, r['intent'])
            if debug:
                print(f"[NN={r['intent']} raw={r['raw']} score={r['score']:.1%} tool={intent} args={args}]")
            if intent == 'calculator_error': return 'Cannot divide by zero.'
            if intent in ('clarify', 'blocked_or_clarify'): return CLARIFY
            if intent == 'calculator': return self.math(args)
            if intent == 'control': return self.control(args)
            if intent == 'sensor':
                topic = sensor_topic(text)
                if topic is None: return UNKNOWN
                value, unit = self.sensors.read(topic)
                self.context.remember('sensor', topic, value, unit)
                return display_reading(topic, value, unit)
            if intent == 'knowledge':
                topic = self.knowledge.find(text)
                if topic is None: return 'I do not have that topic stored.'
                self.context.remember('knowledge', topic)
                return self.knowledge.answer(topic)
            if intent in ('conversation', 'help'):
                reply = conversation(text) if intent == 'conversation' else help_reply(text)
                if reply:
                    self.context.remember(intent)
                return reply or UNKNOWN
            if intent == 'diagnostics':
                if re.fullmatch(r'(?:(?:show|check|get) )?(?:system )?(?:status|diagnostics)|is the system online|are you online|system online|online status', clean(text)):
                    self.context.remember('diagnostics')
                    return status(self.hardware)
            return UNKNOWN
        except (ValueError, ArithmeticError) as error:
            return str(error)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--debug', action='store_true')
    args = parser.parse_args()
    bot = EdgeMind()
    print('EdgeMind | INT8 CPU inference | simulated sensors and GPIO | exit to quit')
    while True:
        try: text = input('\nYou: ')
        except (EOFError, KeyboardInterrupt): break
        if text.strip().lower() == 'exit': break
        print('EdgeMind:', bot.respond(text, args.debug))

if __name__ == '__main__': main()
