-- 축가(웨딩) 최소 버전 (대표 결정 2026-12-14, 계획서 docs/superpowers/plans/2026-12-14-wedding-mvp.md)
-- 1) 작업 종류에 'wedding' 추가: 엔진은 보컬 제거와 같고(Stem 없음), 화면·완성본만 다르다.
-- 2) render_requests: 편집 목록·키·가이드 크기로 완성본(본식용 MR WAV·MP3, 예비본, 연습용 가이드 MR)을 워커 CPU가 굽는다.
--    결과는 results/{uid}/{job}/wedding_*.{wav,mp3} — 작업 파일과 같은 폴더라 24시간 삭제 때 같이 지워진다.
-- 3) wedding_drafts: 고른 설정(키·편집)을 단계마다 저장해 창을 닫거나 새로고침해도 이어 한다.
-- 추가·확장만 한다. 기존 데이터는 건드리지 않는다.

alter table public.jobs drop constraint jobs_tool_check;
alter table public.jobs add constraint jobs_tool_check check (tool in ('mr', 'stem', 'wedding'));

create or replace function public.create_job(p_job_id uuid, p_input_path text, p_original_name text, p_tool text default 'mr', p_crowd boolean default false)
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
  if p_tool is null or p_tool not in ('mr', 'stem', 'wedding') then
    raise exception 'invalid_tool';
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
  -- 축가 작업은 관객 소리 지우기를 쓰지 않는다(라이선스 불명 모델을 유료 상품에서 뺌, 12-14)
  insert into public.jobs (id, user_id, original_name, input_path, tool, crowd)
    values (p_job_id, v_uid, p_original_name, p_input_path, p_tool,
            case when p_tool = 'wedding' then false else coalesce(p_crowd, false) end);
  return p_job_id;
end;
$$;

-- ── 완성본 굽기 요청 ──
create table public.render_requests (
  id bigint generated always as identity primary key,
  job_id uuid not null references public.jobs (id) on delete cascade,
  user_id uuid not null references auth.users (id) on delete cascade,
  edit jsonb not null,
  key int not null check (key between -6 and 6),
  guide_db real not null check (guide_db between -30 and -3),
  status text not null default 'queued' check (status in ('queued', 'processing', 'done', 'failed')),
  outputs jsonb,
  error text,
  created_at timestamptz not null default now(),
  started_at timestamptz,
  finished_at timestamptz,
  check (octet_length(edit::text) <= 4000)
);
create index render_requests_status_created_idx on public.render_requests (status, created_at);
create index render_requests_job_idx on public.render_requests (job_id, created_at desc);

revoke all on public.render_requests from anon, authenticated;
grant select on public.render_requests to authenticated;
alter table public.render_requests enable row level security;
create policy "render_requests_select_own" on public.render_requests
  for select to authenticated using (user_id = (select auth.uid()));
grant select, insert, update, delete on public.render_requests to service_role;

-- 사용자: 내 완료된 축가 작업의 완성본 굽기. 같은 작업에 굽는 중인 요청이 있으면 새로 만들지 않고 그것을 돌려준다.
create function public.request_render(p_job_id uuid, p_edit jsonb, p_key int, p_guide_db real default -12)
returns setof public.render_requests
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_uid uuid := (select auth.uid());
  v_id bigint;
begin
  if v_uid is null then
    raise exception 'not_authenticated';
  end if;
  if p_key is null or p_key < -6 or p_key > 6 then
    raise exception 'invalid_key';
  end if;
  if p_guide_db is null or p_guide_db < -30 or p_guide_db > -3 then
    raise exception 'invalid_guide_db';
  end if;
  if p_edit is null or jsonb_typeof(p_edit) <> 'object' or octet_length(p_edit::text) > 4000 then
    raise exception 'invalid_edit';
  end if;
  if not exists (
    select 1 from public.jobs j
      where j.id = p_job_id and j.user_id = v_uid and j.status = 'done' and j.tool = 'wedding'
        and j.files_deleted_at is null and j.expires_at > now()
  ) then
    raise exception 'not_your_job';
  end if;
  select r.id into v_id from public.render_requests r
    where r.job_id = p_job_id and r.status in ('queued', 'processing')
    order by r.created_at desc limit 1;
  if v_id is null then
    if (select count(*) from public.render_requests r where r.job_id = p_job_id) >= 30 then
      raise exception 'too_many_renders';
    end if;
    insert into public.render_requests (job_id, user_id, edit, key, guide_db)
      values (p_job_id, v_uid, p_edit, p_key, p_guide_db)
      returning id into v_id;
  end if;
  return query select * from public.render_requests r where r.id = v_id;
