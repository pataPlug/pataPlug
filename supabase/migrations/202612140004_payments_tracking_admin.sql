-- PPay Daraja audit fields, customer tracking indexes and administrative read policies.
alter table public.payment_intents add column if not exists phone_number text;
alter table public.payment_intents add column if not exists merchant_request_id text;
alter table public.payment_intents add column if not exists checkout_request_id text;
alter table public.payment_intents add column if not exists result_code text;
alter table public.payment_intents add column if not exists result_desc text;
alter table public.payment_intents add column if not exists updated_at timestamptz not null default now();
create unique index if not exists payment_intents_checkout_unique on public.payment_intents(checkout_request_id) where checkout_request_id is not null;
create table if not exists public.mpesa_transactions (
 id uuid primary key default gen_random_uuid(),
 payment_intent_id uuid not null references public.payment_intents(id) on delete restrict,
 receipt_number text not null unique,
 phone_number text,
 amount_kes numeric(12,2),
 transaction_date text,
 raw_callback jsonb not null default '{}'::jsonb,
 created_at timestamptz not null default now()
);
create index if not exists mpesa_transactions_payment_idx on public.mpesa_transactions(payment_intent_id);
alter table public.mpesa_transactions enable row level security;
drop policy if exists mpesa_transaction_owner_read on public.mpesa_transactions;
create policy mpesa_transaction_owner_read on public.mpesa_transactions for select to authenticated
using(payment_intent_id in(select id from public.payment_intents where user_id=auth.uid()));
create index if not exists provider_locations_recorded_idx on public.provider_locations(recorded_at desc);
create index if not exists deliveries_customer_created_idx on public.deliveries(customer_id,created_at desc);
create index if not exists rides_customer_created_idx on public.rides(customer_id,created_at desc);
