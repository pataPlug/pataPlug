-- PataPlug production domain schema. Apply once in Supabase SQL Editor.
create extension if not exists pgcrypto;
create extension if not exists postgis;
create table if not exists public.service_records (
 id uuid primary key default gen_random_uuid(),
 service_key text not null check(service_key in ('pdrive','pfood','psend','pmart','ppay','pfix','pstay','pbook','pchat','pevents','phome','pwork','plearn','ptravel','phealth','nenva')),
 owner_id uuid not null references auth.users(id) on delete cascade,
 title text not null,
 description text,
 status text not null default 'received' check(status in ('received','accepted','in_progress','completed','cancelled')),
 metadata jsonb not null default '{}',
 created_at timestamptz not null default now(),
 updated_at timestamptz not null default now()
);
create index if not exists service_records_owner_idx on public.service_records(owner_id,service_key,created_at desc);
create table if not exists public.profiles (
 id uuid primary key references auth.users(id) on delete cascade,
 full_name text not null default '',
 phone text,
 role text not null default 'customer' check (role in ('customer','provider','rider','driver','vendor','business','admin')),
 avatar_url text,
 county text,
 created_at timestamptz not null default now(),
 updated_at timestamptz not null default now()
);
create table if not exists public.providers (
 id uuid primary key default gen_random_uuid(),
 owner_id uuid not null references auth.users(id) on delete cascade,
 service_key text not null check(service_key in ('pdrive','pfood','psend','pmart','pfix','pstay','pbook','pevents','phome','pwork','plearn','ptravel','phealth')),
 display_name text not null,
 description text,
 phone text,
 county text,
 location geography(point,4326),
 verified_at timestamptz,
 active boolean not null default true,
 created_at timestamptz not null default now()
);
create table if not exists public.listings (
 id uuid primary key default gen_random_uuid(),
 provider_id uuid not null references public.providers(id) on delete cascade,
 service_key text not null,
 title text not null,
 description text,
 category text,
 price_kes numeric(12,2),
 price_unit text not null default 'fixed',
 image_url text,
 available boolean not null default true,
 metadata jsonb not null default '{}',
 created_at timestamptz not null default now(),
 updated_at timestamptz not null default now()
);
create table if not exists public.service_requests (
 id uuid primary key default gen_random_uuid(),
 customer_id uuid not null references auth.users(id) on delete cascade,
 provider_id uuid references public.providers(id) on delete set null,
 listing_id uuid references public.listings(id) on delete set null,
 service_key text not null,
 request_type text not null default 'general',
 title text not null,
 description text,
 pickup_address text,
 destination_address text,
 scheduled_at timestamptz,
 status text not null default 'pending' check(status in ('pending','accepted','assigned','in_progress','completed','cancelled','rejected')),
 metadata jsonb not null default '{}',
 created_at timestamptz not null default now(),
 updated_at timestamptz not null default now()
);
create table if not exists public.orders (
 id uuid primary key default gen_random_uuid(),
 customer_id uuid not null references auth.users(id) on delete cascade,
 vendor_id uuid references public.providers(id) on delete set null,
 service_key text not null check(service_key in ('pfood','pmart')),
 status text not null default 'pending' check(status in ('pending','accepted','preparing','ready','dispatched','delivered','cancelled')),
 subtotal_kes numeric(12,2) not null default 0 check(subtotal_kes>=0),
 delivery_fee_kes numeric(12,2) not null default 0 check(delivery_fee_kes>=0),
 total_kes numeric(12,2) generated always as (subtotal_kes+delivery_fee_kes) stored,
 delivery_address text,
 notes text,
 created_at timestamptz not null default now()
);
create table if not exists public.order_items (
 id uuid primary key default gen_random_uuid(),
 order_id uuid not null references public.orders(id) on delete cascade,
 listing_id uuid references public.listings(id) on delete set null,
 title_snapshot text not null,
 quantity integer not null check(quantity>0),
 unit_price_kes numeric(12,2) not null check(unit_price_kes>=0)
);
create table if not exists public.rides (
 id uuid primary key default gen_random_uuid(),
 customer_id uuid not null references auth.users(id) on delete cascade,
 driver_id uuid references public.providers(id) on delete set null,
 pickup text not null,
 destination text not null,
 vehicle_type text not null check(vehicle_type in ('taxi','boda','tuk_tuk','car_hire')),
 status text not null default 'requested' check(status in ('requested','accepted','driver_arriving','in_progress','completed','cancelled')),
 fare_estimate_kes numeric(12,2),
 created_at timestamptz not null default now()
);
create table if not exists public.deliveries (
 id uuid primary key default gen_random_uuid(),
 customer_id uuid not null references auth.users(id) on delete cascade,
 courier_id uuid references public.providers(id) on delete set null,
 order_id uuid references public.orders(id) on delete set null,
 tracking_code text not null unique default ('PS-'||upper(substr(encode(gen_random_bytes(5),'hex'),1,10))),
 sender_name text not null,
 sender_phone text not null,
 recipient_name text not null,
 recipient_phone text not null,
 pickup_address text not null,
 delivery_address text not null,
 parcel_type text not null,
 instructions text,
 status text not null default 'created' check(status in ('created','assigned','picked_up','in_transit','out_for_delivery','delivered','failed','cancelled')),
 created_at timestamptz not null default now()
);
create table if not exists public.payment_intents (
 id uuid primary key default gen_random_uuid(),
 user_id uuid not null references auth.users(id) on delete cascade,
 order_id uuid references public.orders(id) on delete set null,
 amount_kes numeric(12,2) not null check(amount_kes>0),
 provider text not null default 'mpesa',
 provider_reference text,
 status text not null default 'created' check(status in ('created','pending','succeeded','failed','reversed')),
 idempotency_key text not null unique,
 created_at timestamptz not null default now()
);
create table if not exists public.conversations (
 id uuid primary key default gen_random_uuid(),
 created_by uuid not null references auth.users(id) on delete cascade,
 subject text,
 created_at timestamptz not null default now()
);
create table if not exists public.messages (
 id uuid primary key default gen_random_uuid(),
 conversation_id uuid not null references public.conversations(id) on delete cascade,
 sender_id uuid not null references auth.users(id) on delete cascade,
 body text not null check(length(body) between 1 and 10000),
 created_at timestamptz not null default now()
);
create table if not exists public.nenva_tasks (
 id uuid primary key default gen_random_uuid(),
 user_id uuid not null references auth.users(id) on delete cascade,
 prompt text not null,
 status text not null default 'queued' check(status in ('queued','running','awaiting_confirmation','completed','failed','cancelled')),
 result jsonb not null default '{}',
 created_at timestamptz not null default now()
);
create index if not exists listings_service_available_idx on public.listings(service_key,available);
create index if not exists requests_customer_created_idx on public.service_requests(customer_id,created_at desc);
create index if not exists deliveries_customer_idx on public.deliveries(customer_id,created_at desc);
create index if not exists orders_customer_idx on public.orders(customer_id,created_at desc);
create index if not exists nenva_user_idx on public.nenva_tasks(user_id,created_at desc);
alter table public.service_records enable row level security;
alter table public.profiles enable row level security;
alter table public.providers enable row level security;
alter table public.listings enable row level security;
alter table public.service_requests enable row level security;
alter table public.orders enable row level security;
alter table public.order_items enable row level security;
alter table public.rides enable row level security;
alter table public.deliveries enable row level security;
alter table public.payment_intents enable row level security;
alter table public.conversations enable row level security;
alter table public.messages enable row level security;
alter table public.nenva_tasks enable row level security;
do $$
declare t text;
begin
 foreach t in array array['profiles','providers','listings','service_requests','orders','order_items','rides','deliveries','payment_intents','conversations','messages','nenva_tasks'] loop
  execute format('drop policy if exists owner_access on public.%I',t);
 end loop;
