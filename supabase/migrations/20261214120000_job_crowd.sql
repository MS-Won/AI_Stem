-- 관객 소리 지우기(대표 결정 2026-12-14): 업로드할 때 고르는 선택 기능. 보컬 제거·악기 분리 둘 다.
-- 기본으로 켜지 않는 이유: 스튜디오 합창곡에서 복구한 합창까지 지울 수 있고, 곡 길이의 약 40% 시간이 더 든다(12-13 측정).
-- 예전 작업과 지금 웹(p_crowd 없이 부름)은 false. 기존 데이터는 건드리지 않는다.
alter table public.jobs add column crowd boolean not null default false;

drop function public.create_job(uuid, text, text, text);

create function public.create_job(p_job_id uuid, p_input_path text, p_original_name text, p_tool text default 'mr', p_crowd boolean default false)
returns uuid
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_uid uuid := auth.uid();
  v_credits int;
  v_beta boolean;
  v_active int;
begin
  if v_uid is null then
    raise exception 'not_authenticated';
  end if;
  if p_input_path is null
     or left(p_input_path, length(v_uid::text || '/' || p_job_id::text || '/input.'))
        <> v_uid::text || '/' || p_job_id::text || '/input.' then
    raise exception 'invalid_path';
  end if;
  if p_tool is null or p_tool not in ('mr', 'stem') then
    raise exception 'invalid_tool';
  end if;

  select credits into v_credits from public.profiles where id = v_uid for update;
  select count(*) into v_active from public.jobs where user_id = v_uid and status in ('queued', 'processing');
  if v_active >= 3 then
    raise exception 'too_many_active';
  end if;

  select beta into v_beta from public.app_flags where id = 1;
  if not coalesce(v_beta, false) then
    if v_credits is null or v_credits < 1 then
      raise exception 'no_credits';
    end if;
    update public.profiles set credits = credits - 1 where id = v_uid;
    insert into public.credit_ledger (user_id, delta, reason, job_id) values (v_uid, -1, 'job_charge', p_job_id);
  end if;
  -- 같은 p_job_id가 두 번 오면 여기서 pk 충돌 → 차감까지 전부 롤백
  insert into public.jobs (id, user_id, original_name, input_path, tool, crowd)
    values (p_job_id, v_uid, p_original_name, p_input_path, p_tool, coalesce(p_crowd, false));
  return p_job_id;
end;
$$;
revoke execute on function public.create_job(uuid, text, text, text, boolean) from public, anon;
grant execute on function public.create_job(uuid, text, text, text, boolean) to authenticated;
