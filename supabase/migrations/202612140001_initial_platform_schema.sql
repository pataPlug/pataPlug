-- PataPlug initial PostgreSQL schema. Apply through Supabase SQL Editor or Supabase CLI.
create extension if not exists pgcrypto;
create table if not exists public.profiles(id uuid primary key references auth.users(id) on delete cascade,full_name text,phone text,role text not null default 'customer' check(role in('customer','provider','business','admin')),county text,created_at timestamptz not null default now(),updated_at timestamptz not null default now());
create table if not exists public.service_records(id uuid primary key default gen_random_uuid(),service_key text not null check(service_key in('pdrive','pfood','psend','pmart','ppay','pfix','pstay','pbook','pchat','pevents','phome','pwork','plearn','ptravel','phealth','nenva')),owner_id uuid references auth.users(id) on delete set null,title text not null,description text,status text not null default 'received',metadata jsonb not null default '{}'::jsonb,created_at timestamptz not null default now(),updated_at timestamptz not null default now());
create index if not exists service_records_key_created_idx on public.service_records(service_key,created_at desc);
create index if not exists service_records_owner_idx on public.service_records(owner_id);
alter table public.profiles enable row level security;alter table public.service_records enable row level security;
create policy "Users read own profile" on public.profiles for select using(auth.uid()=id);
create policy "Users update own profile" on public.profiles for update using(auth.uid()=id) with check(auth.uid()=id);
create policy "Users read own records" on public.service_records for select using(auth.uid()=owner_id);
create policy "Users create own records" on public.service_records for insert with check(auth.uid()=owner_id);
