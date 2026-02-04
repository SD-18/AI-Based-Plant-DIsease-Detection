import torch
from torch.cuda.amp import autocast
from tqdm import tqdm
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from sklearn.metrics import confusion_matrix, classification_report

from config import DEVICE, SAVE_PATH, CLASS_NAMES
from dataset import get_dataloaders
from model import build_model

# ============================================================
# EVALUATE TEST SET
# ============================================================
def evaluate_test(model, loader):
    model.eval()
    all_preds = []
    all_labels = []
    correct = 0
    total = 0

    with torch.no_grad():
        for images, labels in tqdm(loader, desc="Testing"):
            images, labels = images.to(DEVICE), labels.to(DEVICE)

            with autocast():  # FP16
                outputs = model(images)

            _, predicted = outputs.max(1)
            total += labels.size(0)
            correct += predicted.eq(labels).sum().item()

            all_preds.extend(predicted.cpu().numpy())
            all_labels.extend(labels.cpu().numpy())

    accuracy = 100.0 * correct / total
    return accuracy, all_preds, all_labels

# ============================================================
# PLOT LOSS & ACCURACY CURVES
# ============================================================
def plot_curves(metrics_path="training_metrics.pt"):
    metrics = torch.load(metrics_path)

    # Loss curve
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(metrics["train_losses"], label="Train Loss", color="blue")
    ax.plot(metrics["val_losses"],   label="Val Loss",   color="orange")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Loss")
    ax.set_title("Training & Validation Loss")
    ax.legend()
    ax.grid(True)
    plt.tight_layout()
    plt.savefig("loss_curve.png", dpi=150)
    plt.show()

    # Accuracy curve
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(metrics["train_accs"], label="Train Accuracy", color="blue")
    ax.plot(metrics["val_accs"],   label="Val Accuracy",   color="orange")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Accuracy (%)")
    ax.set_title("Training & Validation Accuracy")
    ax.legend()
    ax.grid(True)
    plt.tight_layout()
    plt.savefig("accuracy_curve.png", dpi=150)
    plt.show()

# ============================================================
# PLOT CONFUSION MATRIX
# ============================================================
def plot_confusion_matrix(true_labels, predictions):
    cm = confusion_matrix(true_labels, predictions)

    fig, ax = plt.subplots(figsize=(10, 8))
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues",
                xticklabels=CLASS_NAMES, yticklabels=CLASS_NAMES, ax=ax)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Actual")
    ax.set_title("Confusion Matrix — Test Set")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig("confusion_matrix.png", dpi=150)
    plt.show()

# ============================================================
# MAIN
# ============================================================
def main():
    # Load data
    _, _, test_loader, _ = get_dataloaders()

    # Load best model
    model = build_model()
    model.load_state_dict(torch.load(SAVE_PATH, map_location=DEVICE))
    print(f"Loaded best model from: {SAVE_PATH}\n")

    # Evaluate
    print("=" * 50)
    print("TEST EVALUATION")
    print("=" * 50)

    accuracy, preds, labels = evaluate_test(model, test_loader)

    print(f"\nTest Accuracy: {accuracy:.2f}%")
    print("\nClassification Report:")
    print(classification_report(labels, preds, target_names=CLASS_NAMES))

    # Plots
    plot_curves()
    plot_confusion_matrix(labels, preds)

    print("Plots saved: loss_curve.png, accuracy_curve.png, confusion_matrix.png")

if __name__ == "__main__":
    main()
