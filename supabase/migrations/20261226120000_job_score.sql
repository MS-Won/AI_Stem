-- Ladida Score 독립 진입(대표 12-26, 설계 docs/superpowers/specs/2026-12-26-score-own-entry-design.md)
-- 작업 종류에 'score'(피아노 악보) 추가. 엔진은 악기 분리와 같은 모델을 쓰되 악보에 필요한 트랙만 만든다.
-- 악보 작업은 관객 소리 지우기를 쓰지 않는다(축가와 같게 false 고정). 추가·확장만 한다.

alter table public.jobs drop constraint jobs_tool_check;
alter table public.jobs add constraint jobs_tool_check check (tool in ('mr', 'stem', 'wedding', 'score'));

create or replace function public.create_job(p_job_id uuid, p_input_path text, p_original_name text, p_tool text default 'mr', p_crowd boolean default false)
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
  if p_tool is null or p_tool not in ('mr', 'stem', 'wedding', 'score') then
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
  -- 축가·악보 작업은 관객 소리 지우기를 쓰지 않는다(축가 12-14, 악보 12-26)
  insert into public.jobs (id, user_id, original_name, input_path, tool, crowd)
    values (p_job_id, v_uid, p_original_name, p_input_path, p_tool,
            case when p_tool in ('wedding', 'score') then false else coalesce(p_crowd, false) end);
  return p_job_id;
end;
$$;
