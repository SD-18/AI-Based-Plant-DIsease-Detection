import express from "express";
import cors from "cors";
import predictRoutes from "./routes/predict.routes.js";

const app = express();
app.use(cors());
app.use(express.json());

// Main Route
app.use("/api", predictRoutes);

app.listen(3000, () => console.log("🚀 Node Backend on port 3000"));