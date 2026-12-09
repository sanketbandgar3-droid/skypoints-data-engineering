
USE DATABASE SKYPOINTS_DB;

-- 1. Add source update timestamp column if not present
ALTER TABLE STAGING.STG_MEMBERS
ADD COLUMN IF NOT EXISTS SOURCE_UPDATED_AT TIMESTAMP_NTZ;

-- 2. Validate missing source update timestamps
SELECT
    SOURCE_MEMBER_ID,
    SOURCE_COUNTRY,
    MEMBER_NAME,
    'MISSING SOURCE UPDATE TIMESTAMP' AS VALIDATION_STATUS
FROM STAGING.STG_MEMBERS
WHERE SOURCE_UPDATED_AT IS NULL;

-- 3. Identify latest records only when source timestamp exists
CREATE OR REPLACE TEMPORARY TABLE TMP_LATEST_MEMBERS AS
SELECT *
FROM STAGING.STG_MEMBERS
WHERE SOURCE_UPDATED_AT IS NOT NULL
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY SOURCE_MEMBER_ID
    ORDER BY SOURCE_UPDATED_AT DESC,
             INGESTED_AT DESC
) = 1;

-- 4. Verify records selected for latest record wins
SELECT
    SOURCE_MEMBER_ID,
    SOURCE_COUNTRY,
    MEMBER_NAME,
    SOURCE_UPDATED_AT
FROM TMP_LATEST_MEMBERS;

-- 5. Target loading is intentionally not performed here.
-- The supplied sample CSV files do not contain a source update timestamp.
-- Therefore, no reliable latest-country decision can be made.
-- In production, populate SOURCE_UPDATED_AT from the source system
-- before executing the country-specific target loading logic.
