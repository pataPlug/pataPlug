import {Router} from "express";
import {databaseMode} from "../../core/db.js";
export const overviewRouter=Router();
overviewRouter.get("/",(_req,res)=>res.json({
  service:"PataPlug API",
  status:"ok",
  mode:databaseMode,
  wallet:null,
  recentTransactions:[],
  message:"Only verified, persisted account activity is returned. Payment and transaction services are not connected yet."
}));
overviewRouter.get("/health",(_req,res)=>res.json({status:"ok",service:"PataPlug API"}));
