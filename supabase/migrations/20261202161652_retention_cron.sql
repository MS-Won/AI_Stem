-- 대표 결정(2026-12-03)
-- 4) 만료 파일 삭제를 대표 PC 워커와 함께 서버 예약 작업에서도 돌린다(PC가 꺼져 있어도 24시간 약속을 지키기 위해).
-- 6) 연구용 기록은 원래 파일 이름을 빼고 1년 보관한다.

-- 파일을 지웠다고 표시할 때 원래 파일 이름도 지운다(확장자만 남김)
create or replace function public.mark_files_deleted(p_job_id uuid)
returns void
language sql
security definer
set search_path = ''
as $$
  update public.jobs
    set files_deleted_at = now(),
        original_name = '(삭제됨)' || coalesce(substring(original_name from '\.[A-Za-z0-9]{1,5}$'), '')
    where id = p_job_id;
$$;
revoke execute on function public.mark_files_deleted(uuid) from public, anon, authenticated;
grant execute on function public.mark_files_deleted(uuid) to service_role;

-- 1년 지난 기록 정리(피드백은 jobs 삭제에 따라 함께 지워짐). 파일이 아직 남은 작업은 건드리지 않는다.
create function public.purge_old_jobs()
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
  return v_n;
end;
$$;
revoke execute on function public.purge_old_jobs() from public, anon, authenticated;
grant execute on function public.purge_old_jobs() to service_role;

-- 서버 예약 작업: 매시 17분에 정리 함수(Edge Function cleanup-expired)를 부른다.
-- 함수는 이미 만료된 것만 지우므로 누가 불러도 결과가 같다(JWT 검증 없음).
create extension if not exists pg_cron;
create extension if not exists pg_net;
select cron.schedule(
  'cleanup-expired-hourly',
  '17 * * * *',
  $$ select net.http_post(
       url := 'https://mlsdwlotrsvzzlqsgivl.supabase.co/functions/v1/cleanup-expired',
       headers := '{"Content-Type": "application/json"}'::jsonb,
       body := '{}'::jsonb
     ) $$
);
