-- Peger cover_thumb_url på billederne i Supabase Storage i stedet for fantask.dk.
-- Køres i SQL Editor, efter upload-thumbs.mjs er færdig.
-- Ret <projekt> til projektets id (samme som i PUBLIC_SUPABASE_URL) og evt. bucket-navnet.

update comics
set cover_thumb_url = 'https://<projekt>.supabase.co/storage/v1/object/public/thumbs/' || id || '.webp'
where image_status = 'ok';

-- Tjek resultatet: forventet 34.363 rækker med Storage-URL
select count(*) from comics where cover_thumb_url like '%/storage/v1/object/public/thumbs/%';
