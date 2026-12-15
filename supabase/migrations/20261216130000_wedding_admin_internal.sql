-- 축가 관리 화면 보강(대표 요청 2026-12-16)
-- 1) 내부 방문(대표 = 관리 화면을 연 브라우저, 개발 = localhost 테스트)을 손님 방문과 따로 센다.
--    예전에는 내부 방문을 아예 버렸다. 손님 숫자(site_visits)는 그대로 두고 internal_visits에 따로 쌓는다.
-- 2) 내부 브라우저의 사용자 번호를 internal_users에 남겨, 작업 목록에서 '내부 테스트'로 표시한다.
-- 3) admin_wedding_jobs: 축가 작업마다 곡 이름·길이·설정(키·빠르기·페이드·남긴 길이)·완성본·Pro 요청.

create table public.internal_visits (
  day date not null,
  path text not null check (char_length(path) <= 100),
  who text not null check (who in ('admin', 'dev')),
  views int not null default 0,
  primary key (day, path, who)
);
revoke all on public.internal_visits from anon, authenticated;
alter table public.internal_visits enable row level security;
grant select, insert, update, delete on public.internal_visits to service_role;

create table public.internal_users (
  user_id uuid primary key,
  who text not null check (who in ('admin', 'dev')),
  first_seen timestamptz not null default now()
);
revoke all on public.internal_users from anon, authenticated;
alter table public.internal_users enable row level security;
grant select, insert, update, delete on public.internal_users to service_role;

-- 이미 만든 테스트 작업(기획실이 12-16 로컬·실제 사이트에서 올린 것)의 사용자는 개발로 표시
insert into public.internal_users (user_id, who)
  select distinct j.user_id, 'dev' from public.jobs j
  where j.id in ('89351382-bd63-4296-aae3-e81f4deb0671', '3b2b60bc-4b4b-42d9-8a4b-a1d52192d28b', 'dc474f6e-e598-4e0c-9aaf-3ebc5bab80cd')
  on conflict do nothing;

create function public.record_internal_visit(p_path text, p_who text)
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_path text := left(regexp_replace(split_part(coalesce(p_path, '/'), '?', 1), '[^A-Za-z0-9/_.-]', '', 'g'), 100);
  v_who text := case when p_who = 'dev' then 'dev' else 'admin' end;
begin
  if v_path not like '/%' then
    v_path := '/';
  end if;
  insert into public.internal_visits as s (day, path, who, views)
    values ((now() at time zone 'Asia/Seoul')::date, v_path, v_who, 1)
    on conflict (day, path, who) do update set views = s.views + 1;
  if auth.uid() is not null then
    insert into public.internal_users (user_id, who) values (auth.uid(), v_who) on conflict do nothing;
  end if;
end;
$$;
revoke execute on function public.record_internal_visit(text, text) from public;
grant execute on function public.record_internal_visit(text, text) to anon, authenticated;

drop function public.admin_wedding_visits(int);
create function public.admin_wedding_visits(p_days int default 30)
returns table (day date, visitors int, views int, renders int, admin_views int, dev_views int)
language plpgsql
stable
security definer
set search_path = ''
as $$
declare
  v_today date := (now() at time zone 'Asia/Seoul')::date;
  v_from date := v_today - (greatest(1, least(coalesce(p_days, 30), 400)) - 1);
begin
  if not exists (select 1 from public.admins a where a.user_id = (select auth.uid())) then
    raise exception 'not_admin';
  end if;
  return query
    select d::date,
      coalesce((select sum(v.visitors) from public.site_visits v where v.day = d::date and v.path like '/wedding%'), 0)::int,
      coalesce((select sum(v.views) from public.site_visits v where v.day = d::date and v.path like '/wedding%'), 0)::int,
      (select count(*) from public.render_requests r
         where (r.created_at at time zone 'Asia/Seoul')::date = d::date
           and not exists (select 1 from public.admins a where a.user_id = r.user_id)
           and not exists (select 1 from public.internal_users i where i.user_id = r.user_id))::int,
      coalesce((select sum(i.views) from public.internal_visits i where i.day = d::date and i.path like '/wedding%' and i.who = 'admin'), 0)::int,
      coalesce((select sum(i.views) from public.internal_visits i where i.day = d::date and i.path like '/wedding%' and i.who = 'dev'), 0)::int
    from generate_series(v_from, v_today, interval '1 day') d
    order by 1 desc;
end;
$$;
revoke execute on function public.admin_wedding_visits(int) from public, anon;
grant execute on function public.admin_wedding_visits(int) to authenticated;

create function public.admin_wedding_jobs(p_limit int default 100)
returns table (
  id uuid, created_at timestamptz, status text, original_name text, duration_s numeric, error text,
  internal text, settings jsonb, renders int, last_render_status text, last_render_key int, pro_requests int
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
    select j.id, j.created_at, j.status, j.original_name, (j.report->>'duration_s')::numeric, j.error,
      case
        when exists (select 1 from public.admins a where a.user_id = j.user_id) then 'admin'
        else (select i.who from public.internal_users i where i.user_id = j.user_id)
      end,
      (select w.settings from public.wedding_drafts w where w.job_id = j.id),
      (select count(*) from public.render_requests r where r.job_id = j.id)::int,
      (select r.status from public.render_requests r where r.job_id = j.id order by r.created_at desc limit 1),
      (select r.key from public.render_requests r where r.job_id = j.id order by r.created_at desc limit 1),
      (select count(*) from public.pro_requests p where p.job_id = j.id)::int
    from public.jobs j
    where j.tool = 'wedding'
    order by j.created_at desc
    limit greatest(1, least(coalesce(p_limit, 100), 500));
end;
$$;
revoke execute on function public.admin_wedding_jobs(int) from public, anon;
grant execute on function public.admin_wedding_jobs(int) to authenticated;
