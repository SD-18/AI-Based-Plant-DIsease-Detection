import model
import torch
from torchvision import transforms
from PIL import Image, ImageDraw, ImageFont
import json
import sys
import os
import cv2
import numpy as np

from gradcam_utils import compute_gradcam_and_severity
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
def predict(image_path, save_output_image=True):
    # Load model
    model = build_model()
    model.load_state_dict(torch.load(SAVE_PATH, map_location=DEVICE, weights_only=False))
    model.eval()

    # Load original image (for Grad-CAM & HSV)
    original_img = cv2.imread(image_path)
    original_img = cv2.cvtColor(original_img, cv2.COLOR_BGR2RGB)


    # Preprocess
    image = preprocess_image(image_path)

    # Inference
    with torch.no_grad():
        with torch.amp.autocast('cuda'):  # FP16 (updated syntax)
            output = model(image)

    # Probabilities
    probabilities = torch.softmax(output, dim=1)
    confidence, predicted_idx = probabilities.max(1)

                    #Kishor#
    # --------------------------------------------------
    # Grad-CAM + Severity
    # --------------------------------------------------
    gradcam_result = compute_gradcam_and_severity(
        model=model,
        input_tensor=image,
        original_image_rgb=original_img
    )

    severity = gradcam_result["severity"]
    severity_percent = gradcam_result["severity_percent"]

    # Save Grad-CAM visualization
    cv2.imwrite(
        "gradcam_output.jpg",
        cv2.cvtColor(gradcam_result["gradcam_overlay"], cv2.COLOR_RGB2BGR)
    )

                    #End#

    # All class probabilities (sorted, no duplicates)
    all_probs = probabilities[0].cpu().numpy()
    results = {
        CLASS_NAMES[i]: round(float(all_probs[i]) * 100, 2)
        for i in range(NUM_CLASSES)
    }
    
    # Sort by probability descending
    sorted_results = dict(sorted(results.items(), key=lambda x: x[1], reverse=True))

    prediction = {
        "disease": CLASS_NAMES[predicted_idx.item()],
        "confidence": round(confidence.item() * 100, 2),
        "severity": severity,
        "severity_percent": severity_percent,
        "all_probabilities": sorted_results
    }


    # Save image with prediction overlay
    if save_output_image:
        save_predicted_image(image_path, prediction["disease"], prediction["confidence"])

    return prediction

# ============================================================
# SAVE IMAGE WITH PREDICTION TEXT OVERLAY
# ============================================================
def save_predicted_image(image_path, disease, confidence):
    # Load original image
    img = Image.open(image_path).convert("RGB")
    
    # Resize for consistency
    img = img.resize((512, 512))
    
    # Draw on image
    draw = ImageDraw.Draw(img)
    
    # Try to use a nice font, fall back to default if not available
    try:
        font_large = ImageFont.truetype("arial.ttf", 32)
        font_small = ImageFont.truetype("arial.ttf", 24)
    except:
        font_large = ImageFont.load_default()
        font_small = ImageFont.load_default()
    
    # Prepare text
    text_disease = f"Disease: {disease}"
    text_confidence = f"Confidence: {confidence}%"
    
    # Add semi-transparent background box
    box_height = 100
    draw.rectangle([(0, 0), (512, box_height)], fill=(0, 0, 0, 180))
    
    # Add text
    draw.text((10, 10), text_disease, fill="white", font=font_large)
    draw.text((10, 50), text_confidence, fill="lime", font=font_small)
    
    # Save
    output_path = "predicted_image.jpg"
    img.save(output_path)
    print(f"\nPredicted image saved: {output_path}")
    
    return output_path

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