end $$;
create policy service_records_owner on public.service_records for all to authenticated using(owner_id=auth.uid()) with check(owner_id=auth.uid());
create policy profile_self on public.profiles for all to authenticated using(id=auth.uid()) with check(id=auth.uid());
create policy providers_public_read on public.providers for select to anon,authenticated using(active=true);
create policy providers_owner_write on public.providers for all to authenticated using(owner_id=auth.uid()) with check(owner_id=auth.uid());
create policy listings_public_read on public.listings for select to anon,authenticated using(available=true);
create policy listings_owner_write on public.listings for all to authenticated using(provider_id in(select id from public.providers where owner_id=auth.uid())) with check(provider_id in(select id from public.providers where owner_id=auth.uid()));
drop policy if exists requests_customer_access on public.service_requests;
create policy requests_customer_select on public.service_requests for select to authenticated using(customer_id=auth.uid() or provider_id in(select id from public.providers where owner_id=auth.uid()));
create policy requests_customer_insert on public.service_requests for insert to authenticated with check(customer_id=auth.uid());
create policy requests_customer_update on public.service_requests for update to authenticated using(customer_id=auth.uid()) with check(customer_id=auth.uid());
create policy requests_provider_update on public.service_requests for update to authenticated using(provider_id in(select id from public.providers where owner_id=auth.uid())) with check(provider_id in(select id from public.providers where owner_id=auth.uid()));

