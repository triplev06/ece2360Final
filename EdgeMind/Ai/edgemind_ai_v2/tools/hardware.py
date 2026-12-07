"""In-memory GPIO simulation. No actual hardware commands are issued."""
class SimulatedHardware:
    def __init__(self):
        self.led_on = False
        self.color = 'white'
        self.buzzer_on = False
        self.beep_count = 0

    def execute(self, args):
        device = args['device']
        if device in ('led', 'light'):
            if 'color' in args:
                if args['color'] not in ('red', 'green', 'blue', 'white'):
                    raise ValueError('Unsupported color.')
                self.color = args['color']
                self.led_on = True
                return f'LED set to {self.color} (simulated).'
            if args.get('state') in ('on', 'off'):
                self.led_on = args['state'] == 'on'
                return f'LED {args["state"]} (simulated).'
        if device == 'buzzer' and args.get('action') == 'beep':
            self.beep_count += 1
            return 'Beep! (simulated).'
        # No persistent buzzer or motor control in the first version.
        return 'That device or action is not supported. No action taken.'
