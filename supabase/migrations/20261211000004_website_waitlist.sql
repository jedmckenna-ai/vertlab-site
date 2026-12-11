create table if not exists public.website_waitlist (
 email text primary key check (length(email) <= 254),
 created_at timestamptz not null default now(),
 source text not null default 'homepage',
 consent_version text not null default 'launch-email-v1'
);
alter table public.website_waitlist enable row level security;
revoke all on public.website_waitlist from anon, authenticated;
grant select,insert on public.website_waitlist to service_role;
