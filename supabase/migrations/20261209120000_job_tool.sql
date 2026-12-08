-- 대표 요청(2026-12-09): 내 작업 목록에서 MR 분리로 만든 작업인지 악기 분리(Stem)로 만든 작업인지 보이게 한다.
-- 처리 내용은 같다(모든 작업이 복구 MR + 4트랙). 사용자가 어느 메뉴에서 시작했는지만 남긴다. 예전 작업은 'mr'.
alter table public.jobs add column tool text not null default 'mr' check (tool in ('mr', 'stem'));

drop function public.create_job(uuid, text, text);

create function public.create_job(p_job_id uuid, p_input_path text, p_original_name text, p_tool text default 'mr')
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
  insert into public.jobs (id, user_id, original_name, input_path, tool)
    values (p_job_id, v_uid, p_original_name, p_input_path, p_tool);
  return p_job_id;
end;
$$;
revoke execute on function public.create_job(uuid, text, text, text) from public, anon;
grant execute on function public.create_job(uuid, text, text, text) to authenticated;
