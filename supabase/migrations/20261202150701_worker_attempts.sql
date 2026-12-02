-- 3단계 리뷰 반영: 워커를 죽이는 파일이 대기열을 영원히 막지 않게 한다.
-- 처리 중 끊긴 작업은 한 번만 다시 대기열로 보내고, 두 번째로 끊기면 실패 + 크레딧 환불.

alter table public.jobs add column attempts int not null default 0;

create or replace function public.requeue_stale_jobs()
returns int
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_n int := 0;
  r record;
begin
  for r in
    update public.jobs set attempts = attempts + 1
      where status = 'processing'
      returning id, user_id, attempts
  loop
    if r.attempts >= 2 then
      update public.jobs
        set status = 'failed', finished_at = now(),
            error = '처리 중 문제가 반복되어 중단했습니다. 크레딧은 돌려드렸습니다.'
        where id = r.id;
      update public.profiles set credits = credits + 1 where id = r.user_id;
      insert into public.credit_ledger (user_id, delta, reason, job_id) values (r.user_id, 1, 'job_refund', r.id);
    else
      update public.jobs set status = 'queued', started_at = null where id = r.id;
      v_n := v_n + 1;
    end if;
  end loop;
  return v_n;
end;
$$;

revoke execute on function public.requeue_stale_jobs() from public, anon, authenticated;
grant execute on function public.requeue_stale_jobs() to service_role;

-- 운영 점검(검증 스크립트의 사전 조건, 상태 조회)용 읽기. 쓰기는 여전히 RPC만.
grant select on public.jobs to service_role;
