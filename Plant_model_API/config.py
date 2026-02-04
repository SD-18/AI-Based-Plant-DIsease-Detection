import torch

# ============================================================
# PATHS
# ============================================================
TRAIN_DIR   = r"D:\tea_leaf_dataset\train"
VAL_DIR     = r"D:\tea_leaf_dataset\val"
TEST_DIR    = r"D:\tea_leaf_dataset\test"
SAVE_PATH   = "best_model.pth"

# ============================================================
# CLASS NAMES — alphabetical order (matches ImageFolder)
# ============================================================
CLASS_NAMES = [
    "Blister_Blight",
    "Brown_Blight",
    "Healthy_leaves",
    "Leaf_Red_Rust",
    "Red_Spider_Mite",
    "Tea_Mosquito_Bug"
]
NUM_CLASSES = len(CLASS_NAMES)

# ============================================================
# TRAINING HYPERPARAMETERS
# ============================================================
BATCH_SIZE      = 32
NUM_EPOCHS      = 30
LEARNING_RATE   = 0.0001
IMG_SIZE        = 224
NUM_WORKERS     = 4
PATIENCE        = 5     # Early stopping

# ============================================================
# DEVICE
# ============================================================
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
