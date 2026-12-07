# EdgeMind segment 2: tool engine

Requires Python 3.10+ and the existing EdgeMind v2 tokenizer.py, chat_quantized.py,
and fpga_export/metadata.json + weights.bin. No new dependencies. Copy the contents
of this add-on into edgemind_ai_v2 (replace the empty files, not existing trained
model files). Run from that directory:

    python -m unittest discover -s tests -v
    python assistant.py --debug

Run `python assistant.py` without debug for normal answers. Type `exit` to quit.

Try: 25 times 12; multiply that by 2; temperature; in fahrenheit; humidity;
light blue; turn the led off; beep; what is a capacitor; formula; status;
hot dog; do not turn on the led. Sensor values and GPIO are explicitly simulated.

The assistant uses the integer-only forward pass and existing score rejection
policy in chat_quantized.py, plus strict deterministic argument validation.
Follow-ups use one-result memory before new classification; unsupported or failed
requests clear that memory. The calculator supports two operands and four basic
operations; Decimal arithmetic is a desktop reference, not ESP32 code. No eval.
The small JSON electronics knowledge base is a starter written from general
engineering knowledge, not extracted from the course lectures. A stored topic may
still be rejected by the model (e.g. `what is an inductor` with the supplied model).
No fan/motor, persistent buzzer, physical GPIO or live sensors are implemented.
The model and parsers have limited language coverage; tests are regression tests,
not a guarantee of general understanding. Tested against the supplied v2 checkpoint
and export, not the user's local files or physical hardware.
