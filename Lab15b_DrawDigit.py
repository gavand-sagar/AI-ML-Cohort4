# =====================================================================
# Lab15b - Draw a digit, the saved model guesses it
# =====================================================================
# 1. Run Lab15_PyTorch_MultiClass_Digits.py first -> creates Lab15_digits_model.pt
# 2. Run this file, draw a digit (0-9) with the mouse, click "Predict"
# =====================================================================

import tkinter as tk
import torch
import torch.nn as nn
import torch.nn.functional as F

SIZE = 280          # canvas size in pixels
BRUSH = 14          # brush radius


class Person:
    def display():
        print("hello")

p = Person()


# ---- 1. Rebuild the SAME network shape, then load the saved weights ----
model = nn.Sequential(nn.Linear(64, 32), nn.ReLU(), nn.Linear(32, 10))
model.load_state_dict(torch.load("Lab15_digits_model.pt"))
model.eval()                                    # prediction mode

grid = torch.zeros(SIZE, SIZE)                  # our own copy of the drawing (1 = ink)


# ---- 2. Turn the big drawing into an 8x8 image like sklearn digits ----
def to_8x8(img):
    rows = torch.where(img.any(dim=1))[0]
    cols = torch.where(img.any(dim=0))[0]
    img = img[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]        # crop to the digit
    h, w = img.shape
    side = int(max(h, w) * 1.2)                                  # square + small margin
    square = torch.zeros(side, side)
    top, left = (side - h) // 2, (side - w) // 2
    square[top:top + h, left:left + w] = img                     # center it
    small = F.adaptive_avg_pool2d(square[None, None], 8)[0, 0]   # shrink to 8x8
    return small / small.max()                                   # 0..1, like X / 16


# ---- 3. Predict ----
def predict():
    if grid.sum() == 0:
        result.config(text="Draw a digit first")
        return
    x = to_8x8(grid).reshape(1, 64)
    with torch.no_grad():
        probs = torch.softmax(model(x), dim=1)[0]
    top3 = probs.topk(3)
    result.config(text=f"It's a {top3.indices[0].item()}  ({top3.values[0]:.0%})")
    others.config(text="next: " + ", ".join(f"{d.item()} ({p:.0%})" for p, d in zip(top3.values[1:], top3.indices[1:])))


# ---- 4. The window: canvas + buttons ----
def draw(event):
    x, y = event.x, event.y
    canvas.create_oval(x - BRUSH, y - BRUSH, x + BRUSH, y + BRUSH, fill="black", outline="black")
    grid[max(0, y - BRUSH):y + BRUSH, max(0, x - BRUSH):x + BRUSH] = 1


def clear():
    canvas.delete("all")
    grid.zero_()
    result.config(text="Draw a digit 0-9")
    others.config(text="")


root = tk.Tk()
root.title("Lab15b - Digit Recognizer")
canvas = tk.Canvas(root, width=SIZE, height=SIZE, bg="white", cursor="pencil")
canvas.pack(padx=10, pady=10)
canvas.bind("<B1-Motion>", draw)
canvas.bind("<Button-1>", draw)

buttons = tk.Frame(root)
buttons.pack()
tk.Button(buttons, text="Predict", width=10, command=predict).pack(side="left", padx=5)
tk.Button(buttons, text="Clear", width=10, command=clear).pack(side="left", padx=5)

result = tk.Label(root, text="Draw a digit 0-9", font=("Arial", 22, "bold"))
result.pack(pady=(10, 0))
others = tk.Label(root, text="", font=("Arial", 12), fg="gray")
others.pack(pady=(0, 10))

root.mainloop()
