-- 축가 받기 화면의 '개발자에게 한 마디'(대표 12-16). 베타 사용자 의견을 /wedding/admin에서 본다.
create table public.wedding_feedback (
  id bigint generated always as identity primary key,
  job_id uuid not null references public.jobs(id) on delete cascade,
  user_id uuid not null,
  body text not null check (char_length(body) between 1 and 1000),
  created_at timestamptz not null default now()
);
create index wedding_feedback_created_idx on public.wedding_feedback (created_at desc);
revoke all on public.wedding_feedback from anon, authenticated;
alter table public.wedding_feedback enable row level security;
grant select, insert, update, delete on public.wedding_feedback to service_role;

create function public.submit_wedding_feedback(p_job_id uuid, p_body text)
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_uid uuid := auth.uid();
begin
  if v_uid is null then
    raise exception 'not_authenticated';
  end if;
  if not exists (select 1 from public.jobs where id = p_job_id and user_id = v_uid) then
    raise exception 'not_your_job';
  end if;
  if coalesce(btrim(p_body), '') = '' then
    raise exception 'invalid_input';
  end if;
  if (select count(*) from public.wedding_feedback f where f.user_id = v_uid and f.created_at > now() - interval '1 day') >= 10 then
    raise exception 'too_many';
  end if;
  insert into public.wedding_feedback (job_id, user_id, body) values (p_job_id, v_uid, left(btrim(p_body), 1000));
end;
$$;
revoke execute on function public.submit_wedding_feedback(uuid, text) from public, anon;
grant execute on function public.submit_wedding_feedback(uuid, text) to authenticated;

create function public.admin_wedding_feedback()
returns table (id bigint, created_at timestamptz, job_id uuid, original_name text, body text, internal text)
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
    select f.id, f.created_at, f.job_id, j.original_name, f.body,
           (select iu.who from public.internal_users iu where iu.user_id = f.user_id)
      from public.wedding_feedback f join public.jobs j on j.id = f.job_id
      order by f.created_at desc limit 200;
end;
$$;
revoke execute on function public.admin_wedding_feedback() from public, anon;
grant execute on function public.admin_wedding_feedback() to authenticated;
