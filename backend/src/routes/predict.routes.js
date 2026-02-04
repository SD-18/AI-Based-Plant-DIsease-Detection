import express from "express";
import multer from "multer";
import axios from "axios";
import FormData from "form-data";

const router = express.Router();

const storage = multer.memoryStorage();
const upload = multer({ storage });

router.post("/predict", upload.single("file"), async (req, res) => {
  try {
    if (!req.file) {
      return res.status(400).json({ success: false, error: "No file uploaded" });
    }

    const formData = new FormData();
    formData.append("file", req.file.buffer, {
      filename: req.file.originalname || "image.jpg",
      contentType: req.file.mimetype,
    });

    // 1. Forward to Python
    const pythonResponse = await axios.post("http://localhost:8000/predict", formData, {
      headers: { ...formData.getHeaders() },
      timeout: 30000,
    });

    // 2. Map the Python structure to the Frontend structure
    // Based on your JSON: mlData is pythonResponse.data.data
    const mlData = pythonResponse.data.data;
    const ML_BASE_URL = "http://localhost:8000";

    const finalResponse = {
      success: true,
      prediction: {
        disease: mlData.disease, // In your JSON, these are top-level in 'data'
        confidence: mlData.confidence,
        severity: mlData.severity,
        severity_percent: mlData.severity_percent,
        all_probabilities: mlData.all_probabilities
      },
      images: {
        // We ensure we don't have double slashes if Python returns "/static/..."
        predicted_image: `${ML_BASE_URL}${mlData.images.predicted_image}`
      }
    };

    console.log(`✅ Detected: ${finalResponse.prediction.disease}`);
    res.json(finalResponse);
    
  } catch (error) {
    const errorMsg = error.response?.data || error.message;
    console.error("Error communicating with Python API:", errorMsg);
    
    res.status(500).json({ 
      success: false, 
      error: "ML Model Server Error",
      details: error.message 
    });
  }
});

export default router;