drop policy if exists orders_customer_access on public.orders;
create policy orders_customer_select on public.orders for select to authenticated using(customer_id=auth.uid() or vendor_id in(select id from public.providers where owner_id=auth.uid()));
create policy orders_customer_insert on public.orders for insert to authenticated with check(customer_id=auth.uid());
create policy orders_customer_update on public.orders for update to authenticated using(customer_id=auth.uid()) with check(customer_id=auth.uid());
create policy orders_vendor_update on public.orders for update to authenticated using(vendor_id in(select id from public.providers where owner_id=auth.uid())) with check(vendor_id in(select id from public.providers where owner_id=auth.uid()));

drop policy if exists order_items_via_order on public.order_items;
create policy order_items_read_related on public.order_items for select to authenticated using(order_id in(select id from public.orders where customer_id=auth.uid() or vendor_id in(select id from public.providers where owner_id=auth.uid())));
create policy order_items_customer_insert on public.order_items for insert to authenticated with check(order_id in(select id from public.orders where customer_id=auth.uid()));

drop policy if exists rides_owner_access on public.rides;
create policy rides_related_read on public.rides for select to authenticated using(customer_id=auth.uid() or driver_id in(select id from public.providers where owner_id=auth.uid()));
create policy rides_customer_insert on public.rides for insert to authenticated with check(customer_id=auth.uid());
create policy rides_customer_update on public.rides for update to authenticated using(customer_id=auth.uid()) with check(customer_id=auth.uid());
create policy rides_driver_update on public.rides for update to authenticated using(driver_id in(select id from public.providers where owner_id=auth.uid())) with check(driver_id in(select id from public.providers where owner_id=auth.uid()));

drop policy if exists deliveries_owner_access on public.deliveries;
create policy deliveries_related_read on public.deliveries for select to authenticated using(customer_id=auth.uid() or courier_id in(select id from public.providers where owner_id=auth.uid()));
create policy deliveries_customer_insert on public.deliveries for insert to authenticated with check(customer_id=auth.uid());
create policy deliveries_customer_update on public.deliveries for update to authenticated using(customer_id=auth.uid()) with check(customer_id=auth.uid());
create policy deliveries_courier_update on public.deliveries for update to authenticated using(courier_id in(select id from public.providers where owner_id=auth.uid())) with check(courier_id in(select id from public.providers where owner_id=auth.uid()));

create policy payments_owner_access on public.payment_intents for all to authenticated using(user_id=auth.uid()) with check(user_id=auth.uid());
create policy conversations_owner_access on public.conversations for all to authenticated using(created_by=auth.uid()) with check(created_by=auth.uid());
create policy messages_conversation_access on public.messages for all to authenticated using(conversation_id in(select id from public.conversations where created_by=auth.uid())) with check(sender_id=auth.uid() and conversation_id in(select id from public.conversations where created_by=auth.uid()));
create policy nenva_owner_access on public.nenva_tasks for all to authenticated using(user_id=auth.uid()) with check(user_id=auth.uid());
