import cv2
from ai_model.gradcam_utils import compute_gradcam_and_severity


def run_gradcam_and_save(
    model,
    input_tensor,
    original_image_rgb,
    heatmap_path,
    predicted_path,
    mask_path=None
):
    """
    Saves:
    - heatmap_path   -> GRAYSCALE heatmap
    - predicted_path -> Grad-CAM over original image
    """

    result = compute_gradcam_and_severity(
        model=model,
        input_tensor=input_tensor,
        original_image_rgb=original_image_rgb
    )

    # Save grayscale heatmap
    cv2.imwrite(heatmap_path, result["heatmap"])

    # Save predicted image (Grad-CAM + original)
    cv2.imwrite(
        predicted_path,
        cv2.cvtColor(result["predicted_image"], cv2.COLOR_RGB2BGR)
    )

    # Optional mask
    if mask_path:
        cv2.imwrite(mask_path, result["infected_mask"])

    return {
        "severity": result["severity"],
        "severity_percent": result["severity_percent"]
    }
