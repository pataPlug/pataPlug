-- PataPlug MVP expansion: provider details, map coordinates, reviews and message read receipts.
alter table public.users add column if not exists active boolean not null default true;
alter table public.listings add column if not exists latitude double precision;
alter table public.listings add column if not exists longitude double precision;
alter table public.messages add column if not exists read_at timestamptz;
create table if not exists public.provider_profiles(
 id bigserial primary key,
 user_id bigint not null unique references public.users(id) on delete cascade,
 business_name varchar(160) not null default '',
 bio text not null default '',
 phone varchar(30) not null default '',
 website varchar(255) not null default '',
 address varchar(255) not null default '',
 latitude double precision,
 longitude double precision,
 verified boolean not null default false,
 created_at timestamptz not null default now()
);
create table if not exists public.reviews(
 id bigserial primary key,
 listing_id bigint not null references public.listings(id) on delete cascade,
 customer_id bigint not null references public.users(id) on delete cascade,
 provider_id bigint not null references public.users(id) on delete cascade,
 order_id bigint references public.orders(id) on delete set null,
 booking_id bigint references public.bookings(id) on delete set null,
 rating integer not null check(rating between 1 and 5),
 comment text not null default '',
 created_at timestamptz not null default now(),
 constraint uq_review_listing_customer unique(listing_id,customer_id)
);
create index if not exists reviews_listing_idx on public.reviews(listing_id);
create index if not exists reviews_provider_idx on public.reviews(provider_id);
create index if not exists messages_recipient_unread_idx on public.messages(recipient_id,read_at);
