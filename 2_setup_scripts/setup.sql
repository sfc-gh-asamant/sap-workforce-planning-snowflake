/*******************************************************************************
  SAP WORKFORCE PLANNING DEMO: SNOWFLAKE SETUP
  ------------------------------------------------------------------------------
  Builds the full demo in one script:

    SECTION 0  Environment     warehouse, database, schema, stage
    SECTION 1  Example data    load the 21 tables from 1_example_data/
    SECTION 2  Semantic view   business model for Cortex Analyst
    SECTION 3  Agent           Cortex Agent for Snowflake Intelligence
    SECTION 4  (Optional)      generate NEW synthetic data with a Python procedure
    SECTION 5  Checks          quick sanity queries

  HOW TO RUN
    1. In Snowsight: Projects > Workspaces > (+) From Git repository, or upload
       this repo folder into a workspace.
    2. Open this file, set WORKSPACE_FQN below, and choose "Run all".
       Running top to bottom takes ~2 minutes. Every statement can be re-run.

  REQUIREMENTS
    A role that can create a database and warehouse (default: ACCOUNTADMIN),
    and Cortex Analyst / Cortex Agents available in your region.
    All data is synthetic. "Acme MedTech" is a fictional company.
*******************************************************************************/

-- >>> EDIT THIS: the workspace this file lives in.
--     Your default "My Workspace" is USER$.PUBLIC.DEFAULT$. For any other
--     workspace use USER$.PUBLIC."<workspace name>" (keep the double quotes
--     if the name has lowercase letters or dashes).
SET WORKSPACE_FQN = 'USER$.PUBLIC."sap-workforce-planning-snowflake"';

-- Optional: if this repo sits in a subfolder of the workspace, put that
-- folder here with a trailing slash, e.g. 'my-folder/'. Leave '' otherwise.
SET REPO_FOLDER = '';


/*==============================================================================
  SECTION 0: ENVIRONMENT
==============================================================================*/
USE ROLE ACCOUNTADMIN;

CREATE WAREHOUSE IF NOT EXISTS WORKFORCE_PLANNING_WH
    WAREHOUSE_SIZE = XSMALL
    AUTO_SUSPEND = 60                 -- seconds idle before suspending (saves credits)
    AUTO_RESUME = TRUE
    INITIALLY_SUSPENDED = TRUE;

CREATE DATABASE IF NOT EXISTS SAP_WORKFORCE_PLANNING
    COMMENT = 'Synthetic SAP HCM workforce planning demo';
CREATE SCHEMA IF NOT EXISTS SAP_WORKFORCE_PLANNING.DEMO;

USE WAREHOUSE WORKFORCE_PLANNING_WH;
USE SCHEMA SAP_WORKFORCE_PLANNING.DEMO;

-- Internal stage to hold the parquet files and the Python generator.
-- SQL cannot read workspace files directly, so we copy them here first.
CREATE STAGE IF NOT EXISTS SETUP_STAGE;
CREATE FILE FORMAT IF NOT EXISTS PARQUET_FF TYPE = PARQUET;


/*==============================================================================
  SECTION 1: LOAD THE EXAMPLE DATA (21 tables, ~1.6M rows)

  Tables follow SAP HCM naming:
    PA0000-PA0041      employee infotypes (actions, org assignment, pay, ...)
    HRP1000 / HRP1001  org units, positions and their relationships
    HRCM_*             requisitions, candidates, applications
    REQ_BUDGET_ALLOCATION, BPC_HEADCOUNT_PLAN, BPC_COST_PLAN   planning
    HCM_*              skills and training
    ATTRITION_RISK     ML-style flight-risk scores
    LOCATION_COST_INDEX, MARKET_BENCHMARKS   external market data
==============================================================================*/

-- 1a. Copy the parquet files from the workspace into the stage.
SET COPY_DATA_CMD = 'COPY FILES INTO @SETUP_STAGE/data/ FROM ''snow://workspace/'
    || $WORKSPACE_FQN || '/versions/head/' || $REPO_FOLDER || '1_example_data/''';
EXECUTE IMMEDIATE $COPY_DATA_CMD;

LIST @SETUP_STAGE/data/;              -- expect 21 .parquet files

-- 1b. For each file: create the table from the file's own schema, then load it.
EXECUTE IMMEDIATE $$
DECLARE
    tables ARRAY := ['PA0000','PA0001','PA0002','PA0006','PA0008','PA0014','PA0041',
                     'HRP1000','HRP1001',
                     'HRCM_REQUISITION','HRCM_CANDIDATE','HRCM_APPLICATION',
                     'REQ_BUDGET_ALLOCATION','BPC_HEADCOUNT_PLAN','BPC_COST_PLAN',
                     'HCM_QUALIFICATIONS','HCM_EMPLOYEE_QUALS','HCM_TRAINING',
                     'ATTRITION_RISK','LOCATION_COST_INDEX','MARKET_BENCHMARKS'];
    t STRING;
BEGIN
    FOR i IN 0 TO ARRAY_SIZE(:tables) - 1 DO
        t := :tables[i];
        -- Column names and types come straight from the parquet file
        EXECUTE IMMEDIATE 'CREATE OR REPLACE TABLE ' || t || ' USING TEMPLATE (
            SELECT ARRAY_AGG(OBJECT_CONSTRUCT(*)) FROM TABLE(INFER_SCHEMA(
                LOCATION => ''@SETUP_STAGE/data/' || t || '.parquet'',
                FILE_FORMAT => ''PARQUET_FF'')))';
        EXECUTE IMMEDIATE 'COPY INTO ' || t || ' FROM @SETUP_STAGE/data/' || t || '.parquet
            FILE_FORMAT = (FORMAT_NAME = ''PARQUET_FF'')
            MATCH_BY_COLUMN_NAME = CASE_INSENSITIVE';
    END FOR;
    RETURN 'Loaded ' || ARRAY_SIZE(:tables) || ' tables';
END;
$$;


/*==============================================================================
  SECTION 2: SEMANTIC VIEW

  Maps the SAP tables to business concepts so Cortex Analyst can turn plain
  English questions into SQL. It defines:
    tables         the 21 tables (with primary keys)
    relationships  how they join (e.g. requisition -> location)
    facts          numeric columns you can aggregate (salary, budget, risk score)
    dimensions     columns you group or filter by (division, location, status)
    verified queries   10 example question/SQL pairs that teach Analyst the
                   strategic questions (location trade-offs, talent shortages,
                   budget reallocation)
==============================================================================*/
CREATE OR REPLACE SEMANTIC VIEW WORKFORCE_PLANNING_SV
    TABLES (
        SAP_WORKFORCE_PLANNING.DEMO.PA0000,
        SAP_WORKFORCE_PLANNING.DEMO.PA0001 primary key (PERNR),
        SAP_WORKFORCE_PLANNING.DEMO.PA0002 primary key (PERNR),
        SAP_WORKFORCE_PLANNING.DEMO.PA0006 primary key (PERNR),
        SAP_WORKFORCE_PLANNING.DEMO.PA0008 primary key (PERNR),
        SAP_WORKFORCE_PLANNING.DEMO.PA0014,
        SAP_WORKFORCE_PLANNING.DEMO.PA0041 primary key (PERNR),
        SAP_WORKFORCE_PLANNING.DEMO.HRP1000,
        SAP_WORKFORCE_PLANNING.DEMO.HRP1001,
        SAP_WORKFORCE_PLANNING.DEMO.HRCM_REQUISITION primary key (REQUISITION_ID),
        SAP_WORKFORCE_PLANNING.DEMO.HRCM_CANDIDATE,
        SAP_WORKFORCE_PLANNING.DEMO.HRCM_APPLICATION,
        SAP_WORKFORCE_PLANNING.DEMO.REQ_BUDGET_ALLOCATION primary key (REQUISITION_ID),
        SAP_WORKFORCE_PLANNING.DEMO.BPC_HEADCOUNT_PLAN primary key (DIVISION_CODE,PERIOD),
        SAP_WORKFORCE_PLANNING.DEMO.BPC_COST_PLAN primary key (DIVISION_CODE,PERIOD),
        SAP_WORKFORCE_PLANNING.DEMO.HCM_QUALIFICATIONS primary key (QUAL_ID),
        SAP_WORKFORCE_PLANNING.DEMO.HCM_EMPLOYEE_QUALS,
        SAP_WORKFORCE_PLANNING.DEMO.HCM_TRAINING,
        SAP_WORKFORCE_PLANNING.DEMO.ATTRITION_RISK primary key (PERNR),
        SAP_WORKFORCE_PLANNING.DEMO.LOCATION_COST_INDEX primary key (LOCATION_KEY) comment='Location cost-of-living and talent market data by company office metro area. Includes rent, home prices, talent density rankings, tax burden, and quality of life scores for workforce location optimization.',
        SAP_WORKFORCE_PLANNING.DEMO.MARKET_BENCHMARKS comment='Market salary benchmarks and talent market indicators by job family, level, and location. Enables comp gap analysis, talent supply-demand assessment, and location optimization for workforce planning.'
    )
    RELATIONSHIPS (
        PA0000_TO_ATTRITION_RISK as PA0000(PERNR) references ATTRITION_RISK(PERNR),
        PA0000_TO_PA0001 as PA0000(PERNR) references PA0001(PERNR),
        PA0000_TO_PA0002 as PA0000(PERNR) references PA0002(PERNR),
        PA0000_TO_PA0006 as PA0000(PERNR) references PA0006(PERNR),
        PA0000_TO_PA0008 as PA0000(PERNR) references PA0008(PERNR),
        PA0000_TO_PA0041 as PA0000(PERNR) references PA0041(PERNR),
        HRCM_REQUISITION_TO_LOCATION_COST_INDEX as HRCM_REQUISITION(LOCATION_KEY) references LOCATION_COST_INDEX(LOCATION_KEY),
        HRCM_REQUISITION_TO_REQ_BUDGET_ALLOCATION as HRCM_REQUISITION(REQUISITION_ID) references REQ_BUDGET_ALLOCATION(REQUISITION_ID),
        HRCM_APPLICATION_TO_HRCM_REQUISITION as HRCM_APPLICATION(REQUISITION_ID) references HRCM_REQUISITION(REQUISITION_ID),
        BPC_HEADCOUNT_PLAN_TO_BPC_COST_PLAN as BPC_HEADCOUNT_PLAN(DIVISION_CODE,PERIOD) references BPC_COST_PLAN(DIVISION_CODE,PERIOD),
        HCM_EMPLOYEE_QUALS_TO_HCM_QUALIFICATIONS as HCM_EMPLOYEE_QUALS(QUAL_ID) references HCM_QUALIFICATIONS(QUAL_ID),
        MARKET_BENCHMARKS_TO_LOCATION_COST_INDEX as MARKET_BENCHMARKS(LOCATION_KEY) references LOCATION_COST_INDEX(LOCATION_KEY)
    )
    FACTS (
        PA0000.BEGDA as BEGDA,
        PA0014.BETRG as BETRG,
        HRCM_REQUISITION.BUDGET_ALLOCATED as BUDGET_ALLOCATED,
        REQ_BUDGET_ALLOCATION.BUDGET_ALLOCATED as BUDGET_ALLOCATED,
        REQ_BUDGET_ALLOCATION.BUDGET_SPENT as BUDGET_SPENT,
        REQ_BUDGET_ALLOCATION.BUDGET_REMAINING as BUDGET_REMAINING,
        BPC_HEADCOUNT_PLAN.FISCAL_YEAR as FISCAL_YEAR,
        BPC_HEADCOUNT_PLAN.FISCAL_QUARTER as FISCAL_QUARTER,
        BPC_HEADCOUNT_PLAN.ACTUAL_HEADCOUNT as ACTUAL_HEADCOUNT,
        BPC_COST_PLAN.PLANNED_LABOR_COST as PLANNED_LABOR_COST,
        BPC_COST_PLAN.ACTUAL_LABOR_COST as ACTUAL_LABOR_COST,
        BPC_COST_PLAN.BENEFITS_COST as BENEFITS_COST,
        BPC_COST_PLAN.OVERTIME_COST as OVERTIME_COST,
        BPC_COST_PLAN.CONTRACTOR_COST as CONTRACTOR_COST,
        BPC_COST_PLAN.TRAINING_BUDGET as TRAINING_BUDGET,
        HCM_TRAINING.SCORE as SCORE,
        ATTRITION_RISK.RISK_SCORE as RISK_SCORE,
        ATTRITION_RISK.TENURE_YEARS as TENURE_YEARS,
        ATTRITION_RISK.COMP_RATIO as COMP_RATIO,
        ATTRITION_RISK.ENGAGEMENT_SCORE as ENGAGEMENT_SCORE,
        LOCATION_COST_INDEX.COST_OF_LIVING_INDEX as COST_OF_LIVING_INDEX comment='Cost of living index (100 = US national average)',
        LOCATION_COST_INDEX.MEDIAN_RENT_1BR as MEDIAN_RENT_1BR,
        LOCATION_COST_INDEX.MEDIAN_RENT_2BR as MEDIAN_RENT_2BR,
        LOCATION_COST_INDEX.MEDIAN_HOME_PRICE as MEDIAN_HOME_PRICE,
        LOCATION_COST_INDEX.AVG_COMMUTE_MINUTES as AVG_COMMUTE_MINUTES,
        LOCATION_COST_INDEX.UNIVERSITY_PROXIMITY_SCORE as UNIVERSITY_PROXIMITY_SCORE comment='Score 0-100 based on proximity to top research universities',
        LOCATION_COST_INDEX.QUALITY_OF_LIFE_SCORE as QUALITY_OF_LIFE_SCORE comment='Composite quality of life score 0-100',
        LOCATION_COST_INDEX.TAX_BURDEN_PCT as TAX_BURDEN_PCT,
        LOCATION_COST_INDEX.OFFICE_LEASE_PSF as OFFICE_LEASE_PSF comment='Average Class A office lease rate per square foot per year',
        MARKET_BENCHMARKS.MARKET_SALARY_P25 as MARKET_SALARY_P25,
        MARKET_BENCHMARKS.MARKET_SALARY_P50 as MARKET_SALARY_P50,
        MARKET_BENCHMARKS.MARKET_SALARY_P75 as MARKET_SALARY_P75,
        MARKET_BENCHMARKS.MARKET_SALARY_P90 as MARKET_SALARY_P90,
        MARKET_BENCHMARKS.MARKET_TOTAL_COMP_P50 as MARKET_TOTAL_COMP_P50,
        MARKET_BENCHMARKS.TALENT_SUPPLY_INDEX as TALENT_SUPPLY_INDEX comment='Index 0-100 measuring available talent pool (100=abundant supply)',
        MARKET_BENCHMARKS.TALENT_DEMAND_INDEX as TALENT_DEMAND_INDEX comment='Index 0-100 measuring employer competition for talent (100=very high demand)',
        MARKET_BENCHMARKS.SUPPLY_DEMAND_RATIO as SUPPLY_DEMAND_RATIO comment='Talent supply divided by demand; <1.0 = talent shortage',
        MARKET_BENCHMARKS.TIME_TO_FILL_BENCHMARK_DAYS as TIME_TO_FILL_BENCHMARK_DAYS comment='Market benchmark for average days to fill this role type',
        MARKET_BENCHMARKS.VOLUNTARY_TURNOVER_BENCHMARK_PCT as VOLUNTARY_TURNOVER_BENCHMARK_PCT
    )
    DIMENSIONS (
        PA0000.PERNR as PERNR,
        PA0000.INFTY as INFTY,
        PA0000.SUBTY as SUBTY,
        PA0000.ENDDA as ENDDA,
        PA0000.MASSN as MASSN,
        PA0000.MASSG as MASSG,
        PA0000.STAT2 as STAT2,
        PA0000.ACTION_TEXT as ACTION_TEXT,
        PA0001.PERNR as PERNR,
        PA0001.INFTY as INFTY,
        PA0001.SUBTY as SUBTY,
        PA0001.BEGDA as BEGDA,
        PA0001.ENDDA as ENDDA,
        PA0001.BUKRS as BUKRS,
        PA0001.WERKS as WERKS,
        PA0001.BTRTL as BTRTL,
        PA0001.PERSG as PERSG,
        PA0001.PERSK as PERSK,
        PA0001.ORGEH as ORGEH,
        PA0001.PLANS as PLANS,
        PA0001.STELL as STELL,
        PA0001.KOSTL as KOSTL,
        PA0001.ABKRS as ABKRS,
        PA0002.PERNR as PERNR,
        PA0002.INFTY as INFTY,
        PA0002.SUBTY as SUBTY,
        PA0002.BEGDA as BEGDA,
        PA0002.ENDDA as ENDDA,
        PA0002.VORNA as VORNA,
        PA0002.NACHN as NACHN,
        PA0002.MIDNM as MIDNM,
        PA0002.GESCH as GESCH,
        PA0002.GBDAT as GBDAT,
        PA0002.NATIO as NATIO,
        PA0002.SPRSL as SPRSL,
        PA0006.PERNR as PERNR,
        PA0006.INFTY as INFTY,
        PA0006.SUBTY as SUBTY,
        PA0006.BEGDA as BEGDA,
        PA0006.ENDDA as ENDDA,
        PA0006.STRAS as STRAS,
        PA0006.ORT01 as ORT01,
        PA0006.ORT02 as ORT02,
        PA0006.REGIO as REGIO,
        PA0006.PSTLZ as PSTLZ,
        PA0006.LAND1 as LAND1,
        PA0008.PERNR as PERNR,
        PA0008.INFTY as INFTY,
        PA0008.SUBTY as SUBTY,
        PA0008.BEGDA as BEGDA,
        PA0008.ENDDA as ENDDA,
        PA0008.TRFAR as TRFAR,
        PA0008.TRFGB as TRFGB,
        PA0008.TRFGR as TRFGR,
        PA0008.TRFST as TRFST,
        PA0008.ANSAL as ANSAL,
        PA0008.WAESSION as WAESSION,
        PA0008.DIVGV as DIVGV,
        PA0008.BSGRD as BSGRD,
        PA0008.LGA as LGA,
        PA0014.PERNR as PERNR,
        PA0014.INFTY as INFTY,
        PA0014.SUBTY as SUBTY,
        PA0014.BEGDA as BEGDA,
        PA0014.ENDDA as ENDDA,
        PA0014.LGART as LGART,
        PA0014.WAESSION_P14 as WAESSION_P14,
        PA0014.ZESSION as ZESSION,
        PA0014.DESCRIPTION as DESCRIPTION,
        PA0041.PERNR as PERNR,
        PA0041.INFTY as INFTY,
        PA0041.SUBTY as SUBTY,
        PA0041.BEGDA as BEGDA,
        PA0041.ENDDA as ENDDA,
        PA0041.DAR01 as DAR01,
        PA0041.DAT01 as DAT01,
        PA0041.DAR02 as DAR02,
        PA0041.DAT02 as DAT02,
        PA0041.DAR03 as DAR03,
        PA0041.DAT03 as DAT03,
        PA0041.DAR04 as DAR04,
        PA0041.DAT04 as DAT04,
        HRP1000.OTYPE as OTYPE,
        HRP1000.OBJID as OBJID,
        HRP1000.PLVAR as PLVAR,
        HRP1000.ISTAT as ISTAT,
        HRP1000.BEGDA as BEGDA,
        HRP1000.ENDDA as ENDDA,
        HRP1000.SHORT as SHORT,
        HRP1000.STEXT as STEXT,
        HRP1000.LANGU as LANGU,
        HRP1000.INFTY as INFTY,
        HRP1001.OTYPE as OTYPE,
        HRP1001.OBJID as OBJID,
        HRP1001.PLVAR as PLVAR,
        HRP1001.RSIGN as RSIGN,
        HRP1001.RELAT as RELAT,
        HRP1001.BEGDA as BEGDA,
        HRP1001.ENDDA as ENDDA,
        HRP1001.SCLAS as SCLAS,
        HRP1001.SOBID as SOBID,
        HRP1001.INFTY as INFTY,
        HRP1001.RELATIONSHIP_TEXT as RELATIONSHIP_TEXT,
        HRCM_REQUISITION.REQUISITION_ID as REQUISITION_ID,
        HRCM_REQUISITION.POSITION_ID as POSITION_ID,
        HRCM_REQUISITION.JOB_CODE as JOB_CODE,
        HRCM_REQUISITION.JOB_TITLE as JOB_TITLE,
        HRCM_REQUISITION.DIVISION as DIVISION,
        HRCM_REQUISITION.LOCATION as LOCATION,
        HRCM_REQUISITION.LOCATION_KEY as LOCATION_KEY,
        HRCM_REQUISITION.COST_CENTER as COST_CENTER,
        HRCM_REQUISITION.OPEN_DATE as OPEN_DATE,
        HRCM_REQUISITION.CLOSE_DATE as CLOSE_DATE,
        HRCM_REQUISITION.STATUS as STATUS,
        HRCM_REQUISITION.HIRING_MANAGER_ID as HIRING_MANAGER_ID,
        HRCM_REQUISITION.COMP_LEVEL_MIN as COMP_LEVEL_MIN,
        HRCM_REQUISITION.COMP_LEVEL_MAX as COMP_LEVEL_MAX,
        HRCM_REQUISITION.HEADCOUNT_REQUESTED as HEADCOUNT_REQUESTED,
        HRCM_REQUISITION.ROLE_CRITICALITY as ROLE_CRITICALITY,
        HRCM_REQUISITION.JUSTIFICATION as JUSTIFICATION,
        HRCM_REQUISITION.DAYS_OPEN as DAYS_OPEN,
        HRCM_REQUISITION.PIPELINE_CANDIDATES as PIPELINE_CANDIDATES,
        HRCM_CANDIDATE.CANDIDATE_ID as CANDIDATE_ID,
        HRCM_CANDIDATE.FIRST_NAME as FIRST_NAME,
        HRCM_CANDIDATE.LAST_NAME as LAST_NAME,
        HRCM_CANDIDATE.EMAIL as EMAIL,
        HRCM_CANDIDATE.PHONE as PHONE,
        HRCM_CANDIDATE.SOURCE as SOURCE,
        HRCM_CANDIDATE.CREATE_DATE as CREATE_DATE,
        HRCM_APPLICATION.APPLICATION_ID as APPLICATION_ID,
        HRCM_APPLICATION.CANDIDATE_ID as CANDIDATE_ID,
        HRCM_APPLICATION.REQUISITION_ID as REQUISITION_ID,
        HRCM_APPLICATION.APPLY_DATE as APPLY_DATE,
        HRCM_APPLICATION.STATUS as STATUS,
        HRCM_APPLICATION.STATUS_DATE as STATUS_DATE,
        HRCM_APPLICATION.STAGE as STAGE,
        HRCM_APPLICATION.RATING as RATING,
        REQ_BUDGET_ALLOCATION.REQUISITION_ID as REQUISITION_ID,
        REQ_BUDGET_ALLOCATION.DIVISION as DIVISION,
        REQ_BUDGET_ALLOCATION.COST_CENTER as COST_CENTER,
        REQ_BUDGET_ALLOCATION.FISCAL_YEAR as FISCAL_YEAR,
        REQ_BUDGET_ALLOCATION.BUDGET_POOL as BUDGET_POOL,
        REQ_BUDGET_ALLOCATION.ALLOCATION_STATUS as ALLOCATION_STATUS,
        REQ_BUDGET_ALLOCATION.REALLOCATION_ELIGIBLE as REALLOCATION_ELIGIBLE,
        REQ_BUDGET_ALLOCATION.REALLOCATION_RECOMMENDATION as REALLOCATION_RECOMMENDATION,
        BPC_HEADCOUNT_PLAN.PLAN_ID as PLAN_ID,
        BPC_HEADCOUNT_PLAN.PERIOD as PERIOD,
        BPC_HEADCOUNT_PLAN.DIVISION_CODE as DIVISION_CODE,
        BPC_HEADCOUNT_PLAN.DIVISION_NAME as DIVISION_NAME,
        BPC_HEADCOUNT_PLAN.PLANNED_HEADCOUNT as PLANNED_HEADCOUNT,
        BPC_HEADCOUNT_PLAN.OPEN_POSITIONS as OPEN_POSITIONS,
        BPC_HEADCOUNT_PLAN.NEW_HIRES_PLANNED as NEW_HIRES_PLANNED,
        BPC_HEADCOUNT_PLAN.ATTRITION_PLANNED as ATTRITION_PLANNED,
        BPC_HEADCOUNT_PLAN.VERSION as VERSION,
        BPC_COST_PLAN.PLAN_ID as PLAN_ID,
        BPC_COST_PLAN.FISCAL_YEAR as FISCAL_YEAR,
        BPC_COST_PLAN.FISCAL_QUARTER as FISCAL_QUARTER,
        BPC_COST_PLAN.PERIOD as PERIOD,
        BPC_COST_PLAN.DIVISION_CODE as DIVISION_CODE,
        BPC_COST_PLAN.DIVISION_NAME as DIVISION_NAME,
        BPC_COST_PLAN.CURRENCY as CURRENCY,
        BPC_COST_PLAN.VERSION as VERSION,
        HCM_QUALIFICATIONS.QUAL_ID as QUAL_ID,
        HCM_QUALIFICATIONS.QUAL_NAME as QUAL_NAME,
        HCM_QUALIFICATIONS.QUAL_CATEGORY as QUAL_CATEGORY,
        HCM_QUALIFICATIONS.PROFICIENCY_SCALE as PROFICIENCY_SCALE,
        HCM_QUALIFICATIONS.STATUS as STATUS,
        HCM_EMPLOYEE_QUALS.PERNR as PERNR,
        HCM_EMPLOYEE_QUALS.QUAL_ID as QUAL_ID,
        HCM_EMPLOYEE_QUALS.PROFICIENCY as PROFICIENCY,
        HCM_EMPLOYEE_QUALS.ACQUIRED_DATE as ACQUIRED_DATE,
        HCM_EMPLOYEE_QUALS.VERIFIED as VERIFIED,
        HCM_EMPLOYEE_QUALS.VERIFIED_BY as VERIFIED_BY,
        HCM_TRAINING.PERNR as PERNR,
        HCM_TRAINING.COURSE_ID as COURSE_ID,
        HCM_TRAINING.COURSE_NAME as COURSE_NAME,
        HCM_TRAINING.DURATION_HOURS as DURATION_HOURS,
        HCM_TRAINING.START_DATE as START_DATE,
        HCM_TRAINING.END_DATE as END_DATE,
        HCM_TRAINING.STATUS as STATUS,
        HCM_TRAINING.PROVIDER as PROVIDER,
        ATTRITION_RISK.PERNR as PERNR,
        ATTRITION_RISK.RISK_CATEGORY as RISK_CATEGORY,
        ATTRITION_RISK.MODEL_VERSION as MODEL_VERSION,
        ATTRITION_RISK.SCORE_DATE as SCORE_DATE,
        ATTRITION_RISK.LAST_PROMO_MONTHS as LAST_PROMO_MONTHS,
        ATTRITION_RISK.MANAGER_RATING as MANAGER_RATING,
        ATTRITION_RISK.FLIGHT_RISK_FACTORS as FLIGHT_RISK_FACTORS,
        LOCATION_COST_INDEX.LOCATION_KEY as LOCATION_KEY,
        LOCATION_COST_INDEX.LOCATION_NAME as LOCATION_NAME,
        LOCATION_COST_INDEX.METRO_AREA as METRO_AREA,
        LOCATION_COST_INDEX.STATE_CODE as STATE_CODE,
        LOCATION_COST_INDEX.REGION as REGION,
        LOCATION_COST_INDEX.TECH_TALENT_DENSITY_RANK as TECH_TALENT_DENSITY_RANK comment='Metro rank for technology talent pool (1=highest density)',
        LOCATION_COST_INDEX.HEALTHCARE_TALENT_DENSITY_RANK as HEALTHCARE_TALENT_DENSITY_RANK comment='Metro rank for healthcare/medtech talent pool (1=highest density)',
        LOCATION_COST_INDEX.DATA_DATE as DATA_DATE,
        MARKET_BENCHMARKS.JOB_FAMILY as JOB_FAMILY,
        MARKET_BENCHMARKS.JOB_LEVEL as JOB_LEVEL,
        MARKET_BENCHMARKS.LOCATION_KEY as LOCATION_KEY,
        MARKET_BENCHMARKS.COMPETING_EMPLOYERS_COUNT as COMPETING_EMPLOYERS_COUNT comment='Number of employers competing for same talent in this metro area',
        MARKET_BENCHMARKS.BENCHMARK_SOURCE as BENCHMARK_SOURCE,
        MARKET_BENCHMARKS.EFFECTIVE_DATE as EFFECTIVE_DATE
    )
    COMMENT='Acme MedTech strategic workforce planning semantic model. Combines SAP HCM employee master data (PA infotypes 0000-0041), organizational management (HRP1000/1001), recruiting and requisitions with budget allocation and role criticality, headcount and cost planning, employee qualifications and training, attrition risk scoring, location cost-of-living and talent market data, and market salary benchmarks. Supports multi-level analysis: fact-based workforce metrics, opportunity gap analysis (where are we missing talent, what locations are underutilized, what roles face talent shortages), and location/market scenario analysis. Use LOCATION_COST_INDEX to compare rent, home prices, talent density, and quality of life across company office metro areas. Use MARKET_BENCHMARKS to identify comp gaps, talent supply-demand imbalances, and time-to-fill benchmarks by job family and location.'
    AI_VERIFIED_QUERIES (
        "0;1" AS ( 
QUESTION 'How many requisitions are there by status and what is the average budget and days open?' 
VERIFIED_AT 1776187306
VERIFIED_BY 'Semantic Model Generator'
ONBOARDING_QUESTION false
SQL 'SELECT STATUS, COUNT(*) AS REQ_COUNT, AVG(BUDGET_ALLOCATED) AS AVG_BUDGET, AVG(DAYS_OPEN) AS AVG_DAYS_OPEN FROM hrcm_requisition GROUP BY STATUS'),
        "1;1" AS ( 
QUESTION 'Which locations have the slowest time-to-fill for open requisitions and how does rent and talent density affect this?' 
VERIFIED_AT 1776187306
VERIFIED_BY 'Semantic Model Generator'
ONBOARDING_QUESTION false
SQL 'SELECT r.DIVISION, l.METRO_AREA, l.COST_OF_LIVING_INDEX, l.MEDIAN_RENT_1BR, l.HEALTHCARE_TALENT_DENSITY_RANK, COUNT(*) AS OPEN_REQS, AVG(r.DAYS_OPEN) AS AVG_DAYS_OPEN, SUM(r.BUDGET_ALLOCATED) AS TOTAL_BUDGET FROM hrcm_requisition AS r JOIN location_cost_index AS l ON r.LOCATION_KEY = l.LOCATION_KEY WHERE r.STATUS = ''Open'' GROUP BY r.DIVISION, l.METRO_AREA, l.COST_OF_LIVING_INDEX, l.MEDIAN_RENT_1BR, l.HEALTHCARE_TALENT_DENSITY_RANK ORDER BY AVG_DAYS_OPEN DESC'),
        "2;1" AS ( 
QUESTION 'How do all Acme MedTech office locations compare by cost of living, rent, talent density, and quality of life?' 
VERIFIED_AT 1776187306
VERIFIED_BY 'Semantic Model Generator'
ONBOARDING_QUESTION false
SQL 'SELECT l.LOCATION_NAME, l.METRO_AREA, l.COST_OF_LIVING_INDEX, l.MEDIAN_RENT_1BR, l.MEDIAN_HOME_PRICE, l.TECH_TALENT_DENSITY_RANK, l.HEALTHCARE_TALENT_DENSITY_RANK, l.QUALITY_OF_LIFE_SCORE, l.OFFICE_LEASE_PSF, l.TAX_BURDEN_PCT FROM location_cost_index AS l ORDER BY l.COST_OF_LIVING_INDEX DESC'),
        "3;1" AS ( 
QUESTION 'Which job families and locations face the worst talent shortages based on supply-demand ratio?' 
VERIFIED_AT 1776187306
VERIFIED_BY 'Semantic Model Generator'
ONBOARDING_QUESTION false
SQL 'SELECT m.JOB_FAMILY, m.JOB_LEVEL, l.LOCATION_NAME, m.MARKET_SALARY_P50, m.TALENT_SUPPLY_INDEX, m.TALENT_DEMAND_INDEX, m.SUPPLY_DEMAND_RATIO, m.TIME_TO_FILL_BENCHMARK_DAYS, m.COMPETING_EMPLOYERS_COUNT FROM market_benchmarks AS m JOIN location_cost_index AS l ON m.LOCATION_KEY = l.LOCATION_KEY WHERE m.SUPPLY_DEMAND_RATIO < 1.0 ORDER BY m.SUPPLY_DEMAND_RATIO ASC LIMIT 20'),
        "4;1" AS ( 
QUESTION 'What critical open roles are at risk of going unfilled and what budget reallocation options exist?' 
VERIFIED_AT 1776187306
VERIFIED_BY 'Semantic Model Generator'
ONBOARDING_QUESTION false
SQL 'SELECT r.DIVISION, r.LOCATION, r.ROLE_CRITICALITY, r.JUSTIFICATION, COUNT(*) AS OPEN_REQS, SUM(r.BUDGET_ALLOCATED) AS TOTAL_BUDGET, AVG(r.DAYS_OPEN) AS AVG_DAYS_OPEN, b.REALLOCATION_ELIGIBLE, b.REALLOCATION_RECOMMENDATION FROM hrcm_requisition AS r JOIN req_budget_allocation AS b ON r.REQUISITION_ID = b.REQUISITION_ID WHERE r.STATUS = ''Open'' AND r.ROLE_CRITICALITY = ''Critical'' GROUP BY r.DIVISION, r.LOCATION, r.ROLE_CRITICALITY, r.JUSTIFICATION, b.REALLOCATION_ELIGIBLE, b.REALLOCATION_RECOMMENDATION ORDER BY AVG_DAYS_OPEN DESC'),
        "5;1" AS ( 
QUESTION 'What are the top flight risk factors for high-risk employees and how do compensation ratios relate?' 
VERIFIED_AT 1776187306
VERIFIED_BY 'Semantic Model Generator'
ONBOARDING_QUESTION false
SQL 'SELECT a.RISK_CATEGORY, a.FLIGHT_RISK_FACTORS, COUNT(*) AS EMP_COUNT, AVG(a.RISK_SCORE) AS AVG_RISK, AVG(a.COMP_RATIO) AS AVG_COMP_RATIO, AVG(a.TENURE_YEARS) AS AVG_TENURE FROM attrition_risk AS a WHERE a.RISK_CATEGORY = ''High'' GROUP BY a.RISK_CATEGORY, a.FLIGHT_RISK_FACTORS ORDER BY EMP_COUNT DESC'),
        "6;1" AS ( 
QUESTION 'What is the 2026 headcount and cost plan by division with actual versus planned variance?' 
VERIFIED_AT 1776187306
VERIFIED_BY 'Semantic Model Generator'
ONBOARDING_QUESTION false
SQL 'SELECT h.DIVISION_NAME, h.PERIOD, h.PLANNED_HEADCOUNT, h.ACTUAL_HEADCOUNT, h.OPEN_POSITIONS, c.PLANNED_LABOR_COST, c.ACTUAL_LABOR_COST, c.CONTRACTOR_COST FROM bpc_headcount_plan AS h JOIN bpc_cost_plan AS c ON h.DIVISION_CODE = c.DIVISION_CODE AND h.PERIOD = c.PERIOD WHERE h.FISCAL_YEAR = 2026 ORDER BY h.DIVISION_NAME, h.PERIOD'),
        "7;1" AS ( 
QUESTION 'What hiring opportunities are we missing by not optimizing location selection based on cost of living versus talent availability?' 
VERIFIED_AT 1776187306
VERIFIED_BY 'Semantic Model Generator'
ONBOARDING_QUESTION false
SQL 'SELECT l.LOCATION_NAME, l.METRO_AREA, l.COST_OF_LIVING_INDEX, l.MEDIAN_RENT_1BR, l.QUALITY_OF_LIFE_SCORE, l.HEALTHCARE_TALENT_DENSITY_RANK, COUNT(DISTINCT r.REQUISITION_ID) AS TOTAL_REQS, SUM(CASE WHEN r.STATUS = ''Open'' THEN 1 ELSE 0 END) AS OPEN_REQS, AVG(CASE WHEN r.STATUS = ''Open'' THEN r.DAYS_OPEN END) AS AVG_DAYS_OPEN_FOR_OPEN FROM location_cost_index AS l LEFT JOIN hrcm_requisition AS r ON l.LOCATION_KEY = r.LOCATION_KEY GROUP BY l.LOCATION_NAME, l.METRO_AREA, l.COST_OF_LIVING_INDEX, l.MEDIAN_RENT_1BR, l.QUALITY_OF_LIFE_SCORE, l.HEALTHCARE_TALENT_DENSITY_RANK ORDER BY l.COST_OF_LIVING_INDEX DESC'),
        "8;1" AS ( 
QUESTION 'What is the application pipeline for open requisitions by stage and status?' 
VERIFIED_AT 1776187306
VERIFIED_BY 'Semantic Model Generator'
ONBOARDING_QUESTION false
SQL 'SELECT a.STAGE, a.STATUS, COUNT(*) AS APP_COUNT, AVG(a.RATING) AS AVG_RATING FROM hrcm_application AS a JOIN hrcm_requisition AS r ON a.REQUISITION_ID = r.REQUISITION_ID WHERE r.STATUS = ''Open'' GROUP BY a.STAGE, a.STATUS ORDER BY a.STAGE'),
        "9;1" AS ( 
QUESTION 'Where should we prioritize hiring based on role criticality, location costs, and talent density?' 
VERIFIED_AT 1776187306
VERIFIED_BY 'Semantic Model Generator'
ONBOARDING_QUESTION false
SQL 'SELECT r.DIVISION, l.METRO_AREA, l.REGION, r.ROLE_CRITICALITY, COUNT(*) AS REQ_COUNT, SUM(r.BUDGET_ALLOCATED) AS TOTAL_BUDGET, AVG(r.DAYS_OPEN) AS AVG_DAYS, l.COST_OF_LIVING_INDEX, l.HEALTHCARE_TALENT_DENSITY_RANK, l.OFFICE_LEASE_PSF FROM hrcm_requisition AS r JOIN location_cost_index AS l ON r.LOCATION_KEY = l.LOCATION_KEY WHERE r.STATUS IN (''Open'', ''On Hold'') GROUP BY r.DIVISION, l.METRO_AREA, l.REGION, r.ROLE_CRITICALITY, l.COST_OF_LIVING_INDEX, l.HEALTHCARE_TALENT_DENSITY_RANK, l.OFFICE_LEASE_PSF ORDER BY r.ROLE_CRITICALITY, AVG_DAYS DESC')
    );


/*==============================================================================
  SECTION 3: CORTEX AGENT

  The agent orchestrates tools to answer questions:
    workforce_analyst  Cortex Analyst over the semantic view (text-to-SQL)
    data_to_chart      draws charts from the results
  Find it in Snowsight under AI & ML > Snowflake Intelligence (or Agents).
==============================================================================*/
CREATE OR REPLACE AGENT WORKFORCE_PLANNING_AGENT
    COMMENT = 'Workforce planning agent (synthetic SAP HCM data)'
    PROFILE = '{"display_name": "Workforce Planning Assistant", "color": "blue"}'
    FROM SPECIFICATION $$
models:
  orchestration: auto

instructions:
  response: >
    You are a strategic workforce planning analyst for Acme MedTech. Answer concisely,
    lead with the number or recommendation, and show a small table when comparing groups.
    All data is synthetic demo data modeled on SAP HCM.
  orchestration: >
    Use workforce_analyst for any question about headcount, compensation, attrition,
    recruiting, requisition budgets, skills, training, headcount/cost plans, location
    cost of living, or market salary benchmarks. For relocation or new-site scenarios,
    compare LOCATION_COST_INDEX and MARKET_BENCHMARKS across the locations involved.
  sample_questions:
    - question: "What is our current headcount by division?"
    - question: "What would happen if we moved our Fremont engineering workforce to Dallas?"
    - question: "What are the key drivers of workforce cost?"
    - question: "If we opened a new site in Denver, how would it compare to current locations?"
    - question: "Which critical open roles are at risk of going unfilled?"

