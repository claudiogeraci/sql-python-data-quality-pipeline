import numpy as np
import pandas as pd
import pyodbc

SERVER = "LAPTOP-G5JUQV83"
DATABASE = "BigData4"
N_ROWS = 300

rng = np.random.default_rng(42)

df = pd.DataFrame({
    "collision_index": [f"SIM2023{i:06d}" for i in range(1, N_ROWS + 1)],
    "vehicle_reference": rng.integers(1, 4, size=N_ROWS),
    "casualty_reference": rng.integers(1, 3, size=N_ROWS),
    "collision_year": 2023,
    "casualty_class": rng.choice(["Pedestrian", "Driver or rider", "Passenger"], size=N_ROWS, p=[0.35, 0.45, 0.20]),
    "casualty_type": rng.choice(
        ["Pedestrian", "Cyclist", "Car occupant", "Motorcycle rider"],
        size=N_ROWS,
        p=[0.35, 0.20, 0.30, 0.15],
    ),
    "casualty_severity": rng.choice(["Fatal", "Serious", "Slight"], size=N_ROWS, p=[0.10, 0.45, 0.45]),
    "age_of_casualty": rng.integers(5, 85, size=N_ROWS),
    "casualty_imd_decile": rng.integers(1, 11, size=N_ROWS),
    "is_synthetic": 1,
})

conn_str = (
    f"DRIVER={{ODBC Driver 17 for SQL Server}};"
    f"SERVER={SERVER};"
    f"DATABASE={DATABASE};"
    f"Trusted_Connection=yes;"
)

create_sql = """
IF OBJECT_ID('dbo.CASUALTY_DUMMY', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.CASUALTY_DUMMY (
        collision_index      NVARCHAR(50)  NOT NULL,
        vehicle_reference    INT           NOT NULL,
        casualty_reference   INT           NOT NULL,
        collision_year       INT           NOT NULL,
        casualty_class       NVARCHAR(50)  NOT NULL,
        casualty_type        NVARCHAR(50)  NOT NULL,
        casualty_severity    NVARCHAR(20)  NOT NULL,
        age_of_casualty      INT           NOT NULL,
        casualty_imd_decile  INT           NOT NULL,
        is_synthetic         INT           NOT NULL
    );
END
"""

insert_sql = """
INSERT INTO dbo.CASUALTY_DUMMY (
    collision_index,
    vehicle_reference,
    casualty_reference,
    collision_year,
    casualty_class,
    casualty_type,
    casualty_severity,
    age_of_casualty,
    casualty_imd_decile,
    is_synthetic
)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""

rows = [tuple(x) for x in df.itertuples(index=False, name=None)]

with pyodbc.connect(conn_str) as conn:
    cursor = conn.cursor()
    cursor.execute(create_sql)
    cursor.fast_executemany = True
    cursor.executemany(insert_sql, rows)
    conn.commit()

print(f"Inserted {len(rows)} synthetic rows into {DATABASE}.dbo.CASUALTY_DUMMY")