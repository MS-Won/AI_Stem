-- 4단계: 작업 화면에 "대기 N번째"를 보여 주기 위한 대기 순서.
-- 사용자는 남의 작업을 볼 수 없으므로(RLS) 개수만 돌려주는 함수로 연다.

create function public.queue_position(p_job_id uuid)
returns int
language plpgsql
stable
security definer
set search_path = ''
as $$
declare
  v_created timestamptz;
begin
  select created_at into v_created from public.jobs
    where id = p_job_id and user_id = (select auth.uid()) and status = 'queued';
  if v_created is null then
    return null;
  end if;
  return (
    select count(*)::int + 1 from public.jobs
      where status in ('queued', 'processing') and created_at < v_created
  );
end;
$$;

revoke execute on function public.queue_position(uuid) from public, anon;
grant execute on function public.queue_position(uuid) to authenticated;