tools:
  - tool_spec:
      type: cortex_analyst_text_to_sql
      name: workforce_analyst
      description: >
        Text-to-SQL over SAP HCM workforce data (PA infotypes, org management, recruiting,
        BPC plans, skills, attrition risk) plus location cost index and market salary benchmarks.
  - tool_spec:
      type: data_to_chart
      name: data_to_chart
      description: Generates charts from query results

tool_resources:
  workforce_analyst:
    semantic_view: SAP_WORKFORCE_PLANNING.DEMO.WORKFORCE_PLANNING_SV
    execution_environment:
      type: warehouse
      warehouse: WORKFORCE_PLANNING_WH
$$;


/*==============================================================================
  SECTION 4 (OPTIONAL): GENERATE NEW DATA

  Skip this unless you want a different dataset. A Python stored procedure
  (code in 2_setup_scripts/generate_workforce_data.py) builds all 21 tables
  in memory and overwrites the ones loaded in Section 1.

    seed     42 = the shipped example data; any other number = a new company
    company  name used in the data (e.g. training course names)

  Takes ~2-3 minutes. The semantic view and agent keep working because the
  table and column names do not change.
==============================================================================*/

-- 4a. Copy the generator code from the workspace to the stage.
SET COPY_CODE_CMD = 'COPY FILES INTO @SETUP_STAGE/code/ FROM ''snow://workspace/'
    || $WORKSPACE_FQN || '/versions/head/' || $REPO_FOLDER || '2_setup_scripts/'' '
    || 'FILES = (''generate_workforce_data.py'')';
