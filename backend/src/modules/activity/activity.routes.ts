import {Router} from "express";
export const activityRouter=Router();
activityRouter.get("/",(_req,res)=>res.json({
  transactions:[],
  mode:"not_connected",
  message:"Transaction history will appear here after authenticated, verified transactions are enabled."
}));
