-- PataPlug first-party authentication.
-- Existing UUID identities and their foreign-key relationships are retained.
-- Supabase Auth is read only for this one-time data migration; the application
-- no longer calls the Supabase Auth HTTP API after this migration is applied.

create extension if not exists pgcrypto;

create table if not exists public.users (
    id uuid primary key default gen_random_uuid(),
    email text not null,
    full_name text not null default '',
    password_hash text,
    legacy_password_hash text,
    email_verified boolean not null default false,
    active boolean not null default true,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

-- Preserve existing Supabase UUIDs, confirmed-email state, profile names and
-- bcrypt password hashes. The API upgrades a legacy bcrypt hash to Argon2
-- after the account's next successful sign-in.
do $$
begin
    if to_regclass('auth.users') is not null then
        execute $copy$
            insert into public.users
                (id,email,full_name,legacy_password_hash,email_verified,created_at)
            select
                a.id,
                lower(a.email),
                coalesce(nullif(p.full_name,''), a.raw_user_meta_data->>'full_name', ''),
                nullif(a.encrypted_password,''),
                (a.email_confirmed_at is not null),
                coalesce(a.created_at,now())
            from auth.users a
            left join public.profiles p on p.id=a.id
            where a.email is not null
            on conflict(id) do update set
                email=excluded.email,
                full_name=case when public.users.full_name='' then excluded.full_name else public.users.full_name end,
                legacy_password_hash=coalesce(public.users.legacy_password_hash,excluded.legacy_password_hash),
                email_verified=public.users.email_verified or excluded.email_verified
        $copy$;
    end if;
end $$;

create unique index if not exists users_email_lower_unique on public.users(lower(email));
create index if not exists users_created_at_idx on public.users(created_at desc);

-- Replace every public foreign key to auth.users with a key to public.users.
-- UUID values are unchanged, so existing ownership, payment, order and event
-- records continue to point to the same account IDs.
do $$
declare
    fk record;
    definition text;
begin
    if to_regclass('auth.users') is not null then
        for fk in
            select con.oid, con.conname, ns.nspname as schema_name,
                   rel.relname as table_name,
                   pg_get_constraintdef(con.oid) as constraint_definition
            from pg_constraint con
            join pg_class rel on rel.oid=con.conrelid
            join pg_namespace ns on ns.oid=rel.relnamespace
            where con.contype='f'
              and con.confrelid=to_regclass('auth.users')
              and ns.nspname='public'
        loop
            definition := replace(fk.constraint_definition, 'REFERENCES auth.users', 'REFERENCES public.users');
            execute format('alter table %I.%I drop constraint %I',
                           fk.schema_name,fk.table_name,fk.conname);
            execute format('alter table %I.%I add constraint %I %s',
                           fk.schema_name,fk.table_name,fk.conname,definition);
        end loop;
    end if;
end $$;

-- The app now creates profiles itself; remove the Supabase Auth insert trigger.
do $$
begin
    if to_regclass('auth.users') is not null then
        execute 'drop trigger if exists on_auth_user_created on auth.users';
    end if;
end $$;
drop function if exists public.handle_new_user();

create table if not exists public.user_sessions (
    id text primary key,
    user_id uuid not null references public.users(id) on delete cascade,
    created_at timestamptz not null default now(),
    expires_at timestamptz not null,
    revoked_at timestamptz,
    source_ip text not null default 'unknown',
    user_agent text not null default ''
);
create index if not exists user_sessions_user_idx on public.user_sessions(user_id);
create index if not exists user_sessions_expiry_idx on public.user_sessions(expires_at);
create index if not exists user_sessions_revoked_idx on public.user_sessions(revoked_at);

alter table public.users enable row level security;
alter table public.user_sessions enable row level security;

-- Remove policies based on auth.uid(). Direct client access remains denied by
-- RLS (no anon/authenticated policies); trusted API access uses DATABASE_URL.
do $$
declare
    policy_row record;
begin
    for policy_row in
        select schemaname, tablename, policyname
        from pg_policies
        where schemaname='public'
    loop
        execute format('drop policy if exists %I on %I.%I',
                       policy_row.policyname,policy_row.schemaname,policy_row.tablename);
    end loop;
end $$;
