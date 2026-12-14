-- Vendor inventory. NULL means the listing is not stock-limited.
alter table public.listings add column if not exists stock_quantity integer;
do $$ begin
  if not exists(select 1 from pg_constraint where conname='listings_stock_nonnegative') then
    alter table public.listings add constraint listings_stock_nonnegative check(stock_quantity is null or stock_quantity>=0);
  end if;
end $$;
create index if not exists listings_vendor_stock_idx on public.listings(provider_id,available,stock_quantity);
