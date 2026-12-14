-- Order payment lifecycle; vendors only fulfil orders confirmed as paid.
alter table public.orders add column if not exists payment_status text not null default 'unpaid'
  check(payment_status in ('unpaid','pending','paid','failed','refunded'));
alter table public.orders add column if not exists paid_at timestamptz;
create index if not exists orders_vendor_payment_idx on public.orders(vendor_id,payment_status,status,created_at desc);
