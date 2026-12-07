
import re
import torch
import json
from torch import nn
from pathlib import Path

torch.manual_seed(42)
torch.set_num_threads(1)

# 1. Fixed 64-word vocabulary

VOCAB = """
temperature temp hot warm cold humidity humid online
light bright dark room sensor level reading num
calculate math plus add minus subtract times multiply
divide sum + - * / how you
led red green blue white color on off
turn set buzzer beep fan enable disable doing
explain define capacitor resistor voltage current pwm adc
hello hi hey thanks name status diagnostics help
""".split()

assert len(VOCAB) == 64

# 2. Initial training dataset



DATA = json.loads(
    Path(__file__)
    .with_name("dataset.json")
    .read_text(encoding="utf-8")
)

LABELS = list(DATA.keys())



# 3. Convert text into 64 binary features

def encode(text):
    tokens = re.findall(
        r"[a-z]+|\d+(?:\.\d+)?|[+*/-]",
        text.lower()
    )

    # Represent all numbers as the "num" feature
    tokens = {
        "num" if t[0].isdigit() else t
        for t in tokens
    }

    return torch.tensor([
        float(word in tokens)
        for word in VOCAB
    ])


# 4. Prepare training tensors

X = torch.stack([
    encode(question)
    for questions in DATA.values()
    for question in questions
])

y = torch.tensor([
    index
    for index, questions in enumerate(DATA.values())
    for question in questions
])


# 5. Define the neural network

model = nn.Sequential(
    nn.Linear(64, 16),
    nn.ReLU(),
    nn.Linear(16, 8)
)

optimizer = torch.optim.Adam(
    model.parameters(),
    lr=0.01
)

loss_fn = nn.CrossEntropyLoss()


# 6. Train the model

for epoch in range(300):
    optimizer.zero_grad()

    predictions = model(X)
    loss = loss_fn(predictions, y)

    loss.backward()
    optimizer.step()

    if epoch % 50 == 0:
        print(
            f"Epoch {epoch}: "
            f"Loss = {loss.item():.4f}"
        )

model.eval()


# 7. Save the trained model

torch.save({
    "state_dict": model.state_dict(),
    "vocabulary": VOCAB,
    "labels": LABELS
}, "edgemind.pt")

print("\nTraining complete!")
print("Model saved as edgemind.pt")


# 8. Interactive inference

@torch.inference_mode()
def predict(text):
    features = encode(text)

    if not features.any():
        return "unknown", None

    scores = model(features).softmax(dim=0)

    index = scores.argmax().item()

    return LABELS[index], scores[index].item()


while True:
    question = input("\nYou: ")

    if question.lower() == "exit":
        break

    intent, score = predict(question)

    print("Intent:", intent)

    if score is not None:
        print(f"Model score: {score * 100:.2f}%")
