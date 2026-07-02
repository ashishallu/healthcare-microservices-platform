#!/bin/bash
# Runs once when the postgres container's data volume is empty.
# Creates the two separate databases used by the two services.
set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "postgres" <<-EOSQL
    CREATE DATABASE patients_db;
    CREATE DATABASE appointments_db;
EOSQL

echo "Created databases: patients_db, appointments_db"
