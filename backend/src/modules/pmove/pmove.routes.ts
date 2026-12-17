import {Router} from "express";
import {randomUUID} from "node:crypto";
import {prisma, databaseMode} from "../../core/db.js";
import {createRideSchema, rideEstimateSchema} from "./pmove.schema.js";

export const pmoveRouter = Router();

const rideTypes = [
  {id:"boda", name:"PMove Boda", description:"Motorcycle ride", startingFare:250},
  {id:"mini", name:"PMove Mini", description:"Budget car", startingFare:480},
  {id:"standard", name:"PMove Standard", description:"Comfort car", startingFare:650}
];

pmoveRouter.get("/", (_req,res) => res.json({
  service:"PMove",
  rideTypes,
  bookingEnabled:Boolean(prisma),
  mode:databaseMode
}));

pmoveRouter.post("/estimate", (req,res) => {
  const parsed = rideEstimateSchema.safeParse(req.body);
  if (!parsed.success) return res.status(400).json({message:"Enter a pickup and destination.", errors:parsed.error.flatten()});
  const selected = rideTypes.find(r => r.id === parsed.data.rideType);
  res.json({
    pickup:parsed.data.pickup,
    destination:parsed.data.destination,
    options:rideTypes.map(r => ({...r, fareLabel:"Starting fare"})),
    selectedStartingFare:selected?.startingFare ?? null,
    note:"Starting fares only. The final fare must be confirmed before the trip begins."
  });
});

pmoveRouter.post("/bookings", async (req,res,next) => {
  const parsed = createRideSchema.safeParse(req.body);
  if (!parsed.success) return res.status(400).json({message:"Check the passenger and trip details.", errors:parsed.error.flatten()});
  if (!prisma) return res.status(503).json({message:"PMove booking is not connected to its production database yet. No ride request was created."});
  try {
    const input = parsed.data;
    const ride = rideTypes.find(r => r.id === input.rideType);
    if (!ride) return res.status(400).json({message:"Select a valid ride type."});
    const reference = `PMV-${randomUUID().slice(0,8).toUpperCase()}`;
    const booking = await prisma.ride.create({
      data:{
        reference,
        customerName:input.customerName,
        customerPhone:input.customerPhone,
        pickup:input.pickup,
        destination:input.destination,
        rideType:input.rideType,
        fare:ride.startingFare,
        status:"REQUESTED"
      },
      select:{reference:true,pickup:true,destination:true,rideType:true,fare:true,status:true,createdAt:true}
    });
    return res.status(201).json({
      booking,
      message:"Your ride request has been received. A driver has not yet been assigned; wait for PMove confirmation."
    });
  } catch (error) {
    return next(error);
  }
});
