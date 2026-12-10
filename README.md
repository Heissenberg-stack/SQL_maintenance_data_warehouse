# SQL Maintenance Data Warehouse

A SQL Server warehouse for maintenance tickets, built with the medallion pattern (bronze, silver, gold), refreshed monthly by one stored procedure, and visualized in a Power BI dashboard that connects live to the local SQL Server.<img width="1311" height="759" alt="Screenshot 2026-12-10 220839" src="https://github.com/user-attachments/assets/a6780136-bb24-4447-81a1-6dbffc7ee9c6" />



## Architecture

```
Monthly CSV exports  ──►  BRONZE  ──►  SILVER  ──►  GOLD  ──►  pbi views  ──►  Power BI
 (C:\MaintenanceData\)    raw copy     cleaned,     star       (one view       Maintenance
                          as loaded    typed,       schema     per table)      Dashboard.pbip
                                       one row per
                                       ticket
```

| Layer | Objects | What it holds |
|---|---|---|
| **bronze** | `bronze.maintenance_ticket_raw`, `bronze.stg_ticket_file` | Every CSV row exactly as exported, tagged with its source file. Each file is loaded once. |
| **silver** | `silver.maintenance_ticket` | Cleaned and standardized tickets: trimmed text, consistent casing, typed dates and numbers, latest row kept per ticket number (upsert with `MERGE`). |
| **gold** | `gold.fact_maintenance_ticket` plus dimensions `dim_date`, `dim_category`, `dim_location`, `dim_status`, `dim_priority`, `dim_channel`, `dim_contractor`, `dim_supervisor`, `dim_technician`, `dim_tenant` | Normalized star schema, ready for analysis. |
| **etl** | `etl.file_load`, `etl.run_log`, procedures `usp_load_bronze`, `usp_load_silver`, `usp_load_gold`, `usp_monthly_refresh` | File tracking, run logging and the load procedures. |
| **pbi** | `pbi.vw_*` views | The layer Power BI reads from. |

## Repository layout

```
sql/
  00_create_database.sql     creates MaintenanceDW and the schemas
  01_bronze.sql              bronze tables + usp_load_bronze
  02_silver.sql              silver table + usp_load_silver
  03_gold.sql                star schema + usp_load_gold
  04_monthly_refresh.sql     usp_monthly_refresh (runs all three in order)
  HOW_TO_RUN.md              step-by-step setup and monthly run guide
powerbi/
  01_powerbi_views.sql       pbi.vw_* views the dashboard reads
  02_measures_reference.dax  DAX measures, for reference
  Maintenance Dashboard.pbip Power BI project (open this in Power BI Desktop)
  Maintenance Dashboard.Report/         report pages and visuals
  Maintenance Dashboard.SemanticModel/  tables, relationships, measures (TMDL)
  tools/generate_pbip.py     script that generated the PBIP project
```

Raw CSV data is not in this repository (see `.gitignore`).

## Requirements

- SQL Server 2017 or later; the free Express or Developer edition works (instance used here: `.\SQLEXPRESS`).
- SQL Server Management Studio (free).
- Power BI Desktop (free).

## First-time setup

1. Copy the ticket CSV files into a plain folder SQL Server can read, for example `C:\MaintenanceData\`.
2. In SSMS, run in order: `sql/00_create_database.sql`, `01_bronze.sql`, `02_silver.sql`, `03_gold.sql`, `04_monthly_refresh.sql`, then `powerbi/01_powerbi_views.sql`.
3. Run the first full load:
   ```sql
   EXEC MaintenanceDW.etl.usp_monthly_refresh @folder = N'C:\MaintenanceData\';
   ```
4. Open `powerbi/Maintenance Dashboard.pbip` in Power BI Desktop. If your server name differs, change the `SqlServer` parameter (Transform data > Edit parameters), then Refresh.

## Every month

1. Save the new CSV export(s) into `C:\MaintenanceData\` with a new file name.
2. Run:
   ```sql
   EXEC MaintenanceDW.etl.usp_monthly_refresh @folder = N'C:\MaintenanceData\';
   ```
3. Check the result grids: each step reports OK and the newest ticket date.
4. In Power BI Desktop, press **Refresh**.

Files already loaded are skipped, so the procedure is safe to run again. See `sql/HOW_TO_RUN.md` for details and troubleshooting.