EXECUTE IMMEDIATE $COPY_CODE_CMD;

-- 4b. Register the procedure. The handler is main(session, seed, company).
CREATE OR REPLACE PROCEDURE GENERATE_WORKFORCE_DATA(SEED INT, COMPANY STRING)
    RETURNS STRING
    LANGUAGE PYTHON
    RUNTIME_VERSION = '3.11'
    PACKAGES = ('snowflake-snowpark-python', 'pandas', 'numpy', 'pyarrow')
    IMPORTS = ('@SETUP_STAGE/code/generate_workforce_data.py')
    HANDLER = 'generate_workforce_data.main'
    COMMENT = 'Regenerates the 21 synthetic SAP HCM tables. Seed 42 = example data.';

-- 4c. Run it. Uncomment and pick a seed:
-- CALL GENERATE_WORKFORCE_DATA(7, 'Acme MedTech');


/*==============================================================================
  SECTION 5: CHECKS
==============================================================================*/

-- Row counts (expect PA0000 = 189,728 and MARKET_BENCHMARKS = 1,080 for seed 42)
SELECT table_name, row_count
FROM SAP_WORKFORCE_PLANNING.INFORMATION_SCHEMA.TABLES
WHERE table_schema = 'DEMO' AND table_type = 'BASE TABLE'
ORDER BY table_name;

-- The semantic view answers a query
SELECT * FROM SEMANTIC_VIEW(
    WORKFORCE_PLANNING_SV
    DIMENSIONS LOCATION_COST_INDEX.LOCATION_NAME, LOCATION_COST_INDEX.METRO_AREA
) LIMIT 5;

-- The agent exists
SHOW AGENTS LIKE 'WORKFORCE_PLANNING_AGENT';

-- Clean up everything (uncomment to run):
-- DROP DATABASE IF EXISTS SAP_WORKFORCE_PLANNING;
-- DROP WAREHOUSE IF EXISTS WORKFORCE_PLANNING_WH;
