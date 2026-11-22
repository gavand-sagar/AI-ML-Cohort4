# =====================================================================
# Lab14 - Multi-Layer Network in PyTorch: Solving XOR
# =====================================================================
# Diagram: Lab14_MultiLayer_XOR.png (drawn on excalidraw.com)
#
# Problem: XOR - output is 1 only when the two inputs are DIFFERENT
#   x1  x2 | y
#    0   0 | 0
#    0   1 | 1
#    1   0 | 1
#    1   1 | 0
#
# Plot the 4 points: the 1s sit on one diagonal, the 0s on the other.
# No single straight line can separate them.
# =====================================================================

import torch
import torch.nn as nn

torch.manual_seed(0)
X = torch.tensor([[0., 0.], [0., 1.], [1., 0.], [1., 1.]])
y = torch.tensor([[0.], [1.], [1.], [0.]])

def train(model, epochs=1000, lr=0.1):
    loss_fn = nn.MSELoss()          
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    for _ in range(epochs):
        loss = loss_fn(model(X), y)
        opt.zero_grad()
        loss.backward()
        opt.step()
    pred = (torch.sigmoid(model(X)) > 0.5).float()
    print("prediction:", pred.flatten().tolist(), "| target:", y.flatten().tolist())
    print(f"loss: {loss.item():.4f} | accuracy: {(pred == y).float().mean().item():.0%}")


# # =====================================================================
# DEMO 1 - Single layer FAILS (it can only draw ONE straight line)
# =====================================================================
print("\n========== DEMO 1: Single layer ==========")
single = nn.Linear(2, 1)                      # out = w1*x1 + w2*x2 + b
train(single)
print("-> Stuck. One line can never put both 1s on one side and both 0s on the other.")


# =====================================================================
# DEMO 2 - Add a HIDDEN layer -> it WORKS
# =====================================================================
print("\n========== DEMO 2: With hidden layer ==========")
torch.manual_seed(42)
mlp = nn.Sequential(
    nn.Linear(2, 4),   # hidden layer: 8 neurons, each draws its own line
    nn.ReLU(),         # non-linearity: lets the lines be COMBINED (bend the boundary)
    nn.Linear(4, 1),   # output layer: combines the hidden lines
)
train(mlp)
print("-> Solved. Hidden neurons draw several lines; output combines them.")


# =====================================================================
# DEMO 3 - Why ReLU matters: hidden layer WITHOUT activation fails too
# =====================================================================
print("\n========== DEMO 3: Hidden layer but no activation ==========")
no_act = nn.Sequential(nn.Linear(2, 4), nn.Linear(4, 1))
train(no_act)
print("-> Fails again. Linear(Linear(x)) is still just ONE line.")

# print("\nTakeaway:")
# print("  - Single layer = linear boundary = cannot solve XOR.")
# print("  - Hidden layer + non-linear activation = curved boundary = solves XOR.")
