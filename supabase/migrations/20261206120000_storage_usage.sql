-- 악기 분리(Stem) v1 (설계 docs/superpowers/specs/2026-12-06-stem-v1-design.md)
-- 대표 결정(2026-12-06): 업로드 전에 저장소 사용량을 보고 70%를 넘으면 그 작업은 Stem 업로드만 건너뛴다.
-- 관리 화면(/admin)에 저장소 사용량과 최근 7일 Stem 건너뜀 횟수를 보인다.

-- 워커(service_role)만: Storage 전체 사용 바이트.
create function public.storage_usage_bytes()
returns bigint
language sql
stable
security definer
set search_path = ''
as $$
  select coalesce(sum((o.metadata->>'size')::bigint), 0)::bigint from storage.objects o;
$$;
revoke execute on function public.storage_usage_bytes() from public, anon, authenticated;
grant execute on function public.storage_usage_bytes() to service_role;

-- 관리 화면: 관리자만.
create function public.admin_storage()
returns table (used_bytes bigint, stems_skipped_7d int)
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
    select
      (select coalesce(sum((o.metadata->>'size')::bigint), 0)::bigint from storage.objects o),
      (select count(*)::int from public.jobs j
         where j.created_at >= now() - interval '7 days' and j.report ? 'stems_skipped');
end;
$$;
revoke execute on function public.admin_storage() from public, anon;
grant execute on function public.admin_storage() to authenticated;
