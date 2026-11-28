# =====================================================================
# Lab15 - Multi-Class Classification in PyTorch: Handwritten Digits
# =====================================================================
# Diagram: Lab15_MultiClass_Digits.png (drawn on excalidraw.com)
#
# Lab14: 2 classes (0 or 1)  -> 1 output  + sigmoid
# Lab15: 10 classes (0..9)   -> 10 outputs + softmax
#
# Data: sklearn digits - 1797 images, each 8x8 pixels (= 64 numbers)
# Each demo opens a matplotlib window - close it to continue.
# =====================================================================

import torch
import torch.nn as nn
import matplotlib.pyplot as plt
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

torch.manual_seed(0)


# # =====================================================================
# # DEMO 1 - The data
# # =====================================================================
# print("\n========== DEMO 1: The data ==========")
digits = load_digits()
X = torch.tensor(digits.data, dtype=torch.float32) / 16    # pixels 0..16 -> 0..1
y = torch.tensor(digits.target)                           # labels 0..9 (integers!)
# print("X shape:", X.shape, "| y shape:", y.shape)

# fig, axes = plt.subplots(2, 5, figsize=(9, 4))
# for i, ax in enumerate(axes.flat):
#     ax.imshow(digits.images[i], cmap="gray_r")
#     ax.set_title(f"label: {y[i].item()}")
#     ax.axis("off")
# fig.suptitle("Demo 1: each image is 8x8 = 64 pixels")
# plt.tight_layout()
# plt.show()


# # =====================================================================
# # DEMO 2 - Softmax: 10 raw scores -> 10 probabilities that sum to 1
# # =====================================================================
# print("\n========== DEMO 2: Softmax ==========")
# scores = torch.tensor([1.0, 0.2, 0.1, 1.4, 0.5, 0.3, 0.0, 5, 1.5, 0.1])
# probs = torch.softmax(scores, dim=0)
# print("sum of probs:", round(probs.sum().item(), 2), "| prediction = argmax =", probs.argmax().item())

# fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.5))
# ax1.bar(range(10), scores, color="gray")
# ax1.set_title("raw scores (any number)")
# ax2.bar(range(10), probs, color=["green" if d == 3 else "steelblue" for d in range(10)])
# ax2.set_title("after softmax (sum = 1)")
# for ax in (ax1, ax2):
#     ax.set_xticks(range(10))
#     ax.set_xlabel("digit")
# fig.suptitle("Demo 2: softmax")
# plt.tight_layout()
# plt.show()


class Person:
    def display():
        print("hello")


# =====================================================================
# DEMO 3 - Train/test split + train the network
# =====================================================================
print("\n========== DEMO 3: Train ==========")
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=0)
print("train:", len(X_train), "images | test:", len(X_test), "images (never seen in training)")

model = nn.Sequential(
    nn.Linear(64, 32),   # 64 pixels in -> 32 hidden neurons
    nn.ReLU(),
    nn.Linear(32, 10),   # 10 outputs = one score per digit
)
loss_fn = nn.CrossEntropyLoss()          # softmax + log-loss, takes RAW scores + integer labels
opt = torch.optim.Adam(model.parameters(), lr=0.01)


def accuracy(X, y):
    return (model(X).argmax(dim=1) == y).float().mean().item()


history = {"loss": [], "train": [], "test": []}
EPOCHS = 3000                            # try 200, 1000, 3000 and compare
for epoch in range(1, EPOCHS + 1):
    loss = loss_fn(model(X_train), y_train)
    opt.zero_grad()
    loss.backward()
    opt.step()
    history["loss"].append(loss.item())
    history["train"].append(accuracy(X_train, y_train))
    history["test"].append(accuracy(X_test, y_test))
print(f"final | train acc {history['train'][-1]:.0%} | test acc {history['test'][-1]:.0%}")

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.5))
ax1.plot(history["loss"], color="crimson")
ax1.set_title("loss goes DOWN")
ax2.plot(history["train"], label="train")
ax2.plot(history["test"], label="test (unseen)")
ax2.set_title("accuracy goes UP")
ax2.legend()
for ax in (ax1, ax2):
    ax.set_xlabel("epoch")
fig.suptitle("Demo 3: training")
plt.tight_layout()
plt.show()


# =====================================================================
# DEMO 4 - Predict on unseen test images
# =====================================================================
print("\n========== DEMO 4: Predict ==========")
with torch.no_grad():
    probs = torch.softmax(model(X_test[:4]), dim=1)

fig, axes = plt.subplots(2, 4, figsize=(11, 5))
for i in range(4):
    pred = probs[i].argmax().item()
    axes[0, i].imshow(X_test[i].reshape(8, 8), cmap="gray_r")
    axes[0, i].set_title(f"true {y_test[i].item()} | pred {pred}")
    axes[0, i].axis("off")
    axes[1, i].bar(range(10), probs[i], color=["green" if d == pred else "lightgray" for d in range(10)])
    axes[1, i].set_xticks(range(10))
    axes[1, i].set_ylim(0, 1)
fig.suptitle("Demo 4: test images and the model's 10 probabilities")
plt.tight_layout()
plt.show()

# # =====================================================================
# DEMO 5 - Save the trained model (used by Lab15b_DrawDigit.py)
# =====================================================================
print("\n========== DEMO 5: Save ==========")
torch.save(model.state_dict(), "Lab15_digits_model.pt")    # saves the learned weights only
print("saved -> Lab15_digits_model.pt  (now run: py Lab15b_DrawDigit.py)")

# print("\nTakeaway:")
# print("  - N classes -> N outputs. Softmax turns scores into probabilities.")
# print("  - CrossEntropyLoss = softmax + log-loss (feed it raw scores, integer labels).")
# print("  - Judge the model on TEST data it never saw, not on training data.")
