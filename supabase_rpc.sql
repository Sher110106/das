-- RPC function to complete a session and set completed_at server-side
create or replace function public.complete_session(
    p_session_id uuid,
    p_status text,
    p_total_actions integer,
    p_total_errors integer,
    p_pages_visited integer,
    p_avg_load_time_ms double precision
) returns setof public.sessions
language plpgsql
as $$
begin
    return query
    update public.sessions
    set status = p_status,
        completed_at = now(),
        total_actions = p_total_actions,
        total_errors = p_total_errors,
        pages_visited = p_pages_visited,
        avg_load_time_ms = p_avg_load_time_ms
    where id = p_session_id
    returning *;
end;
$$;

-- RPC function to atomically record a workflow execution
create or replace function public.record_workflow_execution(
    p_workflow_id uuid,
    p_success boolean
) returns setof public.workflows
language plpgsql
as $$
begin
    return query
    update public.workflows
    set execution_count = coalesce(execution_count, 0) + 1,
        success_count = coalesce(success_count, 0) + case when p_success then 1 else 0 end,
        updated_at = now()
    where id = p_workflow_id
    returning *;
end;
$$;
