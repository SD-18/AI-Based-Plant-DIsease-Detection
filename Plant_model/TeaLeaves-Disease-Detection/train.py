import torch
import torch.nn as nn
import torch.optim as optim
from torch.cuda.amp import autocast, GradScaler
from tqdm import tqdm
import time

from config import DEVICE, NUM_EPOCHS, LEARNING_RATE, PATIENCE, SAVE_PATH, CLASS_NAMES
from dataset import get_dataloaders
from model import build_model

# ============================================================
# TRAIN ONE EPOCH
# ============================================================
def train_epoch(model, loader, criterion, optimizer, scaler):
    model.train()
    total_loss = 0
    correct = 0
    total = 0

    for images, labels in tqdm(loader, desc="Training", leave=False):
        images, labels = images.to(DEVICE), labels.to(DEVICE)
        optimizer.zero_grad()

        with autocast():  # FP16
            outputs = model(images)
            loss = criterion(outputs, labels)

        scaler.scale(loss).backward()
        scaler.step(optimizer)
        scaler.update()

        total_loss += loss.item()
        _, predicted = outputs.max(1)
        total += labels.size(0)
        correct += predicted.eq(labels).sum().item()

    return total_loss / len(loader), 100.0 * correct / total

# ============================================================
# VALIDATE ONE EPOCH
# ============================================================
def validate(model, loader, criterion):
    model.eval()
    total_loss = 0
    correct = 0
    total = 0

    with torch.no_grad():
        for images, labels in tqdm(loader, desc="Validating", leave=False):
            images, labels = images.to(DEVICE), labels.to(DEVICE)

            with autocast():  # FP16
                outputs = model(images)
                loss = criterion(outputs, labels)

            total_loss += loss.item()
            _, predicted = outputs.max(1)
            total += labels.size(0)
            correct += predicted.eq(labels).sum().item()

    return total_loss / len(loader), 100.0 * correct / total

# ============================================================
# MAIN TRAINING LOOP
# ============================================================
def main():
    # Load data
    train_loader, val_loader, _, train_dataset = get_dataloaders()

    # Print info
    print("=" * 50)
    print("DATASET INFO")
    print("=" * 50)
    print(f"Classes ({len(CLASS_NAMES)}): {CLASS_NAMES}")
    print(f"Train: {len(train_dataset)} images")
    print(f"Device: {DEVICE}")
    if torch.cuda.is_available():
        print(f"GPU: {torch.cuda.get_device_name(0)}")
        print(f"GPU Memory: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB")

    print("=" * 50)

    # Build model
    model = build_model()

    # Loss, optimizer, scheduler, scaler
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.parameters(), lr=LEARNING_RATE)
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='min', patience=3, factor=0.5, verbose=True)
    scaler = GradScaler()

    # Tracking
    train_losses, train_accs = [], []
    val_losses, val_accs = [], []
    best_val_loss = float('inf')
    early_stop_counter = 0
    start_time = time.time()

    print("\nStarting Training...\n")

    for epoch in range(NUM_EPOCHS):
        train_loss, train_acc = train_epoch(model, train_loader, criterion, optimizer, scaler)
        val_loss, val_acc = validate(model, val_loader, criterion)

        scheduler.step(val_loss)

                           #kishor
        # ================= EARLY STOPPING =================
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            early_stop_counter = 0

            torch.save(model.state_dict(), SAVE_PATH)
            print(f"✔ Best model saved (val loss: {val_loss:.4f})")

        else:
            early_stop_counter += 1
            early_stop_counter += 1
            print(f"✖ No improvement ({early_stop_counter}/{PATIENCE})")

        if early_stop_counter >= PATIENCE:
            print("\n⛔ Early stopping triggered. Training stopped.")
            break



        train_losses.append(train_loss)
        train_accs.append(train_acc)
        val_losses.append(val_loss)
        val_accs.append(val_acc)

        print(f"Epoch [{epoch+1}/{NUM_EPOCHS}] "
              f"Train Loss: {train_loss:.4f} | Train Acc: {train_acc:.2f}% | "
              f"Val Loss: {val_loss:.4f} | Val Acc: {val_acc:.2f}%")

        # Save best model
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            torch.save(model.state_dict(), SAVE_PATH)
            print(f"  → Best model saved! (Val Loss: {val_loss:.4f})")
            early_stop_counter = 0
        else:
            early_stop_counter += 1

        # Early stopping
        if early_stop_counter >= PATIENCE:
            print(f"\nEarly stopping at epoch {epoch+1}. No improvement for {PATIENCE} epochs.")
            break

    elapsed = time.time() - start_time
    print(f"\nTraining finished in {elapsed/60:.1f} minutes")
    print(f"Best model saved: {SAVE_PATH}")

    # Save metrics for evaluate.py to use
    torch.save({
        "train_losses": train_losses,
        "train_accs": train_accs,
        "val_losses": val_losses,
        "val_accs": val_accs
    }, "training_metrics.pt")
    print("Training metrics saved: training_metrics.pt")

if __name__ == "__main__":
    main()
