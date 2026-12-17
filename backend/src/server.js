import "dotenv/config";
import express from "express";
import cors from "cors";
import helmet from "helmet";
import demoRoutes from "./routes/demo.js";

const app = express();
const port = Number(process.env.PORT || 10000);
const allowedOrigins = (process.env.FRONTEND_ORIGIN || "*").split(",").map(value => value.trim());

app.use(helmet());
app.use(cors({
  origin(origin, callback) {
    if (!origin || allowedOrigins.includes("*") || allowedOrigins.includes(origin)) return callback(null, true);
    return callback(new Error("Origin is not allowed by PataPlug API CORS policy"));
  }
}));
app.use(express.json({ limit: "1mb" }));

app.get("/", (_req, res) => res.json({ service: "PataPlug API", status: "ok", version: "1.0.0" }));
app.get("/health", (_req, res) => res.status(200).json({ status: "ok", service: "PataPlug API" }));
app.use("/api/v1/demo", demoRoutes);

app.use((req, res) => res.status(404).json({ error: "Route not found", path: req.path }));
app.use((err, _req, res, _next) => {
  console.error(err.message);
  res.status(500).json({ error: "Internal server error" });
});

app.listen(port, "0.0.0.0", () => console.log(`PataPlug API listening on port ${port}`));
