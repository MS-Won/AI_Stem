-- 방문자 집계(2026-12-11, 대표 요청 "admin에 총 방문자 수").
-- 날짜(KST)·경로별 합계만 저장한다. 사람을 구분하는 ID·IP·쿠키는 없다(브라우저 localStorage의 '마지막 방문 날짜'로 하루 1명).
create table public.site_visits (
  day date not null,
  path text not null check (char_length(path) <= 100),
  visitors int not null default 0,
  views int not null default 0,
  primary key (day, path)
);
revoke all on public.site_visits from anon, authenticated;
alter table public.site_visits enable row level security;
grant select, insert, update, delete on public.site_visits to service_role;

-- 누구나(익명 포함) 호출: 오늘 그 경로 페이지뷰 +1, 오늘 첫 방문이면 방문자 +1.
create function public.record_visit(p_path text, p_new boolean)
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_path text := left(regexp_replace(split_part(coalesce(p_path, '/'), '?', 1), '[^A-Za-z0-9/_.-]', '', 'g'), 100);
begin
  if v_path not like '/%' then
    v_path := '/';
  end if;
  insert into public.site_visits as s (day, path, visitors, views)
    values ((now() at time zone 'Asia/Seoul')::date, v_path, case when p_new then 1 else 0 end, 1)
    on conflict (day, path) do update
      set visitors = s.visitors + excluded.visitors, views = s.views + 1;
end;
$$;
revoke execute on function public.record_visit(text, boolean) from public;
grant execute on function public.record_visit(text, boolean) to anon, authenticated;

-- 관리 화면: 오늘·최근 7일·누적 방문자(하루 단위 합)와 누적 페이지뷰.
create function public.admin_visits()
returns table (today int, d7 int, total int, views_total int)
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
    select
      coalesce(sum(v.visitors) filter (where v.day = v_today), 0)::int,
      coalesce(sum(v.visitors) filter (where v.day > v_today - 7), 0)::int,
      coalesce(sum(v.visitors), 0)::int,
      coalesce(sum(v.views), 0)::int
    from public.site_visits v;
end;
$$;
revoke execute on function public.admin_visits() from public, anon;
grant execute on function public.admin_visits() to authenticated;

-- 관리 화면: 최근 7일 첫 페이지(그날 처음 들어온 경로)별 방문자·페이지뷰.
create function public.admin_visit_paths()
returns table (path text, visitors_7d int, views_7d int)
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
    select v.path, sum(v.visitors)::int, sum(v.views)::int
      from public.site_visits v
      where v.day > v_today - 7
      group by v.path
      order by 2 desc, 3 desc, 1
      limit 30;
end;
$$;
revoke execute on function public.admin_visit_paths() from public, anon;
grant execute on function public.admin_visit_paths() to authenticated;
