create extension if not exists pgcrypto;
create extension if not exists vector;

-- Sessions table
create table if not exists public.sessions (
    id uuid primary key default gen_random_uuid(),
    task_id text not null,
    steel_session_id text not null,
    status text default 'active',
    created_at timestamptz default now(),
    completed_at timestamptz,
    total_actions integer default 0,
    total_errors integer default 0,
    pages_visited integer default 0,
    avg_load_time_ms double precision
);

-- Actions table
create table if not exists public.actions (
    id uuid primary key default gen_random_uuid(),
    session_id uuid references public.sessions(id),
    action_name text not null,
    action_params jsonb,
    result text,
    step_number integer,
    timestamp timestamptz default now()
);

-- Anomalies table
create table if not exists public.anomalies (
    id uuid primary key default gen_random_uuid(),
    session_id uuid references public.sessions(id),
    anomaly_type text not null,
    severity text not null,
    page_url text,
    details jsonb,
    timestamp timestamptz default now()
);

-- Reports table
create table if not exists public.reports (
    id uuid primary key default gen_random_uuid(),
    session_id uuid references public.sessions(id),
    report jsonb not null,
    created_at timestamptz default now()
);

-- Workflows table
create table if not exists public.workflows (
    id uuid primary key default gen_random_uuid(),
    name text not null,
    description text,
    domain text not null,
    steps jsonb not null,
    execution_count integer default 0,
    success_count integer default 0,
    created_at timestamptz default now(),
    updated_at timestamptz default now(),
    embedding vector(1536)
);

-- Indexes
create index if not exists idx_sessions_task on public.sessions(task_id);
create index if not exists idx_actions_session on public.actions(session_id);
create index if not exists idx_anomalies_session on public.anomalies(session_id);
create index if not exists idx_anomalies_type on public.anomalies(anomaly_type);
create index if not exists idx_reports_session on public.reports(session_id);
create index if not exists idx_workflows_domain on public.workflows(domain);
