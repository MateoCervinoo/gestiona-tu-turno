set -eu
test "$POSTGRES_DB" = padelid_rehearsal
dir=$(mktemp -d)
date +%s%N
pg_dump -U "$POSTGRES_USER" -Fc -f "$dir/database.dump" "$POSTGRES_DB"
date +%s%N
createdb -U "$POSTGRES_USER" rehearsal_restored
pg_restore -U "$POSTGRES_USER" --single-transaction -d rehearsal_restored "$dir/database.dump"
date +%s%N
sql="select (select count(*) from accounts_player), (select count(*) from tournaments_tournament), count(*), sum(octet_length(proof)), md5(string_agg(md5(proof), chr(44) order by id)) from registrations_transfer"
for db in "$POSTGRES_DB" rehearsal_restored; do
    psql -XAt -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$db" -c "$sql" > "$dir/$db.txt"
    cat "$dir/$db.txt"
done
cmp "$dir/$POSTGRES_DB.txt" "$dir/rehearsal_restored.txt"
