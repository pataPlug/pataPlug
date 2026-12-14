-- PataPlug ride-hailing: customer ride requests, driver onboarding and live availability.
create table if not exists public.ride_driver_profiles (
  id bigserial primary key,
  user_id bigint not null unique references public.users(id) on delete cascade,
  phone varchar(30) not null default '',
  vehicle_type varchar(20) not null,
  vehicle_make varchar(100) not null default '',
  vehicle_model varchar(100) not null default '',
  vehicle_color varchar(50) not null default '',
  plate_number varchar(30) not null unique,
  licence_number varchar(80) not null default '',
  county varchar(100) not null default '',
  verification_status varchar(20) not null default 'pending',
  is_online boolean not null default false,
  latitude double precision,
  longitude double precision,
  location_updated_at timestamptz,
  rating double precision not null default 5.0,
  completed_rides integer not null default 0,
  created_at timestamptz not null default now()
);
create index if not exists ride_driver_online_idx on public.ride_driver_profiles(verification_status,is_online,vehicle_type);
create table if not exists public.rides (
  id bigserial primary key,
  customer_id bigint not null references public.users(id),
  driver_id bigint references public.users(id),
  vehicle_type varchar(20) not null,
  pickup_address varchar(255) not null,
  pickup_latitude double precision not null,
  pickup_longitude double precision not null,
  destination_address varchar(255) not null,
  destination_latitude double precision not null,
  destination_longitude double precision not null,
  distance_km double precision not null,
  estimated_fare numeric(12,2) not null,
  final_fare numeric(12,2),
  payment_method varchar(20) not null default 'cash',
  payment_status varchar(20) not null default 'unpaid',
  status varchar(24) not null default 'requested',
  customer_note text not null default '',
  requested_at timestamptz not null default now(),
  accepted_at timestamptz,
  started_at timestamptz,
  completed_at timestamptz,
  cancelled_at timestamptz
);
create index if not exists rides_customer_idx on public.rides(customer_id,requested_at desc);
create index if not exists rides_driver_idx on public.rides(driver_id,requested_at desc);
create index if not exists rides_matching_idx on public.rides(status,vehicle_type,requested_at);
