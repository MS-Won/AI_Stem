-- 악보 생성: 어떤 악보(피아노·드럼)를 만들지 사용자가 고른 대로(대표 12-27 피드백).
-- 지금까지는 ScorePicker 체크박스가 꺼도 값을 안 보내 항상 둘 다 만들었다. 이제 고른 것만 만든다.

alter table public.jobs add column score_kinds text[] not null default array['piano', 'drums'];
alter table public.jobs add constraint jobs_score_kinds_check
  check (score_kinds <@ array['piano', 'drums']::text[] and array_length(score_kinds, 1) >= 1);

-- 인자가 늘면 create or replace는 새 함수를 하나 더 만든다(이름 같은 함수 2개 → PostgREST가 못 골라 모든 호출 실패).
-- 그래서 예전 5인자 함수를 먼저 지운다(20261214120000_job_crowd와 같은 방식, 12-30 기획실 보완).
drop function public.create_job(uuid, text, text, text, boolean);
create or replace function public.create_job(
  p_job_id uuid, p_input_path text, p_original_name text, p_tool text default 'mr', p_crowd boolean default false,
  p_score_kinds text[] default array['piano', 'drums']
)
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
  v_kinds text[];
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
  v_kinds := coalesce(p_score_kinds, array['piano', 'drums']);
  if not (v_kinds <@ array['piano', 'drums']::text[]) or array_length(v_kinds, 1) is null then
    v_kinds := array['piano', 'drums'];  -- 잘못 온 값은 기본값으로(악보가 아닌 작업은 어차피 안 씀)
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
  insert into public.jobs (id, user_id, original_name, input_path, tool, crowd, score_kinds)
    values (p_job_id, v_uid, p_original_name, p_input_path, p_tool,
            case when p_tool in ('wedding', 'score') then false else coalesce(p_crowd, false) end,
            v_kinds);
  return p_job_id;
end;
$$;

revoke execute on function public.create_job(uuid, text, text, text, boolean, text[]) from public, anon;
grant execute on function public.create_job(uuid, text, text, text, boolean, text[]) to authenticated;
