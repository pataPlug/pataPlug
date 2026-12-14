# Nenva AI — PataPlug setup

Nenva is PataPlug's authenticated AI action agent. The implementation lives in `backend/app/nenva.py` and `frontend/Nenva.jsx`.

## Required Render environment

Set these on the **PataPlug API web service**, not the static frontend:

- `OPENROUTER_API_KEY` — required primary provider key.
- `PATAPLUG_AI_PROVIDER_ORDER` — optional provider order, default `openrouter,groq`.

Optional fallback/provider configuration:

- `GROQ_API_KEY` — optional Groq fallback.
- `OPENAI_API_KEY` — optional OpenAI-compatible provider.
- `PATAPLUG_NENVA_MODEL` — OpenRouter model, default `openai/gpt-4o-mini`.
- `PATAPLUG_NENVA_GROQ_MODEL` — Groq model, default `llama-3.3-70b-versatile`.
- `PATAPLUG_NENVA_OPENAI_MODEL` — OpenAI model, default `gpt-4o-mini`.

The API already depends on `httpx`; no additional Python package is required. Do not put provider keys in the frontend or commit them to Git.

## Capabilities

- Authenticated conversations persisted per user.
- User-controlled persistent memory.
- Live search of active PataPlug services and products.
- Read access to the signed-in user's own orders and bookings.
- Preparation and user-approved execution of booking requests, product orders and messages.
- Provider/model readiness endpoint at `GET /api/assistant/status`.
- Conversation history at `GET /api/assistant/conversations`.
- Voice input through browser speech recognition and spoken replies through browser speech synthesis.

## Approval and payment safety

Nenva cannot initiate M-Pesa payments or access a user's PIN. Booking, order and message tools create a pending action preview. The user must select **Approve & do it** before the backend executes it. Creating an order does not mean it has been paid; the user must continue through PataPlug's existing M-Pesa checkout.

All assistant routes require the existing PataPlug bearer-token authentication. Conversation and memory records are scoped to the authenticated user. The existing SQLAlchemy startup migration registers and creates the Nenva tables.

## Smoke test after deployment

1. Sign in to PataPlug.
2. Open **Ask Nenva** in the bottom-right corner.
3. Ask it to find a service or product that exists in the live listings.
4. Ask it to check your own bookings or orders.
5. Ask it to prepare a booking, order or message. Confirm the preview appears.
6. Approve it and verify the resulting record in the corresponding PataPlug screen.
7. Open the memory control, save a harmless preference, and start a new conversation to check that it is included in the assistant context.


## Ride-hailing actions

Nenva can now help a signed-in customer prepare a ride request. It geocodes the pickup and destination in Kenya, calculates the same vehicle-based estimate as the ride API, and creates a pending approval card. The customer must select **Approve & do it** before the ride record is created. After approval, the normal ride matching process makes it visible to nearby approved drivers. Nenva can also read the signed-in user's ride history. Cash is currently the only supported ride payment method; Nenva must not describe ride M-Pesa as available.
