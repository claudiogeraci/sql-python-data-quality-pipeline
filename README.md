# sql-python-data-quality-pipeline
End to end local data engineering and BI prototype pipeline built with SQL Server, Python (Pandas/PyODBC), Power Query (M), and Power BI. It demonstrates automated data quality validation against relational UK road safety tables, isolated synthetic data generation (CASUALTY_DUMMY) for visual testing, and structured Power BI reporting.


# UK Road Safety Data Quality & BI Pipeline

A local end-to-end data engineering and business intelligence prototype built with **SQL Server**, **Python**, **Power Query (M)**, and **Power BI** to validate, transform, and visualize UK road casualty records.

## Architecture Overview

Relational Data Source (SQL Server): Queried UK road safety tables (CASUALTY, VEHICLE, COLLISION, LSOA_REFERENCE) in the BigData4 database on LAPTOP-G5JUQV83 server.   

## Python Data Quality & Synthetic Test Data: 

Built validate_bigdata4_queries.py to validate query outputs/data quality and casualty_dummy.py to generate 300 reproducible synthetic casualty records (is_synthetic = 1) into dbo.CASUALTY_DUMMY for safe visual and layout testing without altering base tables.   


<img width="2867" height="1080" alt="image" src="https://github.com/user-attachments/assets/39f468e8-05f8-417c-8d86-9f0cde3be8f3" />


##Power Query (M) Transformations: 

Implemented repeatable M queries to clean text/numeric types, filter target cohorts (such as 2023 Fatal/Serious pedestrians), aggregate casualty severity by road user type, and resolve duplicate field (vehicle_reference) join collisions.   

##Power BI Prototype (road_casualty_dashboard.pbix): 

Created an initial report layout featuring casualty share by road user type, severity counts per road user, and fatal casualty comparisons.  



<img width="2189" height="1169" alt="image" src="https://github.com/user-attachments/assets/9f8c8625-b859-4208-9037-aeb26db2f09d" />
