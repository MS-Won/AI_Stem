-- Beta 모드 (대표 결정 2026-12-03): 크레딧 무제한(동시 대기 3곡 제한), 품질 피드백, 대표용 이용 현황.

-- ── Beta 스위치 ──
create table public.app_flags (
  id int primary key check (id = 1),
  beta boolean not null default true
);
insert into public.app_flags (id, beta) values (1, true);
revoke all on public.app_flags from anon, authenticated;
grant select on public.app_flags to authenticated;
alter table public.app_flags enable row level security;
create policy "app_flags_select_all" on public.app_flags for select to authenticated using (true);
grant select, update on public.app_flags to service_role;

-- ── 관리자 (이용 현황을 볼 수 있는 사람) ──
create table public.admins (user_id uuid primary key references auth.users (id) on delete cascade);
revoke all on public.admins from anon, authenticated;
alter table public.admins enable row level security;
insert into public.admins (user_id) values ('546abeec-3c99-4940-8d5a-4968790ed08f');

-- ── 품질 피드백 ──
create table public.feedback (
  id bigint generated always as identity primary key,
  job_id uuid not null references public.jobs (id) on delete cascade,
  user_id uuid not null references auth.users (id) on delete cascade,
  rating text not null check (rating in ('good', 'bad')),
  comment text not null default '' check (char_length(comment) <= 1000),
  marks_s numeric[] not null default '{}' check (cardinality(marks_s) <= 20),
  created_at timestamptz not null default now()
);
create index feedback_job_idx on public.feedback (job_id);
revoke all on public.feedback from anon, authenticated;
grant select on public.feedback to authenticated;
alter table public.feedback enable row level security;
create policy "feedback_select_own" on public.feedback for select to authenticated using (user_id = (select auth.uid()));

create function public.submit_feedback(p_job_id uuid, p_rating text, p_comment text, p_marks numeric[])
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_uid uuid := auth.uid();
begin
  if v_uid is null then
    raise exception 'not_authenticated';
  end if;
  if not exists (select 1 from public.jobs where id = p_job_id and user_id = v_uid) then
    raise exception 'not_your_job';
  end if;
  insert into public.feedback (job_id, user_id, rating, comment, marks_s)
    values (p_job_id, v_uid, p_rating, coalesce(left(p_comment, 1000), ''), coalesce(p_marks, '{}'));
end;
$$;
revoke execute on function public.submit_feedback(uuid, text, text, numeric[]) from public, anon;
grant execute on function public.submit_feedback(uuid, text, text, numeric[]) to authenticated;

-- ── 작업 생성: Beta면 차감하지 않고, 동시 대기 3곡까지 ──
create or replace function public.create_job(p_job_id uuid, p_input_path text, p_original_name text)
returns uuid
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_uid uuid := auth.uid();
  v_credits int;
  v_beta boolean;
  v_active int;
begin
  if v_uid is null then
    raise exception 'not_authenticated';
  end if;
  if p_input_path is null
     or left(p_input_path, length(v_uid::text || '/' || p_job_id::text || '/input.'))
        <> v_uid::text || '/' || p_job_id::text || '/input.' then
    raise exception 'invalid_path';
  end if;

  select credits into v_credits from public.profiles where id = v_uid for update;
  select count(*) into v_active from public.jobs where user_id = v_uid and status in ('queued', 'processing');
  if v_active >= 3 then
    raise exception 'too_many_active';
  end if;

  select beta into v_beta from public.app_flags where id = 1;
  if not coalesce(v_beta, false) then
    if v_credits is null or v_credits < 1 then
      raise exception 'no_credits';
    end if;
    update public.profiles set credits = credits - 1 where id = v_uid;
    insert into public.credit_ledger (user_id, delta, reason, job_id) values (v_uid, -1, 'job_charge', p_job_id);
  end if;
  -- 같은 p_job_id가 두 번 오면 여기서 pk 충돌 → 차감까지 전부 롤백
  insert into public.jobs (id, user_id, original_name, input_path)
    values (p_job_id, v_uid, p_original_name, p_input_path);
  return p_job_id;
end;
$$;

-- ── 환불은 실제로 차감된 작업만 ──
create or replace function public.fail_job(p_job_id uuid, p_error text)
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
  if exists (select 1 from public.credit_ledger where job_id = p_job_id and reason = 'job_charge') then
    update public.profiles set credits = credits + 1 where id = v_uid;
    insert into public.credit_ledger (user_id, delta, reason, job_id) values (v_uid, 1, 'job_refund', p_job_id);
  end if;
end;
$$;

create or replace function public.requeue_stale_jobs()
returns int
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_n int := 0;
  r record;
begin
  for r in
    update public.jobs set attempts = attempts + 1
      where status = 'processing'
      returning id, user_id, attempts
  loop
    if r.attempts >= 2 then
      update public.jobs
        set status = 'failed', finished_at = now(),
            error = '처리 중 문제가 반복되어 중단했습니다. 크레딧은 돌려드렸습니다.'
        where id = r.id;
      if exists (select 1 from public.credit_ledger where job_id = r.id and reason = 'job_charge') then
        update public.profiles set credits = credits + 1 where id = r.user_id;
        insert into public.credit_ledger (user_id, delta, reason, job_id) values (r.user_id, 1, 'job_refund', r.id);
      end if;
    else
      update public.jobs set status = 'queued', started_at = null where id = r.id;
      v_n := v_n + 1;
    end if;
  end loop;
  return v_n;
end;
$$;

revoke execute on function public.fail_job(uuid, text) from public, anon, authenticated;
revoke execute on function public.requeue_stale_jobs() from public, anon, authenticated;
grant execute on function public.fail_job(uuid, text) to service_role;
grant execute on function public.requeue_stale_jobs() to service_role;

-- ── 대표용 이용 현황 ──
create function public.admin_jobs(p_limit int default 200)
returns table (
  id uuid,
  created_at timestamptz,
  status text,
  original_name text,
  is_anonymous boolean,
  email text,
  user_id uuid,
  duration_s numeric,
  process_s numeric,
  choir int,
  residual int,
  error text,
  feedback jsonb
)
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
    select j.id, j.created_at, j.status, j.original_name,
           coalesce(u.is_anonymous, false), u.email::text, j.user_id,
           (j.report->>'duration_s')::numeric,
           (select sum(v::numeric) from jsonb_each_text(coalesce(j.report->'timings_s', '{}'::jsonb)) as t(k, v)),
           (select count(*)::int from jsonb_array_elements(coalesce(j.report->'sections', '[]'::jsonb)) s where s->>'kind' = 'choir'),
           jsonb_array_length(coalesce(j.report->'residual_spans', '[]'::jsonb)),
           j.error,
           (select jsonb_agg(jsonb_build_object('rating', f.rating, 'comment', f.comment, 'marks', f.marks_s, 'at', f.created_at) order by f.created_at)
              from public.feedback f where f.job_id = j.id)
      from public.jobs j
      left join auth.users u on u.id = j.user_id
      order by j.created_at desc
      limit greatest(1, least(p_limit, 1000));
end;
$$;
revoke execute on function public.admin_jobs(int) from public, anon;
grant execute on function public.admin_jobs(int) to authenticated;
