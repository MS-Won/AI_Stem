-- 대표 요청(2026-12-03): 내 작업 목록에서 대기·처리 중인 작업을 취소할 수 있게 한다.
-- 취소하면 상태를 canceled로 바꾸고 크레딧을 돌려주고, 파일은 바로 정리 대상이 되게 expires_at을 지금으로 당긴다.
-- 처리 중이면 워커가 단계 사이에서 job_is_canceled로 확인하고 멈춘다(complete/fail은 processing만 바꾸므로 덮어쓰지 않는다).

alter table public.jobs drop constraint jobs_status_check;
alter table public.jobs add constraint jobs_status_check
  check (status in ('queued', 'processing', 'done', 'failed', 'canceled'));

create function public.cancel_job(p_job_id uuid)
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_uid uuid := (select auth.uid());
begin
  if v_uid is null then
    raise exception 'not_authenticated';
  end if;
  update public.jobs
    set status = 'canceled', finished_at = now(), expires_at = now()
    where id = p_job_id and user_id = v_uid and status in ('queued', 'processing');
  if not found then
    raise exception 'not_cancelable';
  end if;
  -- 낸 크레딧이 있고 아직 돌려주지 않았으면 한 번만 돌려준다
  if exists (select 1 from public.credit_ledger where job_id = p_job_id and reason = 'job_charge')
     and not exists (select 1 from public.credit_ledger where job_id = p_job_id and reason = 'job_refund') then
    update public.profiles set credits = credits + 1 where id = v_uid;
    insert into public.credit_ledger (user_id, delta, reason, job_id) values (v_uid, 1, 'job_refund', p_job_id);
  end if;
end;
$$;
revoke execute on function public.cancel_job(uuid) from public, anon;
grant execute on function public.cancel_job(uuid) to authenticated;

-- 워커가 처리 중에 취소됐는지 확인한다(service_role은 jobs를 직접 읽지 않는다).
create function public.job_is_canceled(p_job_id uuid)
returns boolean
language sql
security definer
set search_path = ''
as $$
  select exists (select 1 from public.jobs where id = p_job_id and status = 'canceled');
$$;
revoke execute on function public.job_is_canceled(uuid) from public, anon, authenticated;
grant execute on function public.job_is_canceled(uuid) to service_role;
