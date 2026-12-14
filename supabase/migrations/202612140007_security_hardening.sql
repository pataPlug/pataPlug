-- Restrict direct Supabase client writes. Sensitive mutations are performed by the authenticated API.
drop policy if exists service_records_owner on public.service_records;
create policy service_records_owner_read on public.service_records for select to authenticated using(owner_id=auth.uid());

drop policy if exists profile_self on public.profiles;
create policy profile_self_read on public.profiles for select to authenticated using(id=auth.uid());
create policy profile_self_insert on public.profiles for insert to authenticated with check(id=auth.uid() and role='customer');
create policy profile_self_update on public.profiles for update to authenticated using(id=auth.uid()) with check(id=auth.uid());

drop policy if exists providers_owner_write on public.providers;
create policy providers_owner_read on public.providers for select to authenticated using(owner_id=auth.uid());

drop policy if exists listings_owner_write on public.listings;
create policy listings_owner_read on public.listings for select to authenticated using(provider_id in(select id from public.providers where owner_id=auth.uid()));

drop policy if exists requests_customer_select on public.service_requests;
drop policy if exists requests_customer_insert on public.service_requests;
drop policy if exists requests_customer_update on public.service_requests;
drop policy if exists requests_provider_update on public.service_requests;
create policy requests_related_read on public.service_requests for select to authenticated using(customer_id=auth.uid() or provider_id in(select id from public.providers where owner_id=auth.uid()));

drop policy if exists orders_customer_select on public.orders;
drop policy if exists orders_customer_insert on public.orders;
drop policy if exists orders_customer_update on public.orders;
drop policy if exists orders_vendor_update on public.orders;
create policy orders_related_read on public.orders for select to authenticated using(customer_id=auth.uid() or vendor_id in(select id from public.providers where owner_id=auth.uid()));

drop policy if exists order_items_read_related on public.order_items;
drop policy if exists order_items_customer_insert on public.order_items;
create policy order_items_related_read on public.order_items for select to authenticated using(order_id in(select id from public.orders where customer_id=auth.uid() or vendor_id in(select id from public.providers where owner_id=auth.uid())));

drop policy if exists rides_related_read on public.rides;
drop policy if exists rides_customer_insert on public.rides;
drop policy if exists rides_customer_update on public.rides;
drop policy if exists rides_driver_update on public.rides;
create policy rides_related_read on public.rides for select to authenticated using(customer_id=auth.uid() or driver_id in(select id from public.providers where owner_id=auth.uid()));

drop policy if exists deliveries_related_read on public.deliveries;
drop policy if exists deliveries_customer_insert on public.deliveries;
drop policy if exists deliveries_customer_update on public.deliveries;
drop policy if exists deliveries_courier_update on public.deliveries;
create policy deliveries_related_read on public.deliveries for select to authenticated using(customer_id=auth.uid() or courier_id in(select id from public.providers where owner_id=auth.uid()));

drop policy if exists payments_owner_access on public.payment_intents;
create policy payments_owner_read on public.payment_intents for select to authenticated using(user_id=auth.uid());

drop policy if exists conversations_owner_access on public.conversations;
create policy conversations_owner_read on public.conversations for select to authenticated using(created_by=auth.uid());

drop policy if exists messages_conversation_access on public.messages;
create policy messages_related_read on public.messages for select to authenticated using(conversation_id in(select id from public.conversations where created_by=auth.uid()));

drop policy if exists nenva_owner_access on public.nenva_tasks;
create policy nenva_owner_read on public.nenva_tasks for select to authenticated using(user_id=auth.uid());

-- Prevent profile role changes even if a broad update policy is added later.
create or replace function public.guard_profile_role() returns trigger language plpgsql security definer set search_path=public as $$
begin
  if current_user not in ('postgres','service_role','supabase_admin') then
    if tg_op='INSERT' then new.role:='customer';
    elsif new.role is distinct from old.role then raise exception 'Profile role changes require trusted server access'; end if;
  end if;
  return new;
end; $$;
drop trigger if exists guard_profile_role_trigger on public.profiles;
create trigger guard_profile_role_trigger before insert or update on public.profiles for each row execute function public.guard_profile_role();

-- Prevent user-controlled payment state changes through the Supabase client.
create or replace function public.guard_payment_state() returns trigger language plpgsql security definer set search_path=public as $$
begin
  if current_user not in ('postgres','service_role','supabase_admin') then
    if tg_op='INSERT' then new.status:='created'; new.provider:='mpesa'; new.provider_reference:=null;
    elsif new.status is distinct from old.status or new.provider_reference is distinct from old.provider_reference or new.amount_kes is distinct from old.amount_kes or new.user_id is distinct from old.user_id then
      raise exception 'Payment state is controlled by PataPlug server';
    end if;
  end if;
  return new;
end; $$;
drop trigger if exists guard_payment_state_trigger on public.payment_intents;
create trigger guard_payment_state_trigger before insert or update on public.payment_intents for each row execute function public.guard_payment_state();

-- A customer cannot create a paid order or alter its payment totals directly.
create or replace function public.guard_order_payment_state() returns trigger language plpgsql security definer set search_path=public as $$
begin
  if current_user not in ('postgres','service_role','supabase_admin') then
    if tg_op='INSERT' then new.payment_status:='unpaid'; new.paid_at:=null;
    elsif new.payment_status is distinct from old.payment_status or new.paid_at is distinct from old.paid_at or
      new.customer_id is distinct from old.customer_id or new.vendor_id is distinct from old.vendor_id or
      new.subtotal_kes is distinct from old.subtotal_kes or new.delivery_fee_kes is distinct from old.delivery_fee_kes then
      raise exception 'Order payment and ownership fields are controlled by PataPlug server';
    end if;
  end if;
  return new;
end; $$;
drop trigger if exists guard_order_payment_state_trigger on public.orders;
create trigger guard_order_payment_state_trigger before insert or update on public.orders for each row execute function public.guard_order_payment_state();

-- Operational event histories are readable only by the related customer or provider.
drop policy if exists delivery_event_read on public.delivery_events;
create policy delivery_event_read on public.delivery_events for select to authenticated
using(delivery_id in(select id from public.deliveries where customer_id=auth.uid() or courier_id in(select id from public.providers where owner_id=auth.uid())));
drop policy if exists ride_event_read on public.ride_events;
create policy ride_event_read on public.ride_events for select to authenticated
using(ride_id in(select id from public.rides where customer_id=auth.uid() or driver_id in(select id from public.providers where owner_id=auth.uid())));
drop policy if exists order_event_read on public.order_events;
create policy order_event_read on public.order_events for select to authenticated
using(order_id in(select id from public.orders where customer_id=auth.uid() or vendor_id in(select id from public.providers where owner_id=auth.uid())));
