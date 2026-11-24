-- Reporting database for Power BI: 4 small summary tables.
-- The C# worker empties and refills these tables every night.
-- Safe to run again: the tables are dropped and made again (the worker refills them).
-- GO tells sqlcmd "run everything above this line now".

-- 1. The database (made only the first time)
IF DB_ID('mangrove_rpt') IS NULL
    CREATE DATABASE mangrove_rpt;
GO

USE mangrove_rpt;
GO

-- 2. Remove the old tables, so this file can run again
DROP TABLE IF EXISTS rpt.AreaByYear;
DROP TABLE IF EXISTS rpt.ChangeByYear;
DROP TABLE IF EXISTS rpt.QaSummary;
DROP TABLE IF EXISTS rpt.JobStats;
DROP SCHEMA IF EXISTS rpt;
GO

-- 3. A schema is a folder for tables
CREATE SCHEMA rpt;
GO

-- 4. Mangrove area per year (from PostGIS results.v_area_by_year)
CREATE TABLE rpt.AreaByYear (
    Year      int           NOT NULL PRIMARY KEY,
    Patches   int           NOT NULL,
    AreaHa    decimal(10,1) NOT NULL,
    LoadedAt  datetime      NOT NULL DEFAULT GETUTCDATE()
);

-- 5. Gain and loss between two years (from PostGIS results.v_change_by_year)
CREATE TABLE rpt.ChangeByYear (
    FromYear  int           NOT NULL,
    ToYear    int           NOT NULL,
    GainHa    decimal(10,1) NOT NULL,
    LossHa    decimal(10,1) NOT NULL,
    NetHa     decimal(10,1) NOT NULL,
    LoadedAt  datetime      NOT NULL DEFAULT GETUTCDATE(),
    PRIMARY KEY (FromYear, ToYear)
);

-- 6. Satellite images passed and failed per year (from PostGIS ops.qa_result)
CREATE TABLE rpt.QaSummary (
    Year      int      NOT NULL PRIMARY KEY,
    Scenes    int      NOT NULL,
    Passed    int      NOT NULL,
    Failed    int      NOT NULL,
    LoadedAt  datetime NOT NULL DEFAULT GETUTCDATE()
);

-- 7. Slurm jobs per pipeline step (from PostGIS ops.processing_run)
CREATE TABLE rpt.JobStats (
    Step             varchar(50)   NOT NULL PRIMARY KEY,
    Runs             int           NOT NULL,
    Failed           int           NOT NULL,
    AvgSeconds       decimal(10,1) NOT NULL,
    TotalCpuSeconds  int           NOT NULL,
    LastRun          datetime      NULL,
    LoadedAt         datetime      NOT NULL DEFAULT GETUTCDATE()
);
GO
