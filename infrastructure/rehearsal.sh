#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mode=${1:-e2e}
case "$mode" in
  e2e|recovery) ;;
  *) echo "Uso: rehearsal.sh e2e|recovery" >&2; exit 2 ;;
esac
project="padelidvalidation$(openssl rand -hex 8)"
export REHEARSAL_PORT=${REHEARSAL_PORT:-15173}
export POSTGRES_DB=padelid_rehearsal
export POSTGRES_USER=padelid
export POSTGRES_PASSWORD=$(openssl rand -hex 32)
export DJANGO_SECRET_KEY=$(openssl rand -hex 48)
export DEV_ACCOUNT_PASSWORD=$(openssl rand -hex 24)
export ENABLE_DEV_TOOLS=true
export LOCAL_FILE_MAIL=1
export E2E_ORIGIN="http://localhost:$REHEARSAL_PORT"
export ACCOUNT_SITE_ORIGIN=$E2E_ORIGIN
export E2E_DEV_ACCOUNTS=1
export E2E_REGISTRATIONS_ORIGIN=$E2E_ORIGIN
export E2E_PAYMENTS_ORIGIN=$E2E_ORIGIN
export E2E_COMPETITIONS_ORIGIN=$E2E_ORIGIN
export E2E_SCHEDULE_ORIGIN=$E2E_ORIGIN
dc() { docker compose --env-file /dev/null -f compose.yaml -f infrastructure/compose.rehearsal.yaml -p "$project" "$@"; }
trap 'dc down -v' EXIT
dc up -d --build --wait
if [ "$mode" = recovery ]; then
    dc exec -T backend python manage.py seed_dev_data --registrations --payments --competitions --schedules --schedule-examples
    dc exec -T backend python manage.py shell < infrastructure/measure_reads.py
    dc exec -T db sh < infrastructure/restore_rehearsal.sh
    exit
fi
run_tests() { (cd frontend && npx --no-install playwright test "$@" --workers=1); }
dc exec -T backend python manage.py seed_dev_data --registrations
run_tests e2e/registrations.spec.ts
dc exec -T backend python manage.py seed_dev_data --payments --competitions --schedules --schedule-examples
for suite in payments competition scheduling context; do
  dc restart backend
  dc up -d --wait
  run_tests "e2e/$suite.spec.ts"
done
dc restart backend
dc up -d --wait
run_tests e2e/health.spec.ts e2e/identity.spec.ts e2e/tournaments.spec.ts e2e/wizard.spec.ts e2e/responsive.spec.ts
