import torch
from torchvision import transforms
from PIL import Image
import json
import sys
import os
import cv2
import numpy as np

from config import DEVICE, SAVE_PATH, CLASS_NAMES, IMG_SIZE, NUM_CLASSES
from model import build_model

# ============================================================
# PREPROCESS IMAGE
# ============================================================
def preprocess_image(image_path):
    transform = transforms.Compose([
        transforms.Resize((IMG_SIZE, IMG_SIZE)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406],
                             std=[0.229, 0.224, 0.225])  # Same ImageNet stats as training
    ])

    image = Image.open(image_path).convert("RGB")
    image = transform(image).unsqueeze(0)  # Add batch dimension
    return image.to(DEVICE)

# ============================================================
# PREDICT
# ============================================================
def predict(image_path):
    # Load model
    model = build_model()
    model.load_state_dict(torch.load(SAVE_PATH, map_location=DEVICE))
    model.eval()

    # Preprocess
    image = preprocess_image(image_path)

    # Inference
    with torch.no_grad():
        with torch.cuda.amp.autocast():  # FP16
            output = model(image)

    # Probabilities
    probabilities = torch.softmax(output, dim=1)
    confidence, predicted_idx = probabilities.max(1)

    # All class probabilities
    all_probs = probabilities[0].cpu().numpy()
    results = {
        CLASS_NAMES[i]: round(float(all_probs[i]) * 100, 2)
        for i in range(NUM_CLASSES)
    }

    prediction = {
        "disease": CLASS_NAMES[predicted_idx.item()],
        "confidence": round(confidence.item() * 100, 2),
        "all_probabilities": dict(sorted(results.items(), key=lambda x: x[1], reverse=True))
    }

    return prediction

# ============================================================
# MAIN — Command line usage
# ============================================================
if __name__ == "__main__":
    # Usage: python predict.py path/to/image.jpg

    if len(sys.argv) < 2:
        print("Usage: python predict.py <image_path>")
        print("Example: python predict.py test_leaf.jpg")
        sys.exit(1)

    image_path = sys.argv[1]

    if not os.path.exists(image_path):
        print(f"Error: Image not found at '{image_path}'")
        sys.exit(1)

    print(f"Predicting: {image_path}")
    print("-" * 40)

    result = predict(image_path)

    print(f"Disease:    {result['disease']}")
    print(f"Confidence: {result['confidence']}%")
    print("-" * 40)
    print("All Probabilities:")
    for cls, prob in result["all_probabilities"].items():
        bar = "█" * int(prob / 5)
        print(f"  {cls:20s} {prob:6.2f}%  {bar}")

    # Save as JSON
    with open("prediction_result.json", "w") as f:
        json.dump(result, f, indent=2)
    print("\nResult saved to prediction_result.json")
