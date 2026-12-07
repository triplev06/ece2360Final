# EdgeMind context patch

Extract these files directly into your existing edgemind_ai_v2 folder, preserving the tests subfolder. Back up any local edits to assistant.py, arguments.py, context.py and tests/test_tools.py before replacing them.

No changes to the tokenizer, checkpoint, quantization script, FPGA export, or tools are required. No dependencies to install.

Run:

    python -m unittest discover -s tests -v
    python chat_quantized.py --verify
    python assistant.py --debug

Context policy: keep the most recent successful subject as the active reference. Store the latest calculation, latest knowledge topic, latest device and last reading for each supported sensor. Explicit references to an earlier calculation can recall it across topic changes; bare pronouns must match the active subject and requested operation. Failed and blank requests preserve memory. A successful help, conversation or diagnostic request changes the active subject. Memory is session-only and bounded, not full chat history. Only a small set of follow-up patterns is recognized; spelling correction is intentionally not included. GPIO is still simulated. Ambiguous device commands request explicit clarification rather than choosing an inactive device. The math parser also accepts x and multiplication sign when the neural model routes the input to calculator.

Verified against the original distributed v2 checkpoint and regenerated integer export: 12/12 unit/integration test methods passed, 228/228 exact verification vectors, 92/96 regression questions correct. The prior test expecting rejected requests to erase context was updated to reflect the intended new policy.
