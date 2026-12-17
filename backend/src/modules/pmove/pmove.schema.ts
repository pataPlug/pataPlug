import {z} from "zod";

export const rideEstimateSchema = z.object({
  pickup: z.string().trim().min(3).max(180),
  destination: z.string().trim().min(3).max(180),
  rideType: z.enum(["boda", "mini", "standard"]).optional()
});

export const createRideSchema = z.object({
  customerName: z.string().trim().min(2).max(80),
  customerPhone: z.string().trim().regex(/^(?:\\+254|254|0)7\\d{8}$/, "Enter a valid Kenyan mobile number"),
  pickup: z.string().trim().min(3).max(180),
  destination: z.string().trim().min(3).max(180),
  rideType: z.enum(["boda", "mini", "standard"])
});