end;
$$;
revoke execute on function public.request_render(uuid, jsonb, int, real) from public, anon;
grant execute on function public.request_render(uuid, jsonb, int, real) to authenticated;

-- 워커: 가장 오래된 요청 하나. 10분 넘게 processing(워커 꺼짐)과 작업이 사라진 대기 요청은 먼저 failed로.
create function public.claim_next_render_request()
returns table (id bigint, job_id uuid, user_id uuid, edit jsonb, key int, guide_db real, mr_path text, vocals_path text)
language plpgsql
security definer
set search_path = ''
as $$
#variable_conflict use_column
declare
  v_id bigint;
begin
  update public.render_requests
    set status = 'failed', error = 'timeout', finished_at = now()
    where status = 'processing' and started_at < now() - interval '10 minutes';
  update public.render_requests r
    set status = 'failed', error = 'job_unavailable', finished_at = now()
    from public.jobs j
    where r.job_id = j.id and r.status = 'queued'
      and (j.status <> 'done' or j.files_deleted_at is not null or j.expires_at <= now());

  select r.id into v_id from public.render_requests r
    where r.status = 'queued'
    order by r.created_at
    limit 1
    for update skip locked;
  if v_id is null then
    return;
  end if;
  update public.render_requests set status = 'processing', started_at = now() where id = v_id;
  return query
    select r.id, r.job_id, r.user_id, r.edit, r.key, r.guide_db,
           coalesce(j.output_paths->>'mr_restored_wav', j.output_paths->>'mr_restored_flac', j.output_paths->>'mr_restored_mp3'),
           j.output_paths->>'vocals_mp3'
      from public.render_requests r join public.jobs j on j.id = r.job_id
      where r.id = v_id;
end;
$$;

create function public.complete_render_request(p_id bigint, p_outputs jsonb)
returns void
language sql
security definer
set search_path = ''
as $$
  update public.render_requests
    set status = 'done', outputs = p_outputs, error = null, finished_at = now()
    where id = p_id and status = 'processing';
$$;

create function public.fail_render_request(p_id bigint, p_error text)
returns void
language sql
security definer
set search_path = ''
as $$
  update public.render_requests
    set status = 'failed', error = left(p_error, 500), finished_at = now()
    where id = p_id and status = 'processing';
$$;

revoke execute on function public.claim_next_render_request() from public, anon, authenticated;
revoke execute on function public.complete_render_request(bigint, jsonb) from public, anon, authenticated;
revoke execute on function public.fail_render_request(bigint, text) from public, anon, authenticated;
grant execute on function public.claim_next_render_request() to service_role;
grant execute on function public.complete_render_request(bigint, jsonb) to service_role;
grant execute on function public.fail_render_request(bigint, text) to service_role;

-- ── 이어 하기용 설정 저장 ──
create table public.wedding_drafts (
  job_id uuid primary key references public.jobs (id) on delete cascade,
  user_id uuid not null references auth.users (id) on delete cascade,
  settings jsonb not null check (octet_length(settings::text) <= 4000),
  updated_at timestamptz not null default now()
);
revoke all on public.wedding_drafts from anon, authenticated;
grant select on public.wedding_drafts to authenticated;
alter table public.wedding_drafts enable row level security;
create policy "wedding_drafts_select_own" on public.wedding_drafts
  for select to authenticated using (user_id = (select auth.uid()));
grant select, insert, update, delete on public.wedding_drafts to service_role;

create function public.save_wedding_draft(p_job_id uuid, p_settings jsonb)
returns void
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
  if p_settings is null or jsonb_typeof(p_settings) <> 'object' or octet_length(p_settings::text) > 4000 then
    raise exception 'invalid_settings';
  end if;
  if not exists (select 1 from public.jobs j where j.id = p_job_id and j.user_id = v_uid and j.tool = 'wedding') then
    raise exception 'not_your_job';
  end if;
  insert into public.wedding_drafts (job_id, user_id, settings) values (p_job_id, v_uid, p_settings)
    on conflict (job_id) do update set settings = excluded.settings, updated_at = now();
end;
$$;
revoke execute on function public.save_wedding_draft(uuid, jsonb) from public, anon;
grant execute on function public.save_wedding_draft(uuid, jsonb) to authenticated;
