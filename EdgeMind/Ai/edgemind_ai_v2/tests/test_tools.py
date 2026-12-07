import unittest
from decimal import Decimal
from assistant import EdgeMind
from arguments import math_args, preflight
from tools.calculator import calculate

class ToolTests(unittest.TestCase):
    def setUp(self): self.bot = EdgeMind()
    def test_math(self):
        self.assertEqual(calculate('subtract', '20', '5'), Decimal('15'))
        self.assertEqual(math_args('subtract 5 from 20')['a'], '20')
        self.assertEqual(self.bot.respond('25 times 12'), '25 x 12 = 300')
        self.assertEqual(self.bot.respond('multiply that by 2'), '300 x 2 = 600')
        self.assertEqual(self.bot.respond('subtract 5 from that'), '600 - 5 = 595')
        self.assertEqual(self.bot.respond('divide 8 by 0'), 'Cannot divide by zero.')
    def test_sensor(self):
        self.assertIn('24 C (simulated)', self.bot.respond('temperature'))
        self.assertIn('75.2 F', self.bot.respond('in fahrenheit'))
        self.assertIn('56 % (simulated)', self.bot.respond('humidity'))
        self.assertIn('65 % relative', self.bot.respond('light level'))
    def test_hardware(self):
        self.assertIn('blue', self.bot.respond('light blue'))
        self.assertTrue(self.bot.hardware.led_on)
        self.assertIn('No action taken', self.bot.respond('do not turn on the led'))
        self.assertEqual(self.bot.hardware.color, 'blue')
        self.assertIn('No action taken', self.bot.respond('turn the fan on then off'))
        self.assertIn('off', self.bot.respond('turn the led off'))
        self.assertFalse(self.bot.hardware.led_on)
        self.assertIn('Beep', self.bot.respond('beep'))
        self.assertEqual(self.bot.hardware.beep_count, 1)
    def test_knowledge(self):
        self.assertIn('electric field', self.bot.respond('what is a capacitor'))
        self.assertIn('Q = C * V', self.bot.respond('formula'))
        self.assertIn('duty cycle', self.bot.respond('explain pwm'))
    def test_other(self):
        self.assertIn('EdgeMind', self.bot.respond('what is your name'))
        self.assertIn('arithmetic', self.bot.respond('what can you do'))
        self.assertIn('FPGA not connected', self.bot.respond('status'))
    def test_rejections(self):
        for q in ['hot dog', 'how do you grow tomatoes', 'what happened in 1999', 'write a poem']:
            with self.subTest(q=q): self.assertIn('do not know', self.bot.respond(q))
        self.assertEqual(preflight('turn the fan on then off', 'control')[0], 'clarify')
        self.assertEqual(preflight('do not turn on the led', 'control')[0], 'blocked_or_clarify')
        self.bot.respond('temperature')
        self.bot.respond('hot dog')
        # Rejected questions no longer erase the last successful subject.
        self.assertIn('75.2', self.bot.respond('in fahrenheit'))

if __name__ == '__main__': unittest.main()
