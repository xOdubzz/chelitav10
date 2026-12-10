-- Se ejecuta una sola vez, cuando el volumen de PostgreSQL está vacío.
CREATE DATABASE traccar;
CREATE DATABASE chelitapp_test;

\c chelitapp
CREATE EXTENSION IF NOT EXISTS postgis;

\c traccar
CREATE EXTENSION IF NOT EXISTS postgis;

\c chelitapp_test
CREATE EXTENSION IF NOT EXISTS postgis;
