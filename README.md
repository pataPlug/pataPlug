# PataPlug

A unified, responsive PataPlug application preview with shared UI across PPay, PMart and PMove.

## Included
- Responsive desktop workspace with sidebar navigation.
- Mobile application layout with bottom navigation and compact screens.
- Shared design language, typography, cards, controls and page structure.
- Home dashboard, Explore, PPay, PMart, PMove, Activity, Basket, Account and Settings.
- Demo wallet balance, transactions, product catalogue, saved products, basket quantities, ride selection and booking review.
- Local demo interactions; no authentication, backend, payment gateway or real dispatch.

## Run locally
```bash
npm install
npm run dev
```

## Build
```bash
npm run build
npm run preview
```

## Demo safety
All balances, transaction records, catalogue entries, prices and ride estimates are sample data. Demo actions only update in-memory React state for the current browser session. They do not transfer funds, contact merchants, create real orders or dispatch drivers.

## Deployment
Configured for a standard Vite static deployment:
- Build command: `npm install && npm run build`
- Publish directory: `dist`
