-- Phase 1 2단계: 사용자·크레딧·작업 스키마, RLS, Storage
-- 사용자는 테이블을 읽기만 한다. 쓰기는 트리거(가입 보너스)와 create_job RPC, 워커(service role)만 한다.

-- ── 테이블 ──────────────────────────────────────────────
create table public.profiles (
  id uuid primary key references auth.users (id) on delete cascade,
  credits int not null default 0 check (credits >= 0),
  created_at timestamptz not null default now()
);

create table public.credit_ledger (
  id bigint generated always as identity primary key,
  user_id uuid not null references auth.users (id) on delete cascade,
  delta int not null,
  reason text not null check (reason in ('signup_bonus', 'job_charge', 'job_refund', 'purchase')),
  job_id uuid,
  created_at timestamptz not null default now()
);
create index credit_ledger_user_idx on public.credit_ledger (user_id, created_at);

create table public.jobs (
  id uuid primary key,
  user_id uuid not null references auth.users (id) on delete cascade,
  status text not null default 'queued' check (status in ('queued', 'processing', 'done', 'failed')),
  original_name text not null,
  input_path text not null,
  output_paths jsonb,
  report jsonb,
  error text,
  created_at timestamptz not null default now(),
  started_at timestamptz,
  finished_at timestamptz,
  expires_at timestamptz not null default now() + interval '24 hours'
);
create index jobs_status_created_idx on public.jobs (status, created_at);
create index jobs_user_created_idx on public.jobs (user_id, created_at desc);

-- ── 권한: 기본 권한에 기대지 않고 명시한다 (읽기만) ───────
revoke all on public.profiles, public.credit_ledger, public.jobs from anon, authenticated;
grant select on public.profiles, public.credit_ledger, public.jobs to authenticated;

-- ── RLS: 본인 행 읽기만 ───────────────────────────────────
alter table public.profiles enable row level security;
alter table public.credit_ledger enable row level security;
alter table public.jobs enable row level security;

create policy "profiles_select_own" on public.profiles
  for select to authenticated using (id = (select auth.uid()));
create policy "credit_ledger_select_own" on public.credit_ledger
  for select to authenticated using (user_id = (select auth.uid()));
create policy "jobs_select_own" on public.jobs
  for select to authenticated using (user_id = (select auth.uid()));

-- ── 가입 시 무료 2곡 ─────────────────────────────────────
create function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  insert into public.profiles (id, credits) values (new.id, 2);
  insert into public.credit_ledger (user_id, delta, reason) values (new.id, 2, 'signup_bonus');
  return new;
end;
$$;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- ── 작업 생성 + 크레딧 차감 (한 트랜잭션) ─────────────────
create function public.create_job(p_job_id uuid, p_input_path text, p_original_name text)
returns uuid
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_uid uuid := auth.uid();
  v_credits int;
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
  if v_credits is null or v_credits < 1 then
    raise exception 'no_credits';
  end if;

  update public.profiles set credits = credits - 1 where id = v_uid;
  insert into public.credit_ledger (user_id, delta, reason, job_id) values (v_uid, -1, 'job_charge', p_job_id);
  -- 같은 p_job_id가 두 번 오면 여기서 pk 충돌 → 차감까지 전부 롤백
  insert into public.jobs (id, user_id, original_name, input_path)
    values (p_job_id, v_uid, p_original_name, p_input_path);
  return p_job_id;
end;
$$;

revoke execute on function public.create_job(uuid, text, text) from public, anon;
grant execute on function public.create_job(uuid, text, text) to authenticated;
revoke execute on function public.handle_new_user() from public, anon, authenticated;

-- ── Storage ──────────────────────────────────────────────
insert into storage.buckets (id, name, public, file_size_limit)
values ('uploads', 'uploads', false, 52428800),
       ('results', 'results', false, null)
on conflict (id) do nothing;

create policy "uploads_insert_own" on storage.objects
  for insert to authenticated
  with check (bucket_id = 'uploads' and (storage.foldername(name))[1] = (select auth.uid())::text);
create policy "uploads_select_own" on storage.objects
  for select to authenticated
  using (bucket_id = 'uploads' and (storage.foldername(name))[1] = (select auth.uid())::text);
create policy "uploads_delete_own" on storage.objects
  for delete to authenticated
  using (bucket_id = 'uploads' and (storage.foldername(name))[1] = (select auth.uid())::text);
create policy "results_select_own" on storage.objects
  for select to authenticated
  using (bucket_id = 'results' and (storage.foldername(name))[1] = (select auth.uid())::text);
