-- 유입 경로(첫 방문 UTM·referrer 도메인) 저장 + 관리 화면 외부 사용자 집계 (대표 결정 2026-12-06, 구현 12-08)
-- 웹이 첫 방문 때 쿠키(ll_src, 30일)에 남긴 utm_*·referrer 도메인을, 익명 사용자 생성·첫 작업 때 사용자에 한 번만 붙인다.
-- IP·전체 referrer 주소·검색어는 저장하지 않는다. 사용자가 지워지면 같이 지워진다(cascade).
-- 추가만 한다(기존 표·함수·정책은 건드리지 않음).

create table public.user_sources (
  user_id uuid primary key references auth.users (id) on delete cascade,
  utm_source text check (char_length(utm_source) <= 64),
  utm_medium text check (char_length(utm_medium) <= 64),
  utm_campaign text check (char_length(utm_campaign) <= 64),
  utm_content text check (char_length(utm_content) <= 64),
  utm_term text check (char_length(utm_term) <= 64),
  referrer_domain text check (char_length(referrer_domain) <= 64),
  landing_path text check (char_length(landing_path) <= 100),
  created_at timestamptz not null default now()
);

-- 사용자는 표에 직접 접근하지 못한다(쓰기는 아래 RPC로 본인 1회, 읽기는 관리자 RPC만).
revoke all on public.user_sources from anon, authenticated;
alter table public.user_sources enable row level security;
grant select, insert, update, delete on public.user_sources to service_role;

create function public._clean_token(p text, p_max int default 64)
returns text
language sql
immutable
set search_path = ''
as $$
  select nullif(left(regexp_replace(lower(coalesce(p, '')), '[^a-z0-9_.-]', '', 'g'), p_max), '');
$$;
revoke execute on function public._clean_token(text, int) from public, anon, authenticated;

-- ── 사용자: 내 첫 방문 경로 기록(이미 있으면 아무것도 안 함) ──
create function public.record_first_touch(
  p_source text, p_medium text, p_campaign text, p_content text, p_term text, p_ref text, p_landing text
)
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_uid uuid := (select auth.uid());
  v_source text := public._clean_token(p_source);
  v_medium text := public._clean_token(p_medium);
  v_campaign text := public._clean_token(p_campaign);
  v_ref text := public._clean_token(regexp_replace(lower(coalesce(p_ref, '')), '^www\.', ''));
  v_landing text := left(regexp_replace(split_part(coalesce(p_landing, '/'), '?', 1), '[^A-Za-z0-9/_.-]', '', 'g'), 100);
begin
  if v_uid is null then
    raise exception 'not_authenticated';
  end if;
  if v_source is null and v_medium is null and v_campaign is null and v_ref is null then
    return;
  end if;
  insert into public.user_sources (user_id, utm_source, utm_medium, utm_campaign, utm_content, utm_term, referrer_domain, landing_path)
    values (v_uid, v_source, v_medium, v_campaign, public._clean_token(p_content), public._clean_token(p_term), v_ref,
            case when v_landing like '/%' then v_landing else '/' end)
    on conflict (user_id) do nothing;
end;
$$;
revoke execute on function public.record_first_touch(text, text, text, text, text, text, text) from public, anon;
grant execute on function public.record_first_touch(text, text, text, text, text, text, text) to authenticated;

-- ── 내부 사용자: 관리자(대표) + 테스트 계정(@example.com: worker-test, verify 스크립트) ──
create function public._is_internal_user(p_uid uuid)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (select 1 from public.admins a where a.user_id = p_uid)
      or exists (select 1 from auth.users u where u.id = p_uid and coalesce(u.email, '') ilike '%@example.com');
$$;
revoke execute on function public._is_internal_user(uuid) from public, anon, authenticated;

-- ── 관리 화면: 최근 7일 외부 사용자·작업·키 변환 ──
-- 외부 사용자 = 최근 7일에 작업을 1건 이상 만든 내부 아닌 사용자.
create function public.admin_external()
returns table (users_7d int, jobs_7d int, keys_7d int)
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
    select
      (select count(distinct j.user_id)::int from public.jobs j
        where j.created_at >= now() - interval '7 days' and not public._is_internal_user(j.user_id)),
      (select count(*)::int from public.jobs j
        where j.created_at >= now() - interval '7 days' and not public._is_internal_user(j.user_id)),
      (select count(*)::int from public.key_requests k
        where k.created_at >= now() - interval '7 days' and not public._is_internal_user(k.user_id));
end;
$$;
revoke execute on function public.admin_external() from public, anon;
grant execute on function public.admin_external() to authenticated;

-- ── 관리 화면: 유입 경로별(외부 사용자만) ──
-- 경로 키 = utm_source, 없으면 'ref:도메인', 기록 없으면 'direct'.
-- new_7d: 최근 7일에 생긴 사용자(작업 안 한 방문자 포함), active_7d·jobs_7d: 최근 7일 작업, users_all·jobs_all: 전체 작업.
create function public.admin_sources()
returns table (source text, new_7d int, active_7d int, jobs_7d int, users_all int, jobs_all int)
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
    with ext as (
      select u.id, u.created_at,
             coalesce(s.utm_source, 'ref:' || s.referrer_domain, 'direct') as src
        from auth.users u
        left join public.user_sources s on s.user_id = u.id
        where not public._is_internal_user(u.id)
    ), j as (
      select e.src, e.id as uid, jb.created_at
        from ext e join public.jobs jb on jb.user_id = e.id
    )
    select x.src,
           (select count(*)::int from ext e where e.src = x.src and e.created_at >= now() - interval '7 days'),
           (select count(distinct j.uid)::int from j where j.src = x.src and j.created_at >= now() - interval '7 days'),
           (select count(*)::int from j where j.src = x.src and j.created_at >= now() - interval '7 days'),
           (select count(distinct j.uid)::int from j where j.src = x.src),
           (select count(*)::int from j where j.src = x.src)
      from (select distinct e.src from ext e) x
      order by 3 desc, 5 desc, 2 desc, 1;
end;
$$;
revoke execute on function public.admin_sources() from public, anon;
grant execute on function public.admin_sources() to authenticated;
