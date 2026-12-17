-- Log Analyser initial Supabase Postgres schema

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  name text not null,
  email text not null,
  role text not null default 'Developer',
  default_skill_level text not null default 'Developer',
  auto_redact_secrets boolean not null default true,
  ollama_model text not null default 'llama3.2',
  created_at timestamptz not null default now()
);

create table if not exists public.incident_reports (
  id text primary key,
  user_id uuid references auth.users(id) on delete cascade,
  title text not null,
  app_name text not null,
  severity text not null,
  confidence text not null,
  health_score integer not null,
  summary_layer1 text not null,
  root_cause_layer2 text not null,
  cited_lines_layer3 jsonb not null default '[]'::jsonb,
  fix_steps jsonb not null default '[]'::jsonb,
  feedback text,
  created_at timestamptz not null default now()
);

create table if not exists public.feedback (
  id bigserial primary key,
  report_id text references public.incident_reports(id) on delete cascade,
  user_id uuid references auth.users(id) on delete set null,
  verdict text not null check (verdict in ('Yes', 'Partly', 'No')),
  created_at timestamptz not null default now()
);

alter table public.profiles enable row level security;
alter table public.incident_reports enable row level security;
alter table public.feedback enable row level security;

create policy "Users manage own profile" on public.profiles
  for all using (auth.uid() = id) with check (auth.uid() = id);

create policy "Users manage own reports" on public.incident_reports
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

create policy "Users manage own feedback" on public.feedback
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);
