import cv2
import numpy as np
from pytorch_grad_cam import GradCAM
from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget
from pytorch_grad_cam.utils.image import show_cam_on_image


def compute_gradcam_and_severity(
    model,
    input_tensor,
    original_image_rgb
):
    """
    Returns:
    - heatmap           : GRAYSCALE Grad-CAM (uint8)
    - predicted_image   : Grad-CAM over original image (RGB)
    - infected_mask     : binary mask (for severity)
    """

    # -------------------------------
    # 1. Grad-CAM setup
    # -------------------------------
    target_layers = [model.features[-1]]
    cam = GradCAM(model=model, target_layers=target_layers)

    outputs = model(input_tensor)
    pred_class = outputs.argmax(dim=1).item()
    targets = [ClassifierOutputTarget(pred_class)]

    grayscale_cam = cam(
        input_tensor=input_tensor,
        targets=targets
    )[0]  # (H, W) in [0,1]

    # -------------------------------
    # 2. Binary infected mask
    # -------------------------------
    heatmap_uint8 = np.uint8(255 * grayscale_cam)

    _, infected_mask = cv2.threshold(
        heatmap_uint8,
        0,
        255,
        cv2.THRESH_BINARY + cv2.THRESH_OTSU
    )

    # -------------------------------
    # 3. Leaf mask (HSV)
    # -------------------------------
    hsv = cv2.cvtColor(original_image_rgb, cv2.COLOR_RGB2HSV)
    lower_green = np.array([25, 40, 40])
    upper_green = np.array([85, 255, 255])
    leaf_mask = cv2.inRange(hsv, lower_green, upper_green)

    leaf_mask_resized = cv2.resize(
        leaf_mask,
        (infected_mask.shape[1], infected_mask.shape[0]),
        interpolation=cv2.INTER_NEAREST
    )

    final_mask = cv2.bitwise_and(infected_mask, leaf_mask_resized)

    # -------------------------------
    # 4. Severity
    # -------------------------------
    infected_pixels = np.sum(final_mask > 0)
    leaf_pixels = np.sum(leaf_mask > 0) + 1e-6
    severity_percent = (infected_pixels / leaf_pixels) * 100

    if severity_percent < 15:
        severity = "Mild"
    elif severity_percent < 40:
        severity = "Moderate"
    else:
        severity = "Severe"

    # -------------------------------
    # 5. Visuals
    # -------------------------------
    cam_h, cam_w = grayscale_cam.shape
    original_resized = cv2.resize(
        original_image_rgb,
        (cam_w, cam_h),
        interpolation=cv2.INTER_AREA
    )

    # PURE heatmap (grayscale)
    heatmap = heatmap_uint8

    # PREDICTED IMAGE (Grad-CAM + original)
    predicted_image = show_cam_on_image(
        original_resized.astype(np.float32) / 255.0,
        grayscale_cam,
        use_rgb=True
    )

    cam = None

    return {
        "severity": severity,
        "severity_percent": round(severity_percent, 2),
        "heatmap": heatmap,                 # GRAYSCALE
        "predicted_image": predicted_image, # COLORED CAM + ORIGINAL
        "infected_mask": final_mask
    }
