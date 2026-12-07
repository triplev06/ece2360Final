import unittest
from assistant import EdgeMind

class ContextTests(unittest.TestCase):
    def setUp(self):
        self.bot = EdgeMind()

    def test_interleaved_subjects(self):
        b = self.bot
        self.assertEqual(b.respond('what is 25 times 2'), '25 x 2 = 50')
        self.assertEqual(b.respond('multiply it by 100'), '50 x 100 = 5000')
        self.assertIn('24 C', b.respond('what is the temperature?'))
        self.assertIn('Which number?', b.respond('multiply it by 2'))
        self.assertIn('75.2 F', b.respond('in fahrenheit'))
        self.assertEqual(b.respond('take the math we had earlier and divide by 100'), '5000 / 100 = 50')
        self.assertEqual(b.respond('multiply that by 2'), '50 x 2 = 100')
        self.assertIn('Which temperature?', b.respond('in fahrenheit'))
        self.assertIn('75.2 F', b.respond('convert the earlier temperature to fahrenheit'))

    def test_failed_turn_preserves_subject(self):
        b = self.bot
        b.respond('temperature')
        self.assertIn('do not know', b.respond('in farenheit?'))
        self.assertIn('75.2 F', b.respond('in fahrenheit'))
        b.respond('what is a capacitor')
        b.respond('')
        self.assertIn('Q = C * V', b.respond('formula'))
        b.respond('25 times 12')
        self.assertEqual(b.respond('divide it by 0'), 'Cannot divide by zero.')
        self.assertEqual(b.respond('multiply it by 2'), '300 x 2 = 600')

    def test_arithmetic_aliases(self):
        b = self.bot
        self.assertEqual(b.respond('what is 25 x 12'), '25 x 12 = 300')
        self.assertEqual(b.respond('multiply it by 100'), '300 x 100 = 30000')
        self.assertEqual(b.respond('subtract 5 from it'), '30000 - 5 = 29995')
        self.assertEqual(b.respond('add 5 to that'), '29995 + 5 = 30000')
        self.assertIn('No action taken', b.respond('subtract 5 to that'))

    def test_device_focus(self):
        b = self.bot
        self.assertIn('Which device?', b.respond('turn it on'))
        b.respond('light blue')
        self.assertIn('red', b.respond('now make it red'))
        b.respond('do not turn it off')
        self.assertTrue(b.hardware.led_on)
        b.respond('temperature')
        self.assertIn('Which device?', b.respond('turn it off'))
        self.assertTrue(b.hardware.led_on)
        b.respond('light blue')
        self.assertIn('LED off', b.respond('turn it off'))
        self.assertFalse(b.hardware.led_on)

    def test_no_memory(self):
        b = self.bot
        self.assertIn('Which number?', b.respond('multiply it by 2'))
        self.assertIn('Which number?', b.respond('divide the last result by 2'))
        self.assertIn('Which electronics topic?', b.respond('formula'))
        self.assertIn('Which temperature?', b.respond('in fahrenheit'))

    def test_successful_topic_switch(self):
        b = self.bot
        b.respond('25 times 12')
        b.respond('what is a capacitor')
        self.assertIn('Which number?', b.respond('multiply it by 2'))
        self.assertIn('Q = C * V', b.respond('formula'))
        b.respond('hello')
        self.assertIn('Which electronics topic?', b.respond('formula'))
        self.assertEqual(b.respond('divide the last calculation by 2'), '300 / 2 = 150')

if __name__ == '__main__': unittest.main()
