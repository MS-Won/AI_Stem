-- MR 키 조절 (대표 승인 2026-12-08, 계획서 docs/superpowers/plans/2026-12-08-mr-key-change.md)
-- 결과 화면에서 반음(-6..+6, 0 제외)을 골라 요청하면 워커가 복구 MR로 키를 바꾼 MP3를
-- results/{uid}/{job}/mr_key_{p|m}{n}.mp3에 올린다. 같은 (작업, 반음)은 한 행뿐이라 이미 만든 키는 바로 준다.
-- Beta 동안 무료·무제한. 결제 도입 시 유료 기능 후보.
-- 추가만 한다(기존 표·함수·정책은 건드리지 않음).

create table public.key_requests (
  id bigint generated always as identity primary key,
  job_id uuid not null references public.jobs (id) on delete cascade,
  user_id uuid not null references auth.users (id) on delete cascade,
  semitones int not null check (semitones between -6 and 6 and semitones <> 0),
  status text not null default 'queued' check (status in ('queued', 'processing', 'done', 'failed')),
  output_path text,
  error text,
  created_at timestamptz not null default now(),
  started_at timestamptz,
  finished_at timestamptz,
  unique (job_id, semitones)
);
create index key_requests_status_created_idx on public.key_requests (status, created_at);

revoke all on public.key_requests from anon, authenticated;
grant select on public.key_requests to authenticated;
alter table public.key_requests enable row level security;
create policy "key_requests_select_own" on public.key_requests
  for select to authenticated using (user_id = (select auth.uid()));
grant select, insert, update, delete on public.key_requests to service_role;

-- ── 사용자: 내 완료 작업의 키 변환 요청 ──
-- 이미 있으면 그 행을 돌려준다(done이면 캐시). 실패했던 요청은 다시 대기열로.
create function public.request_key_change(p_job_id uuid, p_semitones int)
returns setof public.key_requests
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_uid uuid := (select auth.uid());
begin
  if v_uid is null then
    raise exception 'not_authenticated';
  end if;
  if p_semitones is null or p_semitones < -6 or p_semitones > 6 or p_semitones = 0 then
    raise exception 'invalid_semitones';
  end if;
  if not exists (
    select 1 from public.jobs j
      where j.id = p_job_id and j.user_id = v_uid and j.status = 'done'
        and j.files_deleted_at is null and j.expires_at > now()
  ) then
    raise exception 'not_your_job';
  end if;
  insert into public.key_requests as k (job_id, user_id, semitones)
    values (p_job_id, v_uid, p_semitones)
    on conflict (job_id, semitones) do update
      set status = 'queued', error = null, output_path = null,
          created_at = now(), started_at = null, finished_at = null
      where k.status = 'failed';
  return query
    select * from public.key_requests k where k.job_id = p_job_id and k.semitones = p_semitones;
end;
$$;
revoke execute on function public.request_key_change(uuid, int) from public, anon;
grant execute on function public.request_key_change(uuid, int) to authenticated;

-- ── 워커: 가장 오래된 키 요청 하나 ──
-- 먼저 정리: 10분 넘게 processing인 요청(워커 꺼짐)과 작업이 만료·삭제된 대기 요청은 failed로(다시 누르면 재시도).
create function public.claim_next_key_request()
returns table (id bigint, job_id uuid, user_id uuid, semitones int, source_path text)
language plpgsql
security definer
set search_path = ''
as $$
#variable_conflict use_column
declare
  v_id bigint;
begin
  update public.key_requests
    set status = 'failed', error = 'timeout', finished_at = now()
    where status = 'processing' and started_at < now() - interval '10 minutes';
  update public.key_requests k
    set status = 'failed', error = 'job_unavailable', finished_at = now()
    from public.jobs j
    where k.job_id = j.id and k.status = 'queued'
      and (j.status <> 'done' or j.files_deleted_at is not null or j.expires_at <= now());

  select k.id into v_id from public.key_requests k
    where k.status = 'queued'
    order by k.created_at
    limit 1
    for update skip locked;
  if v_id is null then
    return;
  end if;
  update public.key_requests set status = 'processing', started_at = now() where id = v_id;
  return query
    select k.id, k.job_id, k.user_id, k.semitones,
           coalesce(j.output_paths->>'mr_restored_wav', j.output_paths->>'mr_restored_flac', j.output_paths->>'mr_restored_mp3')
      from public.key_requests k join public.jobs j on j.id = k.job_id
      where k.id = v_id;
end;
$$;

create function public.complete_key_request(p_id bigint, p_output_path text)
returns void
language sql
security definer
set search_path = ''
as $$
  update public.key_requests
    set status = 'done', output_path = p_output_path, error = null, finished_at = now()
    where id = p_id and status = 'processing';
$$;

create function public.fail_key_request(p_id bigint, p_error text)
returns void
language sql
security definer
set search_path = ''
as $$
  update public.key_requests
    set status = 'failed', error = left(p_error, 500), finished_at = now()
    where id = p_id and status = 'processing';
$$;

revoke execute on function public.claim_next_key_request() from public, anon, authenticated;
revoke execute on function public.complete_key_request(bigint, text) from public, anon, authenticated;
revoke execute on function public.fail_key_request(bigint, text) from public, anon, authenticated;
grant execute on function public.claim_next_key_request() to service_role;
grant execute on function public.complete_key_request(bigint, text) to service_role;
grant execute on function public.fail_key_request(bigint, text) to service_role;

-- ── 관리 화면: 최근 7일 키 변환 수 ──
create function public.admin_key_requests()
returns table (total_7d int, done_7d int, failed_7d int)
language plpgsql
stable
security definer
set search_path = ''
as $$
begin
  if not exists (select 1 from public.admins a where a.user_id = (select auth.uid())) then
    raise exception 'not_admin';
  end if;
  return query
    select count(*)::int,
           (count(*) filter (where k.status = 'done'))::int,
           (count(*) filter (where k.status = 'failed'))::int
      from public.key_requests k
      where k.created_at >= now() - interval '7 days';
end;
$$;
revoke execute on function public.admin_key_requests() from public, anon;
grant execute on function public.admin_key_requests() to authenticated;
