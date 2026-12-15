-- Fantask blad-arkiv: tabeller til Supabase (Postgres)
-- Kør hele filen i Supabase: SQL Editor -> New query -> indsæt -> Run.
-- Filen kan køres igen uden at slette data (create ... if not exists).

-- ---------- Udgivere ----------
create table if not exists publishers (
  id            text primary key,              -- slug, fx 'dc-vertigo'
  name          text not null,
  parent_id     text references publishers(id), -- moderforlag, fx 'dc'
  comic_count   int,
  series_count  int,
  year_first    int,
  year_last     int
);

-- ---------- Serier ----------
create table if not exists series (
  id             int primary key,              -- Fantasks serie-id
  name           text not null,
  name_variants  text[] not null default '{}', -- andre navne Fantask har brugt
  publisher_id   text references publishers(id),
  publisher_ids  text[] not null default '{}', -- alle udgivere der har udgivet serien
  year_first     int,
  year_last      int,
  comic_count    int,
  fantask_url    text
);

-- ---------- Kreatører (forfattere og tegnere) ----------
create table if not exists creators (
  id                 text primary key,         -- slug af navnet
  name               text not null,
  fantask_author_id  int,
  roles              text[] not null default '{}', -- 'artist' og/eller 'writer'
  aliases            text[] not null default '{}', -- stavefejl der er lagt sammen
  comic_count        int
);

-- ---------- Blade ----------
create table if not exists comics (
  id               int primary key,            -- Fantasks vare-id
  title            text not null,
  series_id        int  not null references series(id),
  issue            text,                        -- tekst, fordi nogle numre er fx '27,28'
  publisher_id     text not null references publishers(id),
  year             int,
  year_is_floor    boolean not null default false, -- true = '1995 eller tidligere'
  price_dkk        numeric(8,2),                -- null for statusposter
  status           text not null default 'available'
                   check (status in ('available', 'not_stocked', 'not_released')),
  story_title      text,
  part             int,
  part_of          int,
  image_status     text check (image_status in ('ok', 'placeholder', 'missing')),
  cover_thumb_url  text,
  cover_large_url  text,
  url              text,
  description_raw  text
);

-- Kobling blade <-> kreatører (mange-til-mange med rolle)
create table if not exists comic_creators (
  comic_id    int  not null references comics(id)   on delete cascade,
  creator_id  text not null references creators(id) on delete cascade,
  role        text not null check (role in ('artist', 'writer')),
  primary key (comic_id, creator_id, role)
);

-- ---------- Figurer, hold, licenser og events ----------
create table if not exists franchises (
  id            text primary key,
  name          text not null,
  type          text not null check (type in ('figur', 'hold', 'licens', 'event')),
  universe      text,
  patterns      text[] not null default '{}',  -- søgemønstre brugt til at finde serierne
  series_count  int,
  comic_count   int,
  year_first    int,
  year_last     int,
  publishers    jsonb                          -- {udgiver-id: antal blade}
);

-- Kobling franchises <-> serier (mange-til-mange)
create table if not exists franchise_series (
  franchise_id  text not null references franchises(id) on delete cascade,
  series_id     int  not null references series(id)     on delete cascade,
  primary key (franchise_id, series_id)
);

-- ---------- Indeks til de opslag sitet vil lave ----------
create index if not exists comics_series_idx          on comics (series_id);
create index if not exists comics_publisher_idx       on comics (publisher_id);
create index if not exists comics_year_idx            on comics (year);
create index if not exists series_publisher_idx       on series (publisher_id);
create index if not exists comic_creators_creator_idx on comic_creators (creator_id);
create index if not exists franchise_series_series_idx on franchise_series (series_id);

-- ---------- Adgang (Row Level Security) ----------
-- Alle må læse, ingen må skrive via den offentlige nøgle.
-- Importscriptet bruger den hemmelige nøgle, som går uden om RLS.
do $$
declare t text;
begin
  foreach t in array array['publishers','series','creators','comics','comic_creators','franchises','franchise_series']
  loop
    execute format('alter table %I enable row level security', t);
    execute format('drop policy if exists "Offentlig læsning" on %I', t);
    execute format('create policy "Offentlig læsning" on %I for select to anon, authenticated using (true)', t);
  end loop;
end $$;

-- ---------- Rettigheder til API-rollerne ----------
-- Nye Supabase-projekter giver ikke API-rollerne adgang til nye tabeller automatisk.
-- Sitet (anon/authenticated) må kun læse; importscriptet (service_role) må skrive.
grant usage on schema public to anon, authenticated, service_role;
grant select on publishers, series, creators, comics, comic_creators, franchises, franchise_series
  to anon, authenticated;
grant select, insert, update, delete on publishers, series, creators, comics, comic_creators, franchises, franchise_series
  to service_role;
