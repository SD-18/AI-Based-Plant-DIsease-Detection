import torch
import torch.nn as nn
from torchvision import models
from config import NUM_CLASSES, DEVICE, SAVE_PATH

# ============================================================
# BUILD MODEL
# ============================================================
def build_model():
    model = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.IMAGENET1K_V1)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, NUM_CLASSES)
    model = model.to(DEVICE)
    return model

# ============================================================
# LOAD SAVED MODEL (for inference)
# ============================================================
def load_model():
    model = models.efficientnet_b0(weights=None)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, NUM_CLASSES)
    model.load_state_dict(torch.load(SAVE_PATH, map_location=DEVICE))
    model = model.to(DEVICE)
    model.eval()
    return model
