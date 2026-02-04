import cv2
import numpy as np
import torch
from pytorch_grad_cam import GradCAM
from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget
from pytorch_grad_cam.utils.image import show_cam_on_image


def compute_gradcam_and_severity(
    model,
    input_tensor,
    original_image_rgb
):
    """
    model: trained EfficientNet-B0
    input_tensor: preprocessed tensor (1, C, H, W)
    original_image_rgb: numpy RGB image (H, W, 3) in [0,255]
    """

    # --------------------------------------------------
    # 1. Grad-CAM setup (EfficientNet-B0)
    # --------------------------------------------------
    target_layers = [model.features[-1]]

    cam = GradCAM(
        model=model,
        target_layers=target_layers,
    )

    # --------------------------------------------------
    # 2. Forward pass to get predicted class
    # --------------------------------------------------
    outputs = model(input_tensor)
    pred_class = outputs.argmax(dim=1).item()

    targets = [ClassifierOutputTarget(pred_class)]

    grayscale_cam = cam(
        input_tensor=input_tensor,
        targets=targets
    )[0]  # (H, W), values in [0,1]

    # --------------------------------------------------
    # 3. Convert heatmap to binary infected mask
    # --------------------------------------------------
    heatmap = np.uint8(255 * grayscale_cam)

    _, infected_mask = cv2.threshold(
        heatmap,
        0,
        255,
        cv2.THRESH_BINARY + cv2.THRESH_OTSU
    )

    # --------------------------------------------------
    # 4. Leaf masking (HSV – no annotations needed)
    # --------------------------------------------------
    hsv = cv2.cvtColor(original_image_rgb, cv2.COLOR_RGB2HSV)

    lower_green = np.array([25, 40, 40])
    upper_green = np.array([85, 255, 255])

    leaf_mask = cv2.inRange(hsv, lower_green, upper_green)

    # Resize leaf mask to match Grad-CAM size
    leaf_mask_resized = cv2.resize(
        leaf_mask,
        (infected_mask.shape[1], infected_mask.shape[0]),
        interpolation=cv2.INTER_NEAREST
    )

    final_mask = cv2.bitwise_and(infected_mask, leaf_mask_resized)

    # --------------------------------------------------
    # 5. Severity calculation
    # --------------------------------------------------
    infected_pixels = np.sum(final_mask > 0)
    leaf_pixels = np.sum(leaf_mask > 0) + 1e-6

    severity_percent = (infected_pixels / leaf_pixels) * 100

    if severity_percent < 15:
        severity = "Mild"
    elif severity_percent < 40:
        severity = "Moderate"
    else:
        severity = "Severe"

    # --------------------------------------------------
    # 6. Visualization (optional but useful)
    # --------------------------------------------------
    # Resize original image to match Grad-CAM size
    cam_h, cam_w = grayscale_cam.shape

    original_resized = cv2.resize(
        original_image_rgb,
        (cam_w, cam_h),
        interpolation=cv2.INTER_AREA
)
    overlay = show_cam_on_image(
        original_resized.astype(np.float32) / 255.0,
        grayscale_cam,
        use_rgb=True
    )

    cam = None

    return {
        "severity": severity,
        "severity_percent": round(severity_percent, 2),
        "gradcam_overlay": overlay,
        "infected_mask": final_mask
    }
