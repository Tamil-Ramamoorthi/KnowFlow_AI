-- KnowFlow AI Phase 02: authenticated student profiles.
-- Apply through Supabase migrations after reviewing the target project.

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  display_name text,
  avatar_url text,
  timezone text not null default 'UTC',
  university text,
  degree text,
  department text,
  academic_year text,
  primary_study_goal text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint profiles_display_name_length check (display_name is null or char_length(display_name) between 1 and 120),
  constraint profiles_university_length check (university is null or char_length(university) <= 160),
  constraint profiles_degree_length check (degree is null or char_length(degree) <= 120),
  constraint profiles_department_length check (department is null or char_length(department) <= 120),
  constraint profiles_academic_year_length check (academic_year is null or char_length(academic_year) <= 40),
  constraint profiles_primary_goal_length check (primary_study_goal is null or char_length(primary_study_goal) <= 500),
  constraint profiles_avatar_url_scheme check (avatar_url is null or avatar_url ~ '^https://'),
  constraint profiles_avatar_url_length check (avatar_url is null or char_length(avatar_url) <= 2048)
);

create or replace function public.set_profiles_system_columns()
returns trigger
language plpgsql
security invoker
set search_path = pg_catalog
as $$
begin
  if tg_op = 'UPDATE' then
    new.id = old.id;
    new.created_at = old.created_at;
  else
    new.created_at = now();
  end if;
  new.updated_at = now();
  return new;
end;
$$;

drop trigger if exists profiles_protect_system_columns on public.profiles;
drop trigger if exists profiles_set_updated_at on public.profiles;
drop trigger if exists profiles_set_system_columns on public.profiles;
create trigger profiles_set_system_columns
before insert or update on public.profiles
for each row execute function public.set_profiles_system_columns();

create or replace function public.handle_new_user_profile()
returns trigger
language plpgsql
security definer
set search_path = pg_catalog
as $$
begin
  insert into public.profiles (id, display_name, avatar_url)
  values (
    new.id,
    left(coalesce(
      nullif(btrim(new.raw_user_meta_data ->> 'full_name'), ''),
      nullif(btrim(new.raw_user_meta_data ->> 'name'), '')
    ), 120),
    case
      when (new.raw_user_meta_data ->> 'avatar_url') ~ '^https://[^[:space:]]+$'
       and char_length(new.raw_user_meta_data ->> 'avatar_url') <= 2048
      then new.raw_user_meta_data ->> 'avatar_url'
      else null
    end
  )
  on conflict (id) do nothing;
  return new;
end;
$$;

revoke all on function public.handle_new_user_profile() from public;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
after insert on auth.users
for each row execute function public.handle_new_user_profile();

alter table public.profiles enable row level security;

revoke all on table public.profiles from public, anon;
grant select, insert, update on table public.profiles to authenticated;
grant all on table public.profiles to service_role;

drop policy if exists profiles_select_own on public.profiles;
create policy profiles_select_own
on public.profiles for select
to authenticated
using (id = (select auth.uid()));

drop policy if exists profiles_insert_own on public.profiles;
create policy profiles_insert_own
on public.profiles for insert
to authenticated
with check (id = (select auth.uid()));

drop policy if exists profiles_update_own on public.profiles;
create policy profiles_update_own
on public.profiles for update
to authenticated
using (id = (select auth.uid()))
with check (id = (select auth.uid()));

-- No student DELETE policy is created. Profile deletion is controlled by Auth deletion/purge workflows.
