-- 품질 분석 1단계 (설계 docs/superpowers/specs/2026-12-03-quality-data-analysis-design.md, 계획 docs/superpowers/plans/2026-12-04-quality-analytics-stage1.md)
-- 대표 결정(2026-12-04): 분석 기록은 사용자 정보와 끊는다.
--   user_id·job_id 등 사용자에 이어지는 키를 두지 않고, 파일 이름도 두지 않는다. 음원은 보관하지 않는다.
--   시각도 날짜(서울)만 남겨 작업 완료 시각으로 짝짓기 어렵게 한다.

create table public.job_analysis (
  id uuid primary key default gen_random_uuid(),
  schema_version int not null default 1,
  created_on date not null default (now() at time zone 'Asia/Seoul')::date,
  file_info jsonb not null default '{}'::jsonb,
  quality jsonb not null default '{}'::jsonb
);
create index job_analysis_created_on_idx on public.job_analysis (created_on);
revoke all on public.job_analysis from anon, authenticated;
alter table public.job_analysis enable row level security;
-- 정책 없음: 사용자·익명은 읽기·쓰기 모두 불가. 쓰기는 워커 RPC, 읽기는 관리자 RPC로만.

-- 워커(service_role)만 저장한다. 작업 번호를 받지 않는다.
create function public.save_analysis(p_schema_version int, p_file_info jsonb, p_quality jsonb)
returns void
language sql
security definer
set search_path = ''
as $$
  insert into public.job_analysis (schema_version, file_info, quality)
    values (coalesce(p_schema_version, 1), coalesce(p_file_info, '{}'::jsonb), coalesce(p_quality, '{}'::jsonb));
$$;
revoke execute on function public.save_analysis(int, jsonb, jsonb) from public, anon, authenticated;
grant execute on function public.save_analysis(int, jsonb, jsonb) to service_role;

-- 관리 화면 /admin/quality: 관리자만. p_days가 null이면 전체.
create function public.admin_quality(p_days int default 30)
returns table (created_on date, schema_version int, file_info jsonb, quality jsonb)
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
    select a.created_on, a.schema_version, a.file_info, a.quality
      from public.job_analysis a
      where p_days is null or a.created_on >= (now() at time zone 'Asia/Seoul')::date - p_days
      order by a.created_on desc
      limit 5000;
end;
$$;
revoke execute on function public.admin_quality(int) from public, anon;
grant execute on function public.admin_quality(int) to authenticated;

-- 1년 정리: jobs와 이어져 있지 않으므로 날짜 기준으로 함께 지운다(매시 cleanup-expired가 부름).
create or replace function public.purge_old_jobs()
returns int
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_n int;
begin
  delete from public.jobs
    where created_at < now() - interval '365 days' and files_deleted_at is not null;
  get diagnostics v_n = row_count;
  delete from public.job_analysis
    where created_on < (now() at time zone 'Asia/Seoul')::date - 365;
  return v_n;
end;
$$;
revoke execute on function public.purge_old_jobs() from public, anon, authenticated;
grant execute on function public.purge_old_jobs() to service_role;
