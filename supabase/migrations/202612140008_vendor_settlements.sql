-- Vendor settlement ledger. This records what is owed; it does not initiate a B2C payout.
create table if not exists public.platform_settings (
 id boolean primary key default true check(id=true),
 platform_fee_percent numeric(5,2) not null default 0 check(platform_fee_percent between 0 and 30),
 updated_at timestamptz not null default now()
);
insert into public.platform_settings(id) values(true) on conflict(id) do nothing;
create table if not exists public.vendor_settlements (
 id uuid primary key default gen_random_uuid(),
 order_id uuid not null unique references public.orders(id) on delete restrict,
 vendor_id uuid not null references public.providers(id) on delete restrict,
 gross_kes numeric(12,2) not null check(gross_kes>=0),
 platform_fee_kes numeric(12,2) not null check(platform_fee_kes>=0),
 net_kes numeric(12,2) not null check(net_kes>=0),
 status text not null default 'pending' check(status in ('pending','paid','failed','held')),
 payout_reference text,
 created_at timestamptz not null default now(),
 updated_at timestamptz not null default now()
);
create index if not exists vendor_settlements_vendor_status_idx on public.vendor_settlements(vendor_id,status,created_at desc);
alter table public.platform_settings enable row level security;
alter table public.vendor_settlements enable row level security;
create policy vendor_settlement_owner_read on public.vendor_settlements for select to authenticated
using(vendor_id in(select id from public.providers where owner_id=auth.uid()));
