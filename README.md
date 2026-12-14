# PataPlug

PataPlug is a mobile-first super-app experience for discovering and accessing 16 connected services, with Nenva AI as the intelligent assistant.

## Frontend

- React + Vite
- TypeScript-ready component architecture (JSX currently)
- Lucide icons
- Responsive desktop sidebar and mobile bottom navigation
- Home, Explore, Activity, PPay wallet, Nenva assistant, service details and profile surfaces

## Run locally

```bash
npm install
npm run dev
```

## Build

```bash
npm run build
```

## Integration status

This commit establishes the customer-facing UI and interactive prototype. Live authentication, provider discovery, maps, order/booking workflows, M-Pesa/PPay transactions, notifications, and Nenva task execution require the backend/API and payment credentials to be connected and tested. The UI intentionally does not simulate successful payments or bookings.
