import os
import random
import shutil

BASE_DIR = r"D:\tea_leaf_dataset"
TRAIN_DIR = os.path.join(BASE_DIR, "train")
VAL_DIR = os.path.join(BASE_DIR, "val")
TEST_DIR = os.path.join(BASE_DIR, "test")

SPLIT = (0.7, 0.15, 0.15)  # train, val, test
random.seed(42)

classes = os.listdir(TRAIN_DIR)

for cls in classes:
    train_cls_path = os.path.join(TRAIN_DIR, cls)
    images = os.listdir(train_cls_path)

    random.shuffle(images)
    total = len(images)

    train_end = int(total * SPLIT[0])
    val_end = train_end + int(total * SPLIT[1])

    val_imgs = images[train_end:val_end]
    test_imgs = images[val_end:]

    os.makedirs(os.path.join(VAL_DIR, cls), exist_ok=True)
    os.makedirs(os.path.join(TEST_DIR, cls), exist_ok=True)

    for img in val_imgs:
        shutil.move(
            os.path.join(train_cls_path, img),
            os.path.join(VAL_DIR, cls, img)
        )

    for img in test_imgs:
        shutil.move(
            os.path.join(train_cls_path, img),
            os.path.join(TEST_DIR, cls, img)
        )

    print(f"{cls}: done")
