create table if not exists public.security_alerts (
  id bigserial primary key,
  user_id uuid references auth.users(id) on delete set null,
  rule_id text not null,
  severity text not null check (severity in ('Critical', 'High', 'Medium', 'Low')),
  source_ip text not null,
  username text not null,
  explanation text not null,
  fix text not null,
  evidence_lines jsonb not null default '[]'::jsonb,
  occurrence_count integer not null default 1,
  created_at timestamptz not null default now()
);

alter table public.security_alerts enable row level security;

create policy "Authenticated users can insert and read security alerts"
  on public.security_alerts
  for all
  using (auth.role() = 'authenticated')
  with check (auth.role() = 'authenticated');
