#!/usr/bin/env sh
set -eu

repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
compose_file="$repo_root/compose.yaml"
baseline_revision="$repo_root/backend/migrations/versions/20260727_0001_baseline.py"
migration_project="novel-plus-migration-test"
default_project="novel-knowledge-plus"

if [ ! -f "$baseline_revision" ]; then
    echo "Missing migration baseline: backend/migrations/versions/20260727_0001_baseline.py" >&2
    exit 1
fi

existing_containers=$(
    docker ps -aq \
        --filter "label=com.docker.compose.project=$migration_project"
)
existing_volumes=$(
    docker volume ls -q \
        --filter "label=com.docker.compose.project=$migration_project"
)
existing_networks=$(
    docker network ls -q \
        --filter "label=com.docker.compose.project=$migration_project"
)

if [ -n "$existing_containers" ] ||
    [ -n "$existing_volumes" ] ||
    [ -n "$existing_networks" ]; then
    echo "$migration_project already has resources; confirm and clean them manually" >&2
    exit 1
fi

verification_dir=$(mktemp -d "${TMPDIR:-/tmp}/novel-plus-migrations.XXXXXX")
created_resources=0

capture_default_state() {
    state_file=$1
    volume_file=$2

    : >"$state_file"
    for container_id in $(
        docker ps -aq \
            --filter "label=com.docker.compose.project=$default_project" |
            sort
    ); do
        docker inspect \
            --format '{{.Id}} {{.State.Status}}' \
            "$container_id" >>"$state_file"
    done

    : >"$volume_file"
    for volume_name in $(
        docker volume ls -q \
            --filter "label=com.docker.compose.project=$default_project" |
            sort
    ); do
        docker volume inspect \
            --format '{{.Name}} {{.CreatedAt}} {{.Mountpoint}}' \
            "$volume_name" >>"$volume_file"
    done
}

cleanup() {
    exit_code=$?
    if [ "$created_resources" -eq 1 ]; then
        docker compose \
            --file "$compose_file" \
            --project-name "$migration_project" \
            --profile migration \
            down --volumes --remove-orphans >/dev/null 2>&1 || true
    fi
    rm -rf "$verification_dir"
    exit "$exit_code"
}

trap cleanup EXIT
trap 'exit 130' INT TERM HUP

capture_default_state \
    "$verification_dir/default-containers-before" \
    "$verification_dir/default-volumes-before"

compose() {
    docker compose \
        --file "$compose_file" \
        --project-name "$migration_project" \
        --profile migration \
        "$@"
}

created_resources=1
compose up --detach --wait database
compose run --rm migrate upgrade head

tables=$(
    compose exec -T database \
        psql -U novel_plus -d novel_plus -Atc \
        "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename"
)
if [ "$tables" != "alembic_version" ]; then
    echo "Unexpected tables after upgrade head: $tables" >&2
    exit 1
fi

current_output=$(compose run --rm migrate current)
case "$current_output" in
    *20260727_0001*) ;;
    *)
        echo "Alembic current did not report 20260727_0001" >&2
        exit 1
        ;;
esac

compose run --rm migrate downgrade base
compose run --rm migrate upgrade head

final_tables=$(
    compose exec -T database \
        psql -U novel_plus -d novel_plus -Atc \
        "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename"
)
if [ "$final_tables" != "alembic_version" ]; then
    echo "Unexpected tables after migration round trip: $final_tables" >&2
    exit 1
fi

compose down --volumes --remove-orphans
created_resources=0

if [ -n "$(
    docker ps -aq \
        --filter "label=com.docker.compose.project=$migration_project"
)" ] || [ -n "$(
    docker volume ls -q \
        --filter "label=com.docker.compose.project=$migration_project"
)" ] || [ -n "$(
    docker network ls -q \
        --filter "label=com.docker.compose.project=$migration_project"
)" ]; then
    echo "Migration verification resources were not fully removed" >&2
    exit 1
fi

capture_default_state \
    "$verification_dir/default-containers-after" \
    "$verification_dir/default-volumes-after"

cmp \
    "$verification_dir/default-containers-before" \
    "$verification_dir/default-containers-after"
cmp \
    "$verification_dir/default-volumes-before" \
    "$verification_dir/default-volumes-after"

echo "Verified Alembic upgrade/current/downgrade/upgrade round trip in $migration_project"
