-- 관리 화면 통합(/admin, 대표 요청 2026-12-16)
-- Lab·Wedding을 한 화면에서: 전체 현황(오늘·누적 방문자·작업, 읽지 않은 요청), 서비스별 그래프·유입 경로·작업 목록,
-- 요청사항(Pro)·피드백(Lab·Wedding). 테스트 계정(대표·기획실) 작업은 '(test)'로 표시한다.
-- 파일이 지워져도 파일 이름은 그대로 둔다(상태에 '삭제'로 표시). 12-16 이전 작업은 처리방침대로 이름이 이미 지워졌다.

-- 테스트 사용자: 관리자, @example.com(worker-test), 내부 브라우저(internal_users)
create function public._is_test_user(p_uid uuid)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select public._is_internal_user(p_uid)
      or exists (select 1 from public.internal_users i where i.user_id = p_uid);
$$;
revoke execute on function public._is_test_user(uuid) from public, anon, authenticated;

create function public._service_tools(p_service text)
returns text[]
language sql
immutable
as $$
  select case when p_service = 'wedding' then array['wedding'] else array['mr', 'stem'] end;
$$;

create function public._service_path(p_service text, p_path text)
returns boolean
language sql
immutable
as $$
  select case when p_service = 'wedding' then p_path like '/wedding%' else p_path not like '/wedding%' end;
$$;

-- 파일을 지워도 이름은 남긴다(개정 처리방침 시행 12-16 00:00 KST 이후 작업). 그 전 작업은 종전대로 지운다.
create or replace function public.mark_files_deleted(p_job_id uuid)
returns void
language sql
security definer
set search_path = ''
as $$
  update public.jobs
    set files_deleted_at = now(),
        original_name = case
          when created_at >= timestamptz '2026-12-16 00:00:00+09' then original_name
          else '(삭제됨)' || coalesce(substring(original_name from '\.[A-Za-z0-9]{1,5}$'), '')
        end
    where id = p_job_id and files_deleted_at is null;
$$;
revoke execute on function public.mark_files_deleted(uuid) from public, anon, authenticated;
grant execute on function public.mark_files_deleted(uuid) to service_role;
-- 이미 '(삭제됨) 이름'으로 바뀐 12-16 이후 작업은 원래 이름으로 되돌린다
update public.jobs set original_name = substring(original_name from 7)
  where original_name like '(삭제됨) %' and created_at >= timestamptz '2026-12-16 00:00:00+09';

create function public.admin_overview()
returns table (
  lab_visitors_today int, wedding_visitors_today int, lab_jobs_today int, wedding_jobs_today int,
  lab_visitors_all int, wedding_visitors_all int, lab_jobs_all int, wedding_jobs_all int, unread_requests int
)
language plpgsql
stable
security definer
set search_path = ''
as $$
declare
  v_today date := (now() at time zone 'Asia/Seoul')::date;
begin
  if not exists (select 1 from public.admins a where a.user_id = (select auth.uid())) then
    raise exception 'not_admin';
  end if;
  return query
    with j as (
      select jb.tool, (jb.created_at at time zone 'Asia/Seoul')::date as d
        from public.jobs jb where not public._is_test_user(jb.user_id)
    )
    select
      coalesce((select sum(v.visitors) from public.site_visits v where v.day = v_today and v.path not like '/wedding%'), 0)::int,
      coalesce((select sum(v.visitors) from public.site_visits v where v.day = v_today and v.path like '/wedding%'), 0)::int,
      (select count(*) from j where j.d = v_today and j.tool <> 'wedding')::int,
      (select count(*) from j where j.d = v_today and j.tool = 'wedding')::int,
      coalesce((select sum(v.visitors) from public.site_visits v where v.path not like '/wedding%'), 0)::int,
      coalesce((select sum(v.visitors) from public.site_visits v where v.path like '/wedding%'), 0)::int,
      (select count(*) from j where j.tool <> 'wedding')::int,
      (select count(*) from j where j.tool = 'wedding')::int,
      (select count(*) from public.pro_requests p where p.status = 'new' and not public._is_test_user(p.user_id))::int;
end;
$$;
revoke execute on function public.admin_overview() from public, anon;
grant execute on function public.admin_overview() to authenticated;

-- 서비스별 일별 그래프(admin_daily와 같은 모양)
create function public.admin_service_daily(p_service text, p_days int default 365)
returns table (day date, source text, visitors int, views int, new_users int, jobs int)
language plpgsql
stable
security definer
set search_path = ''
as $$
declare
  v_today date := (now() at time zone 'Asia/Seoul')::date;
  v_from date := v_today - (greatest(1, least(coalesce(p_days, 365), 400)) - 1);
  v_tools text[] := public._service_tools(p_service);
begin
  if not exists (select 1 from public.admins a where a.user_id = (select auth.uid())) then
    raise exception 'not_admin';
  end if;
  return query
    with ext as (
      select u.id, public._source_group(s.utm_source, s.referrer_domain) as src
        from auth.users u
        left join public.user_sources s on s.user_id = u.id
        where not public._is_test_user(u.id)
    ), sj as (
      select jb.user_id, jb.created_at, e.src,
             row_number() over (partition by jb.user_id order by jb.created_at) as n
        from public.jobs jb join ext e on e.id = jb.user_id
        where jb.tool = any(v_tools)
    ), x as (
      select v.day as d, v.source as src, v.visitors as vi, v.views as vw, 0 as nu, 0 as jb
        from public.site_visits v where v.day >= v_from and public._service_path(p_service, v.path)
      union all
      select (sj.created_at at time zone 'Asia/Seoul')::date, sj.src, 0, 0, case when sj.n = 1 then 1 else 0 end, 1
        from sj where (sj.created_at at time zone 'Asia/Seoul')::date >= v_from
    )
    select x.d, x.src, sum(x.vi)::int, sum(x.vw)::int, sum(x.nu)::int, sum(x.jb)::int
      from x group by x.d, x.src order by x.d, x.src;
end;
$$;
revoke execute on function public.admin_service_daily(text, int) from public, anon;
grant execute on function public.admin_service_daily(text, int) to authenticated;

-- 서비스별 유입 경로: 누적 사용자·누적 작업만
create function public.admin_service_sources(p_service text)
returns table (source text, users_all int, jobs_all int)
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
    select public._source_group(s.utm_source, s.referrer_domain), count(distinct jb.user_id)::int, count(*)::int
      from public.jobs jb
      left join public.user_sources s on s.user_id = jb.user_id
      where jb.tool = any(public._service_tools(p_service)) and not public._is_test_user(jb.user_id)
      group by 1 order by 3 desc;
end;
$$;
revoke execute on function public.admin_service_sources(text) from public, anon;
grant execute on function public.admin_service_sources(text) to authenticated;

-- 서비스별 작업 목록
create function public.admin_service_jobs(p_service text, p_limit int default 300)
returns table (
  id uuid, created_at timestamptz, user_label text, is_test boolean, tool text, status text, original_name text,
  files_deleted boolean, error text, settings jsonb, renders int, pro_requests int, key_changes int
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
    select j.id, j.created_at,
      coalesce(nullif(u.email, ''), '익명 ' || left(j.user_id::text, 6)),
      public._is_test_user(j.user_id),
      j.tool, j.status, j.original_name, j.files_deleted_at is not null, j.error,
      (select w.settings from public.wedding_drafts w where w.job_id = j.id),
      (select count(*) from public.render_requests r where r.job_id = j.id)::int,
      (select count(*) from public.pro_requests p where p.job_id = j.id)::int,
      (select count(*) from public.key_requests k where k.job_id = j.id)::int
    from public.jobs j
    left join auth.users u on u.id = j.user_id
    where j.tool = any(public._service_tools(p_service))
    order by j.created_at desc
    limit greatest(1, least(coalesce(p_limit, 300), 1000));
end;
$$;
revoke execute on function public.admin_service_jobs(text, int) from public, anon;
grant execute on function public.admin_service_jobs(text, int) to authenticated;

-- 요청사항(Pro): 남은 기한 = 파일 보관 끝(expires_at)
drop function public.admin_pro_requests();
create function public.admin_pro_requests()
returns table (id bigint, created_at timestamptz, job_id uuid, original_name text, body text, contact text,
  settings jsonb, status text, expires_at timestamptz, is_test boolean)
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
    select r.id, r.created_at, r.job_id, j.original_name, r.body, r.contact, r.settings, r.status, j.expires_at,
      public._is_test_user(r.user_id)
      from public.pro_requests r join public.jobs j on j.id = r.job_id
      order by (r.status = 'done'), r.created_at desc limit 200;
end;
$$;
revoke execute on function public.admin_pro_requests() from public, anon;
grant execute on function public.admin_pro_requests() to authenticated;

-- Lab 피드백(결과 화면의 좋음/아쉬움·의견)
create function public.admin_lab_feedback()
returns table (id bigint, created_at timestamptz, job_id uuid, original_name text, tool text, rating text, comment text, is_test boolean)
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
    select f.id, f.created_at, f.job_id, j.original_name, j.tool, f.rating, f.comment, public._is_test_user(f.user_id)
      from public.feedback f join public.jobs j on j.id = f.job_id
      order by f.created_at desc limit 300;
end;
$$;
revoke execute on function public.admin_lab_feedback() from public, anon;
grant execute on function public.admin_lab_feedback() to authenticated;
