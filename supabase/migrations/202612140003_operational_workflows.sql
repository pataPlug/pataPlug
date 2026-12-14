-- Operational workflow foundations: driver/courier location, assignment and audit trails.
create extension if not exists pgcrypto;

create table if not exists public.provider_locations (
  provider_id uuid primary key references public.providers(id) on delete cascade,
  latitude double precision not null check(latitude between -90 and 90),
  longitude double precision not null check(longitude between -180 and 180),
  heading double precision,
  recorded_at timestamptz not null default now()
);
create table if not exists public.delivery_events (
  id uuid primary key default gen_random_uuid(),
  delivery_id uuid not null references public.deliveries(id) on delete cascade,
  actor_id uuid references auth.users(id) on delete set null,
  status text not null check(status in ('created','assigned','picked_up','in_transit','out_for_delivery','delivered','failed','cancelled')),
  note text,
  latitude double precision,
  longitude double precision,
  created_at timestamptz not null default now()
);
create table if not exists public.ride_events (
  id uuid primary key default gen_random_uuid(),
  ride_id uuid not null references public.rides(id) on delete cascade,
  actor_id uuid references auth.users(id) on delete set null,
  status text not null check(status in ('requested','accepted','driver_arriving','in_progress','completed','cancelled')),
  note text,
  latitude double precision,
  longitude double precision,
  created_at timestamptz not null default now()
);
create table if not exists public.order_events (
  id uuid primary key default gen_random_uuid(),
  order_id uuid not null references public.orders(id) on delete cascade,
  actor_id uuid references auth.users(id) on delete set null,
  status text not null check(status in ('pending','accepted','preparing','ready','dispatched','delivered','cancelled')),
  note text,
  created_at timestamptz not null default now()
);
create index if not exists delivery_events_delivery_idx on public.delivery_events(delivery_id,created_at);
create index if not exists ride_events_ride_idx on public.ride_events(ride_id,created_at);
create index if not exists order_events_order_idx on public.order_events(order_id,created_at);
alter table public.provider_locations enable row level security;
alter table public.delivery_events enable row level security;
alter table public.ride_events enable row level security;
alter table public.order_events enable row level security;

drop policy if exists provider_location_read on public.provider_locations;
create policy provider_location_read on public.provider_locations for select to authenticated
using(provider_id in(select id from public.providers where owner_id=auth.uid()));
drop policy if exists provider_location_write on public.provider_locations;
create policy provider_location_write on public.provider_locations for all to authenticated
using(provider_id in(select id from public.providers where owner_id=auth.uid()))
with check(provider_id in(select id from public.providers where owner_id=auth.uid()));

drop policy if exists delivery_event_read on public.delivery_events;
create policy delivery_event_read on public.delivery_events for select to authenticated
using(delivery_id in(select id from public.deliveries where customer_id=auth.uid() or courier_id in(select id from public.providers where owner_id=auth.uid())));
drop policy if exists ride_event_read on public.ride_events;
create policy ride_event_read on public.ride_events for select to authenticated
using(ride_id in(select id from public.rides where customer_id=auth.uid() or driver_id in(select id from public.providers where owner_id=auth.uid())));
drop policy if exists order_event_read on public.order_events;
create policy order_event_read on public.order_events for select to authenticated
using(order_id in(select id from public.orders where customer_id=auth.uid() or vendor_id in(select id from public.providers where owner_id=auth.uid())));

-- Record the initial lifecycle state for new transactional records.
create or replace function public.record_delivery_created() returns trigger language plpgsql security definer set search_path=public as $$
begin insert into public.delivery_events(delivery_id,actor_id,status) values(new.id,new.customer_id,new.status); return new; end; $$;
drop trigger if exists delivery_created_event on public.deliveries;
create trigger delivery_created_event after insert on public.deliveries for each row execute function public.record_delivery_created();

create or replace function public.record_ride_created() returns trigger language plpgsql security definer set search_path=public as $$
begin insert into public.ride_events(ride_id,actor_id,status) values(new.id,new.customer_id,new.status); return new; end; $$;
drop trigger if exists ride_created_event on public.rides;
create trigger ride_created_event after insert on public.rides for each row execute function public.record_ride_created();

create or replace function public.record_order_created() returns trigger language plpgsql security definer set search_path=public as $$
begin insert into public.order_events(order_id,actor_id,status) values(new.id,new.customer_id,new.status); return new; end; $$;
drop trigger if exists order_created_event on public.orders;
create trigger order_created_event after insert on public.orders for each row execute function public.record_order_created();
