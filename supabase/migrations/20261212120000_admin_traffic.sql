-- 관리 화면 개편(2026-12-12, 대표 요청)
-- 1) 유입 그래프: 방문 합계에 유입 경로 묶음(source)을 더하고, 일별·경로별 방문자·페이지뷰·새 사용자·작업을 한 번에 준다.
-- 2) 작업 목록에 작업 종류(tool: mr/stem)를 보인다.

-- ── 유입 경로 묶음(웹 src/lib/traffic.ts groupOf와 같은 규칙) ──
create function public._source_group(p_utm text, p_ref text)
returns text
language sql
immutable
set search_path = ''
as $$
  with v as (select coalesce(nullif(lower(p_utm), ''), nullif(lower(p_ref), '')) as s)
  select case
    when s is null then 'direct'
    when s ~ 'youtube|youtu\.be' then 'youtube'
    when s ~ 'google' then 'google'
    when s ~ 'naver' then 'naver'
    when s ~ 'huggingface' then 'huggingface'
    when s ~ 'reddit' then 'reddit'
    when s ~ 'producthunt' then 'producthunt'
    else 'other'
  end from v;
$$;
revoke execute on function public._source_group(text, text) from public, anon, authenticated;

-- ── 방문 합계에 경로 묶음 ──
alter table public.site_visits add column source text not null default 'direct' check (char_length(source) <= 32);
alter table public.site_visits drop constraint site_visits_pkey;
alter table public.site_visits add primary key (day, path, source);

drop function public.record_visit(text, boolean);
-- 예전 화면(p_path, p_new만 보냄)도 그대로 동작하도록 p_src·p_ref는 기본값 null.
create function public.record_visit(p_path text, p_new boolean, p_src text default null, p_ref text default null)
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_path text := left(regexp_replace(split_part(coalesce(p_path, '/'), '?', 1), '[^A-Za-z0-9/_.-]', '', 'g'), 100);
  v_src text := public._source_group(public._clean_token(p_src), public._clean_token(p_ref));
begin
  if v_path not like '/%' then
    v_path := '/';
  end if;
  insert into public.site_visits as s (day, path, source, visitors, views)
    values ((now() at time zone 'Asia/Seoul')::date, v_path, v_src, case when p_new then 1 else 0 end, 1)
    on conflict (day, path, source) do update
      set visitors = s.visitors + excluded.visitors, views = s.views + 1;
end;
$$;
revoke execute on function public.record_visit(text, boolean, text, text) from public;
grant execute on function public.record_visit(text, boolean, text, text) to anon, authenticated;

-- ── 관리 화면: 일별·경로별 방문자·페이지뷰·새 사용자·작업(외부 사용자만) ──
create function public.admin_daily(p_days int default 90)
returns table (day date, source text, visitors int, views int, new_users int, jobs int)
language plpgsql
stable
security definer
set search_path = ''
as $$
declare
  v_today date := (now() at time zone 'Asia/Seoul')::date;
  v_from date := v_today - (greatest(1, least(coalesce(p_days, 90), 400)) - 1);
begin
  if not exists (select 1 from public.admins a where a.user_id = (select auth.uid())) then
    raise exception 'not_admin';
  end if;
  return query
    with ext as (
      select u.id, (u.created_at at time zone 'Asia/Seoul')::date as d,
             public._source_group(s.utm_source, s.referrer_domain) as src
        from auth.users u
        left join public.user_sources s on s.user_id = u.id
        where not public._is_internal_user(u.id)
    ), x as (
      select v.day as d, v.source as src, v.visitors as vi, v.views as vw, 0 as nu, 0 as jb
        from public.site_visits v where v.day >= v_from
      union all
      select e.d, e.src, 0, 0, 1, 0 from ext e where e.d >= v_from
      union all
      select (j.created_at at time zone 'Asia/Seoul')::date, e.src, 0, 0, 0, 1
        from public.jobs j join ext e on e.id = j.user_id
        where (j.created_at at time zone 'Asia/Seoul')::date >= v_from
    )
    select x.d, x.src, sum(x.vi)::int, sum(x.vw)::int, sum(x.nu)::int, sum(x.jb)::int
      from x group by x.d, x.src order by x.d, x.src;
end;
$$;
revoke execute on function public.admin_daily(int) from public, anon;
grant execute on function public.admin_daily(int) to authenticated;

-- ── 작업 목록에 작업 종류 ──
drop function public.admin_jobs(int);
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
  feedback jsonb,
  tool text,
  key_changes int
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
              from public.feedback f where f.job_id = j.id),
           j.tool,
           (select count(*)::int from public.key_requests k where k.job_id = j.id)
      from public.jobs j
      left join auth.users u on u.id = j.user_id
      order by j.created_at desc
      limit greatest(1, least(p_limit, 1000));
end;
$$;
revoke execute on function public.admin_jobs(int) from public, anon;
grant execute on function public.admin_jobs(int) to authenticated;
