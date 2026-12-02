from datetime import datetime
from pathlib import Path
import logging
import sys
import pandas as pd
import pyodbc

# 1. Configuration — update SERVER_NAME and DRIVER_NAME to match your machine
SERVER_NAME = r"LAPTOP-G5JUQV83"
DATABASE_NAME = "BigData4"

DRIVER_NAME = "ODBC Driver 17 for SQL Server"
BASE_DIR = Path(__file__).resolve().parent
LOG_FILE = BASE_DIR / "logs" / "pipeline_dq.log"

LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("BigData4_DQ")

AGGREGATION_SQL = """
SELECT
    casualty_type,
    SUM(CASE WHEN casualty_severity = 'Fatal' THEN 1 ELSE 0 END) AS Fatal_Count,
    SUM(CASE WHEN casualty_severity = 'Serious' THEN 1 ELSE 0 END) AS Serious_Count,
    SUM(CASE WHEN casualty_severity = 'Slight' THEN 1 ELSE 0 END) AS Slight_Count,
    COUNT(*) AS Total_Casualties
FROM CASUALTY
WHERE casualty_type IS NOT NULL
GROUP BY casualty_type
ORDER BY Total_Casualties DESC;
"""

FILTERED_PEDESTRIAN_SQL = """
SELECT
    c.collision_index,
    c.collision_year,
    c.collision_ref_no,
    v.vehicle_reference,
    cs.casualty_reference,
    cs.casualty_severity,
    cs.casualty_class,
    cs.casualty_type,
    cs.age_of_casualty,
    lr.casualty_imd_decile
FROM CASUALTY cs
INNER JOIN VEHICLE v
    ON cs.collision_index = v.collision_index
   AND cs.vehicle_reference = v.vehicle_reference
INNER JOIN COLLISION c
    ON cs.collision_index = c.collision_index
LEFT JOIN LSOA_REFERENCE lr
    ON cs.lsoa_of_casualty = lr.lsoa_of_casualty
WHERE cs.casualty_severity IN ('Fatal', 'Serious')
  AND (cs.casualty_class = 'Pedestrian' OR cs.casualty_type = 'Pedestrian')
  AND c.collision_year = 2023;
"""


def get_connection() -> pyodbc.Connection:
    conn_str = (
        f"DRIVER={{{DRIVER_NAME}}};"
        f"SERVER={SERVER_NAME};"
        f"DATABASE={DATABASE_NAME};"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )
    return pyodbc.connect(conn_str, timeout=30)


def validate_aggregation(df: pd.DataFrame) -> list[str]:
    issues: list[str] = []

    if df.empty:
        issues.append("Aggregation query returned 0 rows.")
        return issues

    if df["casualty_type"].isna().any():
        issues.append("Found NULL casualty_type despite WHERE filter.")

    if (df["Total_Casualties"] <= 0).any():
        issues.append("Found non-positive Total_Casualties in grouped output.")

    reconstructed_total = df["Fatal_Count"] + df["Serious_Count"] + df["Slight_Count"]
    if (reconstructed_total != df["Total_Casualties"]).any():
        issues.append("Severity counts do not sum to Total_Casualties on one or more rows.")

    return issues


def validate_filtered_pedestrians(df: pd.DataFrame) -> list[str]:
    issues: list[str] = []

    if df.empty:
        issues.append("Filtered 2023 pedestrian query returned 0 rows.")
        return issues

    key_cols = ["collision_index", "vehicle_reference", "casualty_reference"]
    null_key_counts = df[key_cols].isna().sum().to_dict()
    if any(count > 0 for count in null_key_counts.values()):
        issues.append(f"Unexpected NULLs in key columns: {null_key_counts}")

    dup_count = int(df.duplicated(subset=key_cols).sum())
    if dup_count > 0:
        issues.append(f"Duplicate casualty grain rows detected after joins: {dup_count}")

    invalid_years = df.loc[df["collision_year"] != 2023, "collision_year"].unique().tolist()
    if invalid_years:
        issues.append(f"Unexpected collision_year values outside 2023: {invalid_years}")

    invalid_severities = (
        df.loc[~df["casualty_severity"].isin(["Fatal", "Serious"]), "casualty_severity"]
        .unique()
        .tolist()
    )
    if invalid_severities:
        issues.append(f"Unexpected casualty_severity values: {invalid_severities}")

    return issues


def main() -> int:
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    logger.info("START run_id=%s database=%s", run_id, DATABASE_NAME)

    all_issues: list[str] = []

    try:
        with get_connection() as conn:
            agg_df = pd.read_sql(AGGREGATION_SQL, conn)
            logger.info(
                "Query 1 (Aggregation) row_count=%d total_casualties_sum=%s",
                len(agg_df),
                int(agg_df["Total_Casualties"].sum()) if not agg_df.empty else 0,
            )
            agg_issues = validate_aggregation(agg_df)
            all_issues.extend([f"[Query 1] {msg}" for msg in agg_issues])

            ped_df = pd.read_sql(FILTERED_PEDESTRIAN_SQL, conn)
            logger.info(
                "Query 2 (2023 Fatal/Serious Pedestrians) row_count=%d missing_imd_decile=%d",
                len(ped_df),
                int(ped_df["casualty_imd_decile"].isna().sum()) if not ped_df.empty else 0,
            )
            ped_issues = validate_filtered_pedestrians(ped_df)
            all_issues.extend([f"[Query 2] {msg}" for msg in ped_issues])

    except Exception as exc:
        logger.exception("ERROR run_id=%s failed with exception: %s", run_id, exc)
        return 1

    if all_issues:
        for issue in all_issues:
            logger.error("DQ_FAIL run_id=%s %s", run_id, issue)
        logger.info("END run_id=%s status=FAILED", run_id)
        return 1

    logger.info("DQ_PASS run_id=%s all checks passed", run_id)
    logger.info("END run_id=%s status=SUCCESS", run_id)
    return 0


if __name__ == "__main__":
    sys.exit(main())