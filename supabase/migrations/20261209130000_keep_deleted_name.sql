-- 대표 요청(2026-12-09): 파일이 지워져도 관리 화면에서 무슨 곡이었는지 알 수 있게
-- '(삭제됨).mp3' 대신 '(삭제됨) 원래이름.mp3'로 남긴다.
-- 처리방침은 그동안 '원래 파일 이름 24시간 보관'을 약속했고, 변경은 시행 7일 전 고지가 원칙이므로
-- 개정 처리방침 시행일(2026-12-16 00:00 KST) 이후 올라온 작업에만 이름을 남긴다. 그 전 작업은 종전대로 지운다.
create or replace function public.mark_files_deleted(p_job_id uuid)
returns void
language sql
security definer
set search_path = ''
as $$
  update public.jobs
    set files_deleted_at = now(),
        original_name = case
          when created_at >= timestamptz '2026-12-16 00:00:00+09'
            then '(삭제됨) ' || original_name
          else '(삭제됨)' || coalesce(substring(original_name from '\.[A-Za-z0-9]{1,5}$'), '')
        end
    where id = p_job_id and files_deleted_at is null;
$$;
revoke execute on function public.mark_files_deleted(uuid) from public, anon, authenticated;
grant execute on function public.mark_files_deleted(uuid) to service_role;
