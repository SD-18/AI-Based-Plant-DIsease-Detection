import os
import io
import uvicorn
from fastapi import FastAPI, UploadFile, File
from fastapi.staticfiles import StaticFiles
from PIL import Image
from predict_core import predict_image

app = FastAPI()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")

@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    content = await file.read()
    pil_image = Image.open(io.BytesIO(content))
    result = predict_image(pil_image)
    return {"success": True, "data": result}

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)