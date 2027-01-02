-- Tabella dei dati live. Da eseguire nel SQL Editor di Supabase.
create table if not exists public.readings (
    id         bigint generated always as identity primary key,
    plant_id   text        not null,
    moisture   integer     not null,
    pump_on    boolean     not null default false,
    created_at timestamptz not null default now(),
    unique (plant_id, created_at)
);

alter table public.readings enable row level security;

grant select, insert, delete on public.readings to service_role;

-- dashboard: sola lettura
revoke all on public.readings from anon, authenticated;
grant select on public.readings to anon;
drop policy if exists "dashboard read" on public.readings;
create policy "dashboard read" on public.readings for select to anon using (true);