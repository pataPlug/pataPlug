import { Router } from "express";
import { demoOverview } from "../data/demo.js";

const router = Router();

router.get("/overview", (_req, res) => {
  res.json({ ...demoOverview, environment: "demo", generatedAt: new Date().toISOString() });
});

export default router;
