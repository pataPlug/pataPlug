import { PrismaClient } from "@prisma/client";
import { env } from "./env.js";

const g=globalThis as typeof globalThis & { prisma?: PrismaClient | null };
export const prisma = g.prisma ?? (env.DATABASE_URL ? new PrismaClient() : null);
if (env.NODE_ENV !== "production") g.prisma = prisma;
export const databaseMode = prisma ? "postgresql" : "demo";
