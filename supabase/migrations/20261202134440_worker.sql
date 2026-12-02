-- Phase 1 3단계: 대표 PC 워커용 함수와 생존 신호
-- 모든 함수는 service_role만 실행한다. 워커가 하나뿐이라는 전제(대표 PC, 한 번에 한 곡).

alter table public.jobs add column files_deleted_at timestamptz;

-- ── 워커 생존 신호 (화면이 "처리기 꺼짐"을 보여 줄 때 씀) ──
create table public.worker_status (
  id int primary key check (id = 1),
  last_seen timestamptz not null default now()
);
insert into public.worker_status (id, last_seen) values (1, now());
revoke all on public.worker_status from anon, authenticated;
grant select on public.worker_status to authenticated;
alter table public.worker_status enable row level security;
create policy "worker_status_select_all" on public.worker_status
  for select to authenticated using (true);

-- ── 가장 오래된 대기 작업 하나를 가져온다 ──
create function public.claim_next_job()
returns setof public.jobs
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_id uuid;
begin
  select id into v_id from public.jobs
    where status = 'queued'
    order by created_at
    limit 1
    for update skip locked;
  if v_id is null then
    return;
  end if;
  return query
    update public.jobs set status = 'processing', started_at = now()
    where id = v_id
    returning *;
end;
$$;

-- ── 완료 ──
create function public.complete_job(p_job_id uuid, p_output_paths jsonb, p_report jsonb)
returns void
language sql
security definer
set search_path = ''
as $$
  update public.jobs
    set status = 'done', output_paths = p_output_paths, report = p_report, finished_at = now()
    where id = p_job_id and status = 'processing';
$$;

-- ── 실패 + 크레딧 환불 (processing인 작업만, 한 번만) ──
create function public.fail_job(p_job_id uuid, p_error text)
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_uid uuid;
begin
  update public.jobs
    set status = 'failed', error = p_error, finished_at = now()
    where id = p_job_id and status = 'processing'
    returning user_id into v_uid;
  if v_uid is null then
    return;
  end if;
  update public.profiles set credits = credits + 1 where id = v_uid;
  insert into public.credit_ledger (user_id, delta, reason, job_id) values (v_uid, 1, 'job_refund', p_job_id);
end;
$$;

-- ── 끊긴 작업 되돌리기 (워커 시작 시) ──
create function public.requeue_stale_jobs()
returns int
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_n int;
begin
  update public.jobs set status = 'queued', started_at = null where status = 'processing';
  get diagnostics v_n = row_count;
  return v_n;
end;
$$;

-- ── 24시간 지난 작업 ──
create function public.expired_jobs(p_limit int default 100)
returns setof public.jobs
language sql
security definer
set search_path = ''
as $$
  select * from public.jobs
    where expires_at < now() and files_deleted_at is null
    order by expires_at
    limit p_limit;
$$;

create function public.mark_files_deleted(p_job_id uuid)
returns void
language sql
security definer
set search_path = ''
as $$
  update public.jobs set files_deleted_at = now() where id = p_job_id;
$$;

-- ── 권한: service_role만 ──
revoke execute on function public.claim_next_job() from public, anon, authenticated;
revoke execute on function public.complete_job(uuid, jsonb, jsonb) from public, anon, authenticated;
revoke execute on function public.fail_job(uuid, text) from public, anon, authenticated;
revoke execute on function public.requeue_stale_jobs() from public, anon, authenticated;
revoke execute on function public.expired_jobs(int) from public, anon, authenticated;
revoke execute on function public.mark_files_deleted(uuid) from public, anon, authenticated;
grant execute on function public.claim_next_job() to service_role;
grant execute on function public.complete_job(uuid, jsonb, jsonb) to service_role;
grant execute on function public.fail_job(uuid, text) to service_role;
grant execute on function public.requeue_stale_jobs() to service_role;
grant execute on function public.expired_jobs(int) to service_role;
grant execute on function public.mark_files_deleted(uuid) to service_role;
grant select, update on public.worker_status to service_role;
