import torch
import cv2
import numpy as np
import uuid
import os
from torchvision import transforms
from PIL import Image, ImageDraw, ImageFont

from gradcam_utils import compute_gradcam_and_severity
from config import DEVICE, SAVE_PATH, CLASS_NAMES, IMG_SIZE, NUM_CLASSES
from model import build_model

# Ensure static directory exists for API access
OUTPUT_DIR = "static/results"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Load model ONCE at module level for efficiency
model = build_model()
model.load_state_dict(torch.load(SAVE_PATH, map_location=DEVICE, weights_only=False))
model.to(DEVICE)
model.eval()

transform = transforms.Compose([
    transforms.Resize((IMG_SIZE, IMG_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
])

def predict_image(pil_image: Image.Image):
    # 1. Prepare Inputs
    image_tensor = transform(pil_image.convert("RGB")).unsqueeze(0).to(DEVICE)
    original_img_rgb = np.array(pil_image.convert("RGB"))
    
    # 2. Inference
    # Grad-CAM needs gradients, so we don't use no_grad here
    output = model(image_tensor)
    probs = torch.softmax(output, dim=1)
    confidence, idx = probs.max(1)
    
    disease_name = CLASS_NAMES[idx.item()]
    conf_val = round(confidence.item() * 100, 2)

    # 3. Generate Grad-CAM & Severity
    gradcam_result = compute_gradcam_and_severity(
        model=model,
        input_tensor=image_tensor,
        original_image_rgb=original_img_rgb
    )

    # 4. Create the final "Predicted Image" (Overlay + Text)
    # Convert the Grad-CAM numpy array back to PIL to draw text
    gradcam_pil = Image.fromarray(gradcam_result["predicted_image"])
    
    request_id = uuid.uuid4().hex
    final_output_filename = f"predicted_{request_id}.jpg"
    final_output_path = os.path.join(OUTPUT_DIR, final_output_filename)

    # Add the text overlay (Black box + Disease + Confidence)
    save_text_overlay(gradcam_pil, disease_name, conf_val, final_output_path)

    # 5. Format Results for API
    all_probs = probs[0].detach().cpu().numpy()
    sorted_probs = {
        CLASS_NAMES[i]: round(float(all_probs[i]) * 100, 2)
        for i in range(NUM_CLASSES)
    }

# Inside predict_image function in predict_core.py
    return {
    "disease": disease_name,
    "confidence": conf_val,
    "severity": gradcam_result["severity"],
    "severity_percent": gradcam_result["severity_percent"],
    # Add these lines to match your backend's expected structure:
    "images": {
        "original": f"/static/results/original_{request_id}.jpg", # Save the original PIL image here too
        "heatmap": f"/static/results/heatmap_{request_id}.jpg",
        "predicted_image": f"/static/results/{final_output_filename}"
    },
    "all_probabilities": dict(sorted(sorted_probs.items(), key=lambda x: x[1], reverse=True))
    }

def save_text_overlay(image, disease, confidence, save_path):
    """
    Draws the prediction metadata on top of the image 
    exactly like the save_predicted_image function in predict2.
    """
    img = image.resize((512, 512))
    draw = ImageDraw.Draw(img)
    
    try:
        font_large = ImageFont.truetype("arial.ttf", 32)
        font_small = ImageFont.truetype("arial.ttf", 24)
    except:
        font_large = ImageFont.load_default()
        font_small = ImageFont.load_default()
    
    # 1. Add semi-transparent background box
    box_height = 100
    draw.rectangle([(0, 0), (512, box_height)], fill=(0, 0, 0, 180))
    
    # 2. Add text (Disease and Confidence)
    draw.text((10, 10), f"Disease: {disease}", fill="white", font=font_large)
    draw.text((10, 55), f"Confidence: {confidence}%", fill="lime", font=font_small)
    
    # 3. Save to disk
    img.save(save_path)

def get_model():
    return model