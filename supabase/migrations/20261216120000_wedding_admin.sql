-- 축가 관리 화면(/wedding/admin, 대표 요청 2026-12-16)
-- 1) pro_requests: 조정 화면의 Pro 편집 요청을 저장한다(답장받을 이메일·예식 날짜·그때 설정).
-- 2) admin_wedding_visits: /wedding 쪽 일별 방문자·페이지뷰(site_visits에서 경로로 거름).
-- 3) admin_pro_requests / admin_set_pro_status: 요청 목록과 처리 표시.

create table public.pro_requests (
  id bigint generated always as identity primary key,
  job_id uuid not null references public.jobs(id) on delete cascade,
  user_id uuid not null,
  body text not null check (char_length(body) between 1 and 1000),
  contact text not null check (char_length(contact) between 3 and 200),
  wedding_date date,
  settings jsonb,
  status text not null default 'new' check (status in ('new', 'done')),
  created_at timestamptz not null default now()
);
create index pro_requests_created_idx on public.pro_requests (created_at desc);
revoke all on public.pro_requests from anon, authenticated;
alter table public.pro_requests enable row level security;
grant select, insert, update, delete on public.pro_requests to service_role;

create function public.submit_pro_request(p_job_id uuid, p_body text, p_contact text, p_date date default null, p_settings jsonb default null)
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
  if coalesce(btrim(p_body), '') = '' or coalesce(btrim(p_contact), '') !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' then
    raise exception 'invalid_input';
  end if;
  if (select count(*) from public.pro_requests r where r.user_id = v_uid and r.created_at > now() - interval '1 day') >= 5 then
    raise exception 'too_many';
  end if;
  if p_settings is not null and octet_length(p_settings::text) > 4000 then
    p_settings := null;
  end if;
  insert into public.pro_requests (job_id, user_id, body, contact, wedding_date, settings)
    values (p_job_id, v_uid, left(btrim(p_body), 1000), left(btrim(p_contact), 200), p_date, p_settings);
end;
$$;
revoke execute on function public.submit_pro_request(uuid, text, text, date, jsonb) from public, anon;
grant execute on function public.submit_pro_request(uuid, text, text, date, jsonb) to authenticated;

create function public.admin_wedding_visits(p_days int default 30)
returns table (day date, visitors int, views int, renders int)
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
           and not exists (select 1 from public.admins a where a.user_id = r.user_id))::int
    from generate_series(v_from, v_today, interval '1 day') d
    order by 1 desc;
end;
$$;
revoke execute on function public.admin_wedding_visits(int) from public, anon;
grant execute on function public.admin_wedding_visits(int) to authenticated;

create function public.admin_pro_requests()
returns table (id bigint, created_at timestamptz, job_id uuid, original_name text, body text, contact text, wedding_date date, settings jsonb, status text)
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
    select r.id, r.created_at, r.job_id, j.original_name, r.body, r.contact, r.wedding_date, r.settings, r.status
      from public.pro_requests r join public.jobs j on j.id = r.job_id
      order by r.created_at desc limit 200;
end;
$$;
revoke execute on function public.admin_pro_requests() from public, anon;
grant execute on function public.admin_pro_requests() to authenticated;

create function public.admin_set_pro_status(p_id bigint, p_status text)
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  if not exists (select 1 from public.admins a where a.user_id = (select auth.uid())) then
    raise exception 'not_admin';
  end if;
  if p_status not in ('new', 'done') then
    raise exception 'invalid_status';
  end if;
  update public.pro_requests set status = p_status where id = p_id;
end;
$$;
revoke execute on function public.admin_set_pro_status(bigint, text) from public, anon;
grant execute on function public.admin_set_pro_status(bigint, text) to authenticated;
