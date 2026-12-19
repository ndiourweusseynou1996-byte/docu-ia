-- DOCU’IA: profils et bibliothèque privée par utilisateur
create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  first_name text not null default '',
  last_name text not null default '',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create or replace function public.handle_new_user()
returns trigger language plpgsql security definer set search_path = ''
as $$
begin
  insert into public.profiles (id, first_name, last_name)
  values (
    new.id,
    coalesce(new.raw_user_meta_data ->> 'first_name', ''),
    coalesce(new.raw_user_meta_data ->> 'last_name', '')
  )
  on conflict (id) do update set
    first_name = excluded.first_name,
    last_name = excluded.last_name,
    updated_at = now();
  return new;
end;
$$;

drop trigger if exists on_auth_user_created_docuia on auth.users;
create trigger on_auth_user_created_docuia
  after insert on auth.users
  for each row execute procedure public.handle_new_user();

create table if not exists public.documents (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  name text not null,
  storage_path text not null,
  mime_type text,
  size_bytes bigint not null default 0,
  created_at timestamptz not null default now()
);

alter table public.profiles enable row level security;
alter table public.documents enable row level security;

drop policy if exists "Users can read own profile" on public.profiles;
create policy "Users can read own profile" on public.profiles
  for select to authenticated using (auth.uid() = id);
drop policy if exists "Users can update own profile" on public.profiles;
create policy "Users can update own profile" on public.profiles
  for update to authenticated using (auth.uid() = id) with check (auth.uid() = id);

drop policy if exists "Users can read own documents" on public.documents;
create policy "Users can read own documents" on public.documents
  for select to authenticated using (auth.uid() = user_id);
drop policy if exists "Users can insert own documents" on public.documents;
create policy "Users can insert own documents" on public.documents
  for insert to authenticated with check (auth.uid() = user_id);
drop policy if exists "Users can delete own documents" on public.documents;
create policy "Users can delete own documents" on public.documents
  for delete to authenticated using (auth.uid() = user_id);

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('user-documents', 'user-documents', false, 26214400,
  array['application/pdf','application/msword','application/vnd.openxmlformats-officedocument.wordprocessingml.document','text/plain','text/markdown','text/csv','audio/mpeg','audio/mp4','audio/wav','audio/ogg','audio/webm'])
on conflict (id) do update set public = false, file_size_limit = 26214400;

drop policy if exists "Users can read own stored files" on storage.objects;
create policy "Users can read own stored files" on storage.objects
  for select to authenticated using (bucket_id = 'user-documents' and (storage.foldername(name))[1] = auth.uid()::text);
drop policy if exists "Users can upload own stored files" on storage.objects;
create policy "Users can upload own stored files" on storage.objects
  for insert to authenticated with check (bucket_id = 'user-documents' and (storage.foldername(name))[1] = auth.uid()::text);
drop policy if exists "Users can delete own stored files" on storage.objects;
create policy "Users can delete own stored files" on storage.objects
  for delete to authenticated using (bucket_id = 'user-documents' and (storage.foldername(name))[1] = auth.uid()::text);
