"""Synthetic SAP HCM workforce data generator for the Workforce Planning demo.

Used two ways:
  * In Snowflake: setup.sql registers this file as the stored procedure
    GENERATE_WORKFORCE_DATA(seed, company). Handler: main(session, seed, company).
  * Locally:      python generate_workforce_data.py --parquet ../1_example_data
    (rewrites the example parquet files; needs pandas, numpy, pyarrow)

Seed 42 reproduces the shipped example data exactly. Any other seed gives a new,
statistically similar company (~62K employee records, 21 tables, ~1.6M rows).
"""
import random
import string
from datetime import timedelta, date

import numpy as np
import pandas as pd


def build_tables(seed=42, COMPANY="Acme MedTech"):
    """Return [(TABLE_NAME, DataFrame), ...] for all 21 tables."""
    random.seed(seed)
    np.random.seed(seed)

    # ── Reference Data (fictional medtech company) ───────────────────────────────

    DIVISIONS = {
        "1000": {"name": "MedSurg", "abbr": "MS"},
        "2000": {"name": "Cardiology", "abbr": "CRD"},
        "3000": {"name": "Rhythm Management", "abbr": "RM"},
        "4000": {"name": "Neuromodulation", "abbr": "NM"},
        "5000": {"name": "Endoscopy", "abbr": "ENDO"},
        "6000": {"name": "Interventional Cardiology", "abbr": "IC"},
        "7000": {"name": "Peripheral Interventions", "abbr": "PI"},
        "8000": {"name": "Corporate", "abbr": "CORP"},
    }

    DEPARTMENTS = [
        "Engineering", "Manufacturing", "Quality Assurance", "Regulatory Affairs",
        "Research & Development", "Clinical Affairs", "Sales", "Marketing",
        "Supply Chain", "Finance", "Human Resources", "Information Technology",
        "Legal", "Operations", "Customer Service", "Medical Affairs",
        "Product Management", "Field Service", "Training & Education", "Procurement",
    ]

    JOB_FAMILIES = {
        "ENG": {"name": "Engineering", "jobs": [
            ("ENG01", "Associate Engineer"), ("ENG02", "Engineer"),
            ("ENG03", "Senior Engineer"), ("ENG04", "Staff Engineer"),
            ("ENG05", "Principal Engineer"), ("ENG06", "Fellow"),
        ]},
        "MFG": {"name": "Manufacturing", "jobs": [
            ("MFG01", "Production Associate"), ("MFG02", "Production Technician"),
            ("MFG03", "Senior Technician"), ("MFG04", "Production Supervisor"),
            ("MFG05", "Manufacturing Manager"),
        ]},
        "QA": {"name": "Quality", "jobs": [
            ("QA01", "Quality Inspector"), ("QA02", "Quality Engineer"),
            ("QA03", "Senior Quality Engineer"), ("QA04", "Quality Manager"),
        ]},
        "SLS": {"name": "Sales", "jobs": [
            ("SLS01", "Sales Associate"), ("SLS02", "Territory Manager"),
            ("SLS03", "Regional Sales Manager"), ("SLS04", "Area VP Sales"),
            ("SLS05", "VP Sales"),
        ]},
        "MKT": {"name": "Marketing", "jobs": [
            ("MKT01", "Marketing Coordinator"), ("MKT02", "Marketing Manager"),
            ("MKT03", "Senior Marketing Manager"), ("MKT04", "Director Marketing"),
        ]},
        "FIN": {"name": "Finance", "jobs": [
            ("FIN01", "Financial Analyst"), ("FIN02", "Senior Financial Analyst"),
            ("FIN03", "Finance Manager"), ("FIN04", "Director Finance"),
        ]},
        "HR": {"name": "Human Resources", "jobs": [
            ("HR01", "HR Coordinator"), ("HR02", "HR Business Partner"),
            ("HR03", "Senior HRBP"), ("HR04", "HR Director"),
        ]},
        "IT": {"name": "Information Technology", "jobs": [
            ("IT01", "IT Support Specialist"), ("IT02", "Systems Analyst"),
            ("IT03", "Senior Developer"), ("IT04", "IT Manager"),
            ("IT05", "IT Director"),
        ]},
        "OPS": {"name": "Operations", "jobs": [
            ("OPS01", "Operations Associate"), ("OPS02", "Operations Analyst"),
            ("OPS03", "Operations Manager"), ("OPS04", "Director Operations"),
        ]},
        "RD": {"name": "R&D", "jobs": [
            ("RD01", "Research Associate"), ("RD02", "Scientist"),
            ("RD03", "Senior Scientist"), ("RD04", "Principal Scientist"),
            ("RD05", "R&D Director"),
        ]},
        "REG": {"name": "Regulatory", "jobs": [
            ("REG01", "Regulatory Specialist"), ("REG02", "Senior Regulatory Specialist"),
            ("REG03", "Regulatory Manager"), ("REG04", "Director Regulatory"),
        ]},
        "MGT": {"name": "Management", "jobs": [
            ("MGT01", "Team Lead"), ("MGT02", "Manager"), ("MGT03", "Senior Manager"),
            ("MGT04", "Director"), ("MGT05", "Vice President"),
            ("MGT06", "Senior Vice President"), ("MGT07", "C-Suite"),
        ]},
    }

    US_LOCATIONS = {
        "MARL": {"city": "Marlborough", "state": "MA", "zip": "01752", "type": "HQ"},
        "MGRV": {"city": "Maple Grove", "state": "MN", "zip": "55311", "type": "Major"},
        "ARDN": {"city": "Arden Hills", "state": "MN", "zip": "55112", "type": "Major"},
        "VALE": {"city": "Valencia", "state": "CA", "zip": "91355", "type": "Major"},
        "SPEN": {"city": "Spencer", "state": "IN", "zip": "47460", "type": "Manufacturing"},
        "COVI": {"city": "Covington", "state": "GA", "zip": "30014", "type": "Manufacturing"},
        "FREM": {"city": "Fremont", "state": "CA", "zip": "94538", "type": "R&D"},
        "QUCY": {"city": "Quincy", "state": "MA", "zip": "02169", "type": "Office"},
        "NATK": {"city": "Natick", "state": "MA", "zip": "01760", "type": "Office"},
        "HTFD": {"city": "Hartford", "state": "CT", "zip": "06103", "type": "Field"},
        "CHGO": {"city": "Chicago", "state": "IL", "zip": "60601", "type": "Field"},
        "DALS": {"city": "Dallas", "state": "TX", "zip": "75201", "type": "Field"},
        "ATLA": {"city": "Atlanta", "state": "GA", "zip": "30301", "type": "Field"},
        "MIAM": {"city": "Miami", "state": "FL", "zip": "33101", "type": "Field"},
        "DENV": {"city": "Denver", "state": "CO", "zip": "80201", "type": "Field"},
    }

    LOC_WEIGHTS = [0.18, 0.15, 0.12, 0.08, 0.06, 0.05, 0.05, 0.04, 0.04, 0.03, 0.04, 0.04, 0.04, 0.04, 0.04]

    COMP_BANDS = {
        1: (45000, 65000), 2: (55000, 85000), 3: (75000, 110000),
        4: (95000, 140000), 5: (120000, 180000), 6: (150000, 220000),
        7: (180000, 280000), 8: (250000, 400000), 9: (350000, 600000),
    }

    FIRST_NAMES_M = [
        "James","John","Robert","Michael","David","William","Richard","Joseph","Thomas","Charles",
        "Christopher","Daniel","Matthew","Anthony","Mark","Donald","Steven","Paul","Andrew","Joshua",
        "Kenneth","Kevin","Brian","George","Timothy","Ronald","Edward","Jason","Jeffrey","Ryan",
        "Jacob","Nicholas","Gary","Eric","Jonathan","Stephen","Larry","Justin","Scott","Brandon",
        "Benjamin","Samuel","Raymond","Gregory","Frank","Alexander","Patrick","Jack","Dennis","Jerry",
        "Tyler","Aaron","Jose","Nathan","Henry","Peter","Adam","Douglas","Zachary","Walter",
    ]
    FIRST_NAMES_F = [
        "Mary","Patricia","Jennifer","Linda","Barbara","Elizabeth","Susan","Jessica","Sarah","Karen",
        "Lisa","Nancy","Betty","Margaret","Sandra","Ashley","Dorothy","Kimberly","Emily","Donna",
        "Michelle","Carol","Amanda","Melissa","Deborah","Stephanie","Rebecca","Sharon","Laura","Cynthia",
        "Kathleen","Amy","Angela","Shirley","Anna","Brenda","Pamela","Emma","Nicole","Helen",
        "Samantha","Katherine","Christine","Debra","Rachel","Carolyn","Janet","Catherine","Maria","Heather",
        "Diane","Ruth","Julie","Olivia","Joyce","Virginia","Victoria","Kelly","Lauren","Christina",
    ]
    LAST_NAMES = [
        "Smith","Johnson","Williams","Brown","Jones","Garcia","Miller","Davis","Rodriguez","Martinez",
        "Hernandez","Lopez","Gonzalez","Wilson","Anderson","Thomas","Taylor","Moore","Jackson","Martin",
        "Lee","Perez","Thompson","White","Harris","Sanchez","Clark","Ramirez","Lewis","Robinson",
        "Walker","Young","Allen","King","Wright","Scott","Torres","Nguyen","Hill","Flores",
        "Green","Adams","Nelson","Baker","Hall","Rivera","Campbell","Mitchell","Carter","Roberts",
        "Chen","Wu","Kim","Singh","Patel","Shah","O'Brien","Murphy","Sullivan","Walsh",
        "Costa","Santos","Liu","Wang","Zhang","Yang","Park","Choi","Reeves","Foster",
        "Reed","Cook","Morgan","Bell","Murphy","Bailey","Cooper","Richardson","Cox","Howard",
    ]

    STREET_NAMES = [
        "Main St","Oak Ave","Maple Dr","Cedar Ln","Elm St","Pine Rd","Washington Blvd",
        "Park Ave","Lake Dr","Hill Rd","Forest Way","River Rd","Spring St","Valley Dr",
        "Meadow Ln","Sunset Blvd","Highland Ave","Lincoln Way","Franklin St","Adams Rd",
    ]

    SKILLS_CATALOG = [
        ("SK001","Six Sigma","Quality"),("SK002","Lean Manufacturing","Operations"),
        ("SK003","Project Management","Management"),("SK004","Python Programming","Technology"),
        ("SK005","SQL Database","Technology"),("SK006","Statistical Analysis","Analytics"),
        ("SK007","Medical Device Regulations","Regulatory"),("SK008","FDA 510(k)","Regulatory"),
        ("SK009","ISO 13485","Quality"),("SK010","GMP Compliance","Quality"),
        ("SK011","CAD/CAM Design","Engineering"),("SK012","Failure Mode Analysis","Engineering"),
        ("SK013","Clinical Trial Design","Clinical"),("SK014","Biocompatibility Testing","R&D"),
        ("SK015","Supply Chain Optimization","Operations"),("SK016","SAP ERP","Technology"),
        ("SK017","Salesforce CRM","Technology"),("SK018","Data Visualization","Analytics"),
        ("SK019","Machine Learning","Technology"),("SK020","Presentation Skills","Soft Skills"),
        ("SK021","Leadership","Soft Skills"),("SK022","Negotiation","Soft Skills"),
        ("SK023","Electrical Engineering","Engineering"),("SK024","Mechanical Engineering","Engineering"),
        ("SK025","Biomedical Engineering","Engineering"),("SK026","Risk Management","Quality"),
        ("SK027","Change Management","Management"),("SK028","Agile/Scrum","Management"),
        ("SK029","Financial Modeling","Finance"),("SK030","Strategic Planning","Management"),
    ]

    TRAINING_COURSES = [
        ("TR001","New Hire Orientation",8),("TR002","GMP Fundamentals",16),
        ("TR003","Clean Room Protocols",8),("TR004","Medical Device Safety",16),
        ("TR005","Quality Management Systems",24),("TR006","Lean Six Sigma Green Belt",40),
        ("TR007","Lean Six Sigma Black Belt",80),("TR008","Project Management Professional",40),
        ("TR009","FDA Regulatory Basics",16),("TR010","ISO 13485 Internal Auditor",24),
        ("TR011","Leadership Development Program",80),("TR012","Advanced Statistical Methods",24),
        ("TR013","Python for Data Science",40),("TR014","SAP Navigation",16),
        ("TR015","Cybersecurity Awareness",4),("TR016","Diversity & Inclusion",8),
        ("TR017","Ethics & Compliance",4),("TR018","Conflict Resolution",8),
        ("TR019","Presentation Excellence",16),("TR020","Financial Acumen",16),
    ]

    ACTION_TYPES = {
        "01": "Hire", "02": "Rehire", "03": "Transfer", "04": "Promotion",
        "05": "Demotion", "06": "Pay Change", "07": "Org Reassignment",
        "10": "Voluntary Termination", "11": "Involuntary Termination",
        "12": "Retirement", "13": "Leave of Absence", "14": "Return from Leave",
    }

    ACTION_REASONS = {
        "01": ["New Position", "Replacement", "Expansion"],
        "02": ["Boomerang", "Seasonal"],
        "03": ["Business Need", "Employee Request", "Reorganization"],
        "04": ["Merit", "Role Expansion", "Succession Plan"],
        "05": ["Performance", "Restructure"],
        "06": ["Annual Review", "Market Adjustment", "Equity Adjustment"],
        "07": ["Reorg", "Merger Integration", "Cost Center Change"],
        "10": ["Better Opportunity", "Relocation", "Career Change", "Compensation", "Work-Life Balance"],
        "11": ["Performance", "Policy Violation", "Position Elimination", "Restructuring"],
        "12": ["Normal Retirement", "Early Retirement"],
        "13": ["Medical", "Personal", "Parental", "Military"],
        "14": ["End of Leave"],
    }

    PAY_SCALE_AREAS = {"PS01": "Northeast", "PS02": "Midwest", "PS03": "West Coast", "PS04": "Southeast", "PS05": "Mountain"}
    PAY_SCALE_TYPES = {"M": "Monthly", "B": "Biweekly", "H": "Hourly"}

    START_DATE = date(2020, 1, 1)
    END_DATE = date(2026, 3, 31)
    TARGET_HEADCOUNT = 47000
    INITIAL_HEADCOUNT = 38000

    print("=" * 60)
    print(f"{COMPANY} Workforce Planning - Synthetic Data Generator")
    print("=" * 60)

    # ── Helper Functions ──────────────────────────────────────────────────────────

    def gen_employee_id():
        return f"{random.randint(10000000, 99999999):08d}"

    def gen_date_between(start, end):
        delta = (end - start).days
        if delta <= 0:
            return start
        return start + timedelta(days=random.randint(0, delta))

    def seasonal_hire_date(year):
        month_weights = [0.06, 0.07, 0.09, 0.10, 0.09, 0.11, 0.08, 0.07, 0.10, 0.08, 0.06, 0.09]
        month = random.choices(range(1, 13), weights=month_weights, k=1)[0]
        day = random.randint(1, 28)
        return date(year, month, day)

    def assign_comp_level(job_code):
        code_num = int("".join(filter(str.isdigit, job_code)))
        if code_num <= 1:
            return random.choice([1, 2])
        elif code_num <= 2:
            return random.choice([2, 3])
        elif code_num <= 3:
            return random.choice([3, 4])
        elif code_num <= 4:
            return random.choice([4, 5])
        elif code_num <= 5:
            return random.choice([5, 6])
        elif code_num <= 6:
            return random.choice([6, 7])
        else:
            return random.choice([7, 8])

    def gen_salary(level):
        low, high = COMP_BANDS[level]
        salary = int(np.random.normal((low + high) / 2, (high - low) / 6))
        return max(low, min(high, salary))

    def gen_address(loc_key):
        loc = US_LOCATIONS[loc_key]
        num = random.randint(1, 9999)
        street = random.choice(STREET_NAMES)
        apt = f"Apt {random.randint(1, 400)}" if random.random() < 0.3 else ""
        return num, street, apt, loc["city"], loc["state"], loc["zip"]

    def attrition_probability(tenure_years, level, year):
        base = 0.12
        if tenure_years < 1:
            base *= 1.8
        elif tenure_years < 2:
            base *= 1.3
        elif tenure_years > 10:
            base *= 0.6
        if level >= 6:
            base *= 0.7
        if year in [2020, 2021]:
            base *= 0.85
        elif year == 2022:
            base *= 1.25
        return base

    # ── Build Org Structure ──────────────────────────────────────────────────────

    print("\n[1/7] Building org structure...")
    org_units = []
    positions = []
    org_unit_id = 50000000
    position_id = 60000000

    for div_code, div_info in DIVISIONS.items():
        org_units.append({
            "OBJID": str(org_unit_id),
            "OTYPE": "O",
            "SHORT": div_info["abbr"],
            "STEXT": div_info["name"],
            "BEGDA": START_DATE,
            "ENDDA": date(9999, 12, 31),
            "PARENT_ID": "00000000",
        })
        div_org_id = str(org_unit_id)
        org_unit_id += 1

        selected_depts = random.sample(DEPARTMENTS, k=random.randint(6, 12))
        for dept in selected_depts:
            org_units.append({
                "OBJID": str(org_unit_id),
                "OTYPE": "O",
                "SHORT": dept[:8],
                "STEXT": f"{div_info['name']} - {dept}",
                "BEGDA": START_DATE,
                "ENDDA": date(9999, 12, 31),
                "PARENT_ID": div_org_id,
            })
            dept_org_id = str(org_unit_id)
            org_unit_id += 1

            for team_num in range(1, random.randint(2, 5)):
                org_units.append({
                    "OBJID": str(org_unit_id),
                    "OTYPE": "O",
                    "SHORT": f"T{team_num:02d}",
                    "STEXT": f"{dept} Team {team_num}",
                    "BEGDA": START_DATE,
                    "ENDDA": date(9999, 12, 31),
                    "PARENT_ID": dept_org_id,
                })
                org_unit_id += 1

    all_families = list(JOB_FAMILIES.keys())
    all_jobs_flat = []
    for fam_code, fam_info in JOB_FAMILIES.items():
        for jc, jt in fam_info["jobs"]:
            all_jobs_flat.append((jc, jt, fam_code))

    for ou in org_units:
        if ou["PARENT_ID"] != "00000000":
            num_positions = random.randint(3, 15)
            for _ in range(num_positions):
                jc, jt, fam = random.choice(all_jobs_flat)
                positions.append({
                    "OBJID": str(position_id),
                    "OTYPE": "S",
                    "SHORT": jc,
                    "STEXT": jt,
                    "BEGDA": START_DATE,
                    "ENDDA": date(9999, 12, 31),
                    "ORG_UNIT_ID": ou["OBJID"],
                    "JOB_CODE": jc,
                    "JOB_FAMILY": fam,
                })
                position_id += 1

    positions_by_job = {}
    for p in positions:
        positions_by_job.setdefault(p["JOB_CODE"], []).append(p)

    print(f"   Created {len(org_units)} org units and {len(positions)} positions")

    # ── Generate Employee Population ─────────────────────────────────────────────

    print("\n[2/7] Generating employee population...")

    employees = []
    employee_ids = set()
    loc_keys = list(US_LOCATIONS.keys())

    for i in range(TARGET_HEADCOUNT + 15000):
        eid = gen_employee_id()
        while eid in employee_ids:
            eid = gen_employee_id()
        employee_ids.add(eid)

        gender = random.choices(["M", "F"], weights=[0.52, 0.48], k=1)[0]
        if gender == "M":
            first = random.choice(FIRST_NAMES_M)
        else:
            first = random.choice(FIRST_NAMES_F)
        last = random.choice(LAST_NAMES)
        middle = random.choice(string.ascii_uppercase)

        dob = gen_date_between(date(1960, 1, 1), date(2002, 12, 31))

        if i < INITIAL_HEADCOUNT:
            hire_year = random.choices(
                range(2005, 2020),
                weights=[0.02, 0.03, 0.04, 0.05, 0.05, 0.06, 0.07, 0.07, 0.08, 0.08, 0.09, 0.09, 0.08, 0.10, 0.09],
                k=1
            )[0]
            hire_date = seasonal_hire_date(max(hire_year, 2005))
            if hire_date < START_DATE:
                hire_date = gen_date_between(date(hire_year, 1, 1), date(hire_year, 12, 28))
        else:
            hire_year = random.choices(
                range(2020, 2027),
                weights=[0.10, 0.08, 0.18, 0.18, 0.16, 0.16, 0.14],
                k=1
            )[0]
            hire_date = seasonal_hire_date(min(hire_year, 2026))

        div_code = random.choice(list(DIVISIONS.keys()))
        loc_key = random.choices(loc_keys, weights=LOC_WEIGHTS, k=1)[0]
        jc, jt, fam = random.choice(all_jobs_flat)
        comp_level = assign_comp_level(jc)

        pos_candidates = positions_by_job.get(jc, [])
        if pos_candidates:
            pos = random.choice(pos_candidates)
            position_id_val = pos["OBJID"]
            org_unit_val = pos["ORG_UNIT_ID"]
        else:
            position_id_val = str(random.choice(positions)["OBJID"])
            org_unit_val = random.choice(org_units)["OBJID"]

        salary = gen_salary(comp_level)

        employees.append({
            "PERNR": eid,
            "FIRST_NAME": first,
            "LAST_NAME": last,
            "MIDDLE_INITIAL": middle,
            "GENDER": gender,
            "DOB": dob,
            "HIRE_DATE": hire_date,
            "DIVISION_CODE": div_code,
            "LOCATION_KEY": loc_key,
            "JOB_CODE": jc,
            "JOB_TITLE": jt,
            "JOB_FAMILY": fam,
            "COMP_LEVEL": comp_level,
            "SALARY": salary,
            "POSITION_ID": position_id_val,
            "ORG_UNIT_ID": org_unit_val,
            "STATUS": "A",
            "COST_CENTER": f"CC{div_code}{random.randint(100,999)}",
        })

    print(f"   Generated {len(employees)} total employee records")

    # ── Generate Events (PA0000) ─────────────────────────────────────────────────

    print("\n[3/7] Generating event history...")

    events = []
    active_employees = {}
    terminated_employees = set()

    for emp in employees:
        if emp["HIRE_DATE"] < START_DATE:
            active_employees[emp["PERNR"]] = emp
        elif emp["HIRE_DATE"] <= END_DATE:
            events.append({
                "PERNR": emp["PERNR"],
                "INFTY": "0000",
                "SUBTY": "",
                "BEGDA": emp["HIRE_DATE"],
                "ENDDA": date(9999, 12, 31),
                "MASSN": "01",
                "MASSG": random.choice(ACTION_REASONS["01"]),
                "STAT2": "3",
                "ACTION_TEXT": "Hire",
            })
            active_employees[emp["PERNR"]] = emp

    for year in range(2020, 2027):
        year_start = date(year, 1, 1)
        year_end = min(date(year, 12, 31), END_DATE)
        if year_start > END_DATE:
            break

        active_list = [eid for eid in active_employees if eid not in terminated_employees]

        for eid in active_list:
            emp = active_employees[eid]
            tenure = (year_start - emp["HIRE_DATE"]).days / 365.25
            prob = attrition_probability(tenure, emp["COMP_LEVEL"], year)

            if random.random() < prob:
                term_date = gen_date_between(year_start, year_end)
                if emp["COMP_LEVEL"] >= 7 and random.random() < 0.15:
                    action = "12"
                elif random.random() < 0.65:
                    action = "10"
                else:
                    action = "11"
                events.append({
                    "PERNR": eid,
                    "INFTY": "0000",
                    "SUBTY": "",
                    "BEGDA": term_date,
                    "ENDDA": date(9999, 12, 31),
                    "MASSN": action,
                    "MASSG": random.choice(ACTION_REASONS[action]),
                    "STAT2": "0",
                    "ACTION_TEXT": ACTION_TYPES[action],
                })
                terminated_employees.add(eid)
                continue

            if random.random() < 0.08:
                promo_date = gen_date_between(
                    date(year, max(1, random.choices([3, 6, 9, 12], weights=[0.4, 0.2, 0.2, 0.2], k=1)[0]), 1),
                    year_end
                )
                events.append({
                    "PERNR": eid,
                    "INFTY": "0000",
                    "SUBTY": "",
                    "BEGDA": promo_date,
                    "ENDDA": date(9999, 12, 31),
                    "MASSN": "04",
                    "MASSG": random.choice(ACTION_REASONS["04"]),
                    "STAT2": "3",
                    "ACTION_TEXT": "Promotion",
                })
                emp["COMP_LEVEL"] = min(9, emp["COMP_LEVEL"] + 1)
                emp["SALARY"] = gen_salary(emp["COMP_LEVEL"])

            if random.random() < 0.05:
                xfer_date = gen_date_between(year_start, year_end)
                new_div = random.choice(list(DIVISIONS.keys()))
                events.append({
                    "PERNR": eid,
                    "INFTY": "0000",
                    "SUBTY": "",
                    "BEGDA": xfer_date,
                    "ENDDA": date(9999, 12, 31),
                    "MASSN": "03",
                    "MASSG": random.choice(ACTION_REASONS["03"]),
                    "STAT2": "3",
                    "ACTION_TEXT": "Transfer",
                })
                emp["DIVISION_CODE"] = new_div

            if random.random() < 0.25:
                pay_date = gen_date_between(date(year, 3, 1), date(year, 4, 30))
                events.append({
                    "PERNR": eid,
                    "INFTY": "0000",
                    "SUBTY": "",
                    "BEGDA": pay_date,
                    "ENDDA": date(9999, 12, 31),
                    "MASSN": "06",
                    "MASSG": random.choice(ACTION_REASONS["06"]),
                    "STAT2": "3",
                    "ACTION_TEXT": "Pay Change",
                })
                emp["SALARY"] = int(emp["SALARY"] * (1 + np.random.normal(0.035, 0.015)))

    for emp in employees:
        if emp["HIRE_DATE"] < START_DATE:
            events.append({
                "PERNR": emp["PERNR"],
                "INFTY": "0000",
                "SUBTY": "",
                "BEGDA": emp["HIRE_DATE"],
                "ENDDA": date(9999, 12, 31),
                "MASSN": "01",
                "MASSG": "New Position",
                "STAT2": "3",
                "ACTION_TEXT": "Hire",
            })

    events.sort(key=lambda x: (x["PERNR"], x["BEGDA"]))
    print(f"   Generated {len(events)} action events")

    # sorted list (not a set) so random choices are reproducible across runs
    current_active = sorted(set(active_employees.keys()) - terminated_employees)
    emp_by_id = {e["PERNR"]: e for e in employees}
    print(f"   Current active headcount: {len(current_active)}")

    # ── Build DataFrames for all tables ──────────────────────────────────────────

    print("\n[4/7] Building DataFrames...")

    df_pa0000 = pd.DataFrame(events)

    pa0001_rows = []
    for emp in employees:
        pa0001_rows.append({
            "PERNR": emp["PERNR"],
            "INFTY": "0001",
            "SUBTY": "",
            "BEGDA": emp["HIRE_DATE"],
            "ENDDA": date(9999, 12, 31),
            "BUKRS": "CO01",
            "WERKS": emp["LOCATION_KEY"],
            "BTRTL": emp["DIVISION_CODE"],
            "PERSG": "1" if emp["COMP_LEVEL"] <= 3 else "2" if emp["COMP_LEVEL"] <= 6 else "3",
            "PERSK": f"{emp['JOB_FAMILY']}",
            "ORGEH": emp["ORG_UNIT_ID"],
            "PLANS": emp["POSITION_ID"],
            "STELL": emp["JOB_CODE"],
            "KOSTL": emp["COST_CENTER"],
            "ABKRS": "US01",
        })
    df_pa0001 = pd.DataFrame(pa0001_rows)

    pa0002_rows = []
    for emp in employees:
        pa0002_rows.append({
            "PERNR": emp["PERNR"],
            "INFTY": "0002",
            "SUBTY": "",
            "BEGDA": emp["HIRE_DATE"],
            "ENDDA": date(9999, 12, 31),
            "VORNA": emp["FIRST_NAME"],
            "NACHN": emp["LAST_NAME"],
            "MIDNM": emp["MIDDLE_INITIAL"],
            "GESCH": "1" if emp["GENDER"] == "M" else "2",
            "GBDAT": emp["DOB"],
            "NATIO": "US",
            "SPRSL": "EN",
        })
    df_pa0002 = pd.DataFrame(pa0002_rows)

    pa0006_rows = []
    for emp in employees:
        num, street, apt, city, state, zipcode = gen_address(emp["LOCATION_KEY"])
        pa0006_rows.append({
            "PERNR": emp["PERNR"],
            "INFTY": "0006",
            "SUBTY": "1",
            "BEGDA": emp["HIRE_DATE"],
            "ENDDA": date(9999, 12, 31),
            "STRAS": f"{num} {street}",
            "ORT01": city,
            "ORT02": apt,
            "REGIO": state,
            "PSTLZ": zipcode,
            "LAND1": "US",
        })
    df_pa0006 = pd.DataFrame(pa0006_rows)

    pa0008_rows = []
    for emp in employees:
        state = US_LOCATIONS[emp["LOCATION_KEY"]]["state"]
        if state in ["MA", "CT"]:
            psa = "PS01"
        elif state in ["MN", "IN", "IL"]:
            psa = "PS02"
        elif state in ["CA"]:
            psa = "PS03"
        elif state in ["GA", "FL"]:
            psa = "PS04"
        else:
            psa = "PS05"
        pa0008_rows.append({
            "PERNR": emp["PERNR"],
            "INFTY": "0008",
            "SUBTY": "0",
            "BEGDA": emp["HIRE_DATE"],
            "ENDDA": date(9999, 12, 31),
            "TRFAR": psa,
            "TRFGB": f"L{emp['COMP_LEVEL']}",
            "TRFGR": emp["JOB_FAMILY"],
            "TRFST": f"{emp['COMP_LEVEL']:02d}",
            "ANSAL": emp["SALARY"],
            "WAESSION": "USD",
            "DIVGV": PAY_SCALE_TYPES.get("M", "Monthly"),
            "BSGRD": f"{emp['COMP_LEVEL'] * 10}",
            "LGA": emp["COMP_LEVEL"],
        })
    df_pa0008 = pd.DataFrame(pa0008_rows)

    pa0014_rows = []
    for emp in employees:
        if random.random() < 0.6:
            pa0014_rows.append({
                "PERNR": emp["PERNR"],
                "INFTY": "0014",
                "SUBTY": "0001",
                "BEGDA": emp["HIRE_DATE"],
                "ENDDA": date(9999, 12, 31),
                "LGART": "1000",
                "BETRG": round(emp["SALARY"] * random.uniform(0.05, 0.15), 2),
                "WAESSION_P14": "USD",
                "ZESSION": "Monthly",
                "DESCRIPTION": "Performance Bonus Target",
            })
        if random.random() < 0.3:
            pa0014_rows.append({
                "PERNR": emp["PERNR"],
                "INFTY": "0014",
                "SUBTY": "0002",
                "BEGDA": emp["HIRE_DATE"],
                "ENDDA": date(9999, 12, 31),
                "LGART": "2000",
                "BETRG": round(random.uniform(200, 800), 2),
                "WAESSION_P14": "USD",
                "ZESSION": "Monthly",
                "DESCRIPTION": "Car Allowance",
            })
    df_pa0014 = pd.DataFrame(pa0014_rows)

    pa0041_rows = []
    for emp in employees:
        seniority_date = emp["HIRE_DATE"] - timedelta(days=random.randint(0, 365*3))
        pa0041_rows.append({
            "PERNR": emp["PERNR"],
            "INFTY": "0041",
            "SUBTY": "",
            "BEGDA": emp["HIRE_DATE"],
            "ENDDA": date(9999, 12, 31),
            "DAR01": "01",
            "DAT01": emp["HIRE_DATE"],
            "DAR02": "02",
            "DAT02": seniority_date,
            "DAR03": "03",
            "DAT03": emp["DOB"],
            "DAR04": "06",
            "DAT04": emp["HIRE_DATE"],
        })
    df_pa0041 = pd.DataFrame(pa0041_rows)

    hrp1000_rows = []
    for ou in org_units:
        hrp1000_rows.append({
            "OTYPE": "O",
            "OBJID": ou["OBJID"],
            "PLVAR": "01",
            "ISTAT": "1",
            "BEGDA": ou["BEGDA"],
            "ENDDA": ou["ENDDA"],
            "SHORT": ou["SHORT"],
            "STEXT": ou["STEXT"],
            "LANGU": "EN",
            "INFTY": "1000",
        })
    for pos in positions:
        hrp1000_rows.append({
            "OTYPE": "S",
            "OBJID": pos["OBJID"],
            "PLVAR": "01",
            "ISTAT": "1",
            "BEGDA": pos["BEGDA"],
            "ENDDA": pos["ENDDA"],
            "SHORT": pos["SHORT"],
            "STEXT": pos["STEXT"],
            "LANGU": "EN",
            "INFTY": "1000",
        })
    for jc, jt, fam in all_jobs_flat:
        hrp1000_rows.append({
            "OTYPE": "C",
            "OBJID": jc,
            "PLVAR": "01",
            "ISTAT": "1",
            "BEGDA": START_DATE,
            "ENDDA": date(9999, 12, 31),
            "SHORT": jc,
            "STEXT": jt,
            "LANGU": "EN",
            "INFTY": "1000",
        })
    df_hrp1000 = pd.DataFrame(hrp1000_rows)

    hrp1001_rows = []
    for ou in org_units:
        if ou["PARENT_ID"] != "00000000":
            hrp1001_rows.append({
                "OTYPE": "O",
                "OBJID": ou["OBJID"],
                "PLVAR": "01",
                "RSIGN": "A",
                "RELAT": "002",
                "BEGDA": ou["BEGDA"],
                "ENDDA": ou["ENDDA"],
                "SCLAS": "O",
                "SOBID": ou["PARENT_ID"],
                "INFTY": "1001",
                "RELATIONSHIP_TEXT": "Reports to",
            })
    for pos in positions:
        hrp1001_rows.append({
            "OTYPE": "S",
            "OBJID": pos["OBJID"],
            "PLVAR": "01",
            "RSIGN": "A",
            "RELAT": "003",
            "BEGDA": pos["BEGDA"],
            "ENDDA": pos["ENDDA"],
            "SCLAS": "O",
            "SOBID": pos["ORG_UNIT_ID"],
            "INFTY": "1001",
            "RELATIONSHIP_TEXT": "Belongs to",
        })
    for emp in employees:
        hrp1001_rows.append({
            "OTYPE": "P",
            "OBJID": emp["PERNR"],
            "PLVAR": "01",
            "RSIGN": "A",
            "RELAT": "008",
            "BEGDA": emp["HIRE_DATE"],
            "ENDDA": date(9999, 12, 31),
            "SCLAS": "S",
            "SOBID": emp["POSITION_ID"],
            "INFTY": "1001",
            "RELATIONSHIP_TEXT": "Holder of",
        })
    df_hrp1001 = pd.DataFrame(hrp1001_rows)

    print("   Building recruiting tables...")
    requisitions = []
    candidates = []
    applications = []
    req_budget_alloc = []
    req_id = 70000000
    cand_id = 80000000
    app_id = 90000000

    ROLE_CRITICALITY_WEIGHTS = {
        "Critical": 0.15, "High": 0.30, "Medium": 0.40, "Low": 0.15,
    }
    REQ_JUSTIFICATIONS = [
        "Backfill - Voluntary Attrition", "Backfill - Involuntary Attrition",
        "Backfill - Internal Transfer", "Backfill - Retirement",
        "New Headcount - Growth", "New Headcount - Project",
        "New Headcount - Org Expansion", "Conversion - Contractor to FTE",
    ]

    hiring_events = [e for e in events if e["MASSN"] == "01" and e["BEGDA"] >= START_DATE]
    for he in hiring_events:
        req_id += 1
        req_open = he["BEGDA"] - timedelta(days=random.randint(30, 120))
        req_close = he["BEGDA"] + timedelta(days=random.randint(0, 14))
        emp = emp_by_id.get(he["PERNR"])
        if not emp:
            continue
        div_name = DIVISIONS[emp["DIVISION_CODE"]]["name"]
        comp_min = max(1, emp["COMP_LEVEL"] - 1)
        comp_max = emp["COMP_LEVEL"]
        salary_min = COMP_BANDS[comp_min][0]
        salary_max = COMP_BANDS[comp_max][1]
        budget_allocated = round(random.uniform(salary_min * 1.3, salary_max * 1.4), 2)
        criticality = random.choices(
            list(ROLE_CRITICALITY_WEIGHTS.keys()),
            weights=list(ROLE_CRITICALITY_WEIGHTS.values()), k=1
        )[0]
        requisitions.append({
            "REQUISITION_ID": str(req_id),
            "POSITION_ID": emp["POSITION_ID"],
            "JOB_CODE": emp["JOB_CODE"],
            "JOB_TITLE": emp["JOB_TITLE"],
            "DIVISION": div_name,
            "LOCATION": US_LOCATIONS[emp["LOCATION_KEY"]]["city"],
            "LOCATION_KEY": emp["LOCATION_KEY"],
            "COST_CENTER": emp["COST_CENTER"],
            "OPEN_DATE": req_open,
            "CLOSE_DATE": req_close,
            "STATUS": "Filled",
            "HIRING_MANAGER_ID": random.choice(current_active) if current_active else emp["PERNR"],
            "COMP_LEVEL_MIN": comp_min,
            "COMP_LEVEL_MAX": comp_max,
            "HEADCOUNT_REQUESTED": 1,
            "BUDGET_ALLOCATED": budget_allocated,
            "ROLE_CRITICALITY": criticality,
            "JUSTIFICATION": random.choice(REQ_JUSTIFICATIONS),
            "DAYS_OPEN": (req_close - req_open).days,
            "PIPELINE_CANDIDATES": 0,
        })

        req_budget_alloc.append({
            "REQUISITION_ID": str(req_id),
            "DIVISION": div_name,
            "COST_CENTER": emp["COST_CENTER"],
            "FISCAL_YEAR": req_open.year,
            "BUDGET_POOL": f"BP-{req_open.year}-{emp['DIVISION_CODE']}",
            "BUDGET_ALLOCATED": budget_allocated,
            "BUDGET_SPENT": round(budget_allocated * random.uniform(0.85, 1.05), 2),
            "BUDGET_REMAINING": 0.0,
            "ALLOCATION_STATUS": "Spent",
            "REALLOCATION_ELIGIBLE": "N",
            "REALLOCATION_RECOMMENDATION": "",
        })

        num_candidates = random.randint(3, 15)
        for c in range(num_candidates):
            cand_id += 1
            g = random.choice(["M", "F"])
            fn = random.choice(FIRST_NAMES_M if g == "M" else FIRST_NAMES_F)
            ln = random.choice(LAST_NAMES)
            candidates.append({
                "CANDIDATE_ID": str(cand_id),
                "FIRST_NAME": fn,
                "LAST_NAME": ln,
                "EMAIL": f"{fn.lower()}.{ln.lower()}{random.randint(1,99)}@email.com",
                "PHONE": f"({random.randint(200,999)}) {random.randint(200,999)}-{random.randint(1000,9999)}",
                "SOURCE": random.choice(["LinkedIn", "Indeed", "Referral", "Career Site", "Recruiter", "University"]),
                "CREATE_DATE": req_open + timedelta(days=random.randint(0, 30)),
            })

            app_id += 1
            status_pool = ["Rejected"] * 8 + ["Withdrawn"] * 2
            if c == 0:
                app_status = "Hired"
            else:
                app_status = random.choice(status_pool)
            applications.append({
                "APPLICATION_ID": str(app_id),
                "CANDIDATE_ID": str(cand_id),
                "REQUISITION_ID": str(req_id),
                "APPLY_DATE": req_open + timedelta(days=random.randint(0, 30)),
                "STATUS": app_status,
                "STATUS_DATE": req_close - timedelta(days=random.randint(0, 14)),
                "STAGE": random.choice(["Phone Screen", "Technical Interview", "Final Interview", "Offer"]) if app_status == "Hired" else random.choice(["Resume Review", "Phone Screen", "Technical Interview"]),
                "RATING": random.randint(1, 5),
            })

    NUM_OPEN_REQS = 850
    NUM_PENDING_REQS = 200
    NUM_ON_HOLD_REQS = 120
    NUM_CANCELLED_REQS = 180

    for status_label, count in [("Open", NUM_OPEN_REQS), ("Pending Approval", NUM_PENDING_REQS),
                                ("On Hold", NUM_ON_HOLD_REQS), ("Cancelled", NUM_CANCELLED_REQS)]:
        for _ in range(count):
            req_id += 1
            div_code = random.choice(list(DIVISIONS.keys()))
            div_name = DIVISIONS[div_code]["name"]
            loc_key = random.choices(loc_keys, weights=LOC_WEIGHTS, k=1)[0]
            jc, jt, fam = random.choice(all_jobs_flat)
            comp_level = assign_comp_level(jc)
            comp_min = max(1, comp_level - 1)
            comp_max = comp_level
            salary_min = COMP_BANDS[comp_min][0]
            salary_max = COMP_BANDS[comp_max][1]
            budget_allocated = round(random.uniform(salary_min * 1.3, salary_max * 1.4), 2)
            criticality = random.choices(
                list(ROLE_CRITICALITY_WEIGHTS.keys()),
                weights=list(ROLE_CRITICALITY_WEIGHTS.values()), k=1
            )[0]
            justification = random.choice(REQ_JUSTIFICATIONS)

            if status_label == "Open":
                req_open_dt = gen_date_between(date(2025, 6, 1), date(2026, 3, 15))
                days_open = (END_DATE - req_open_dt).days
            elif status_label == "Pending Approval":
                req_open_dt = gen_date_between(date(2026, 1, 1), date(2026, 3, 25))
                days_open = (END_DATE - req_open_dt).days
            elif status_label == "On Hold":
                req_open_dt = gen_date_between(date(2025, 3, 1), date(2026, 2, 28))
                days_open = (END_DATE - req_open_dt).days
            else:
                req_open_dt = gen_date_between(date(2025, 1, 1), date(2026, 2, 28))
                days_open = random.randint(15, 90)

            pipeline_count = 0
            if status_label == "Open":
                pipeline_count = random.randint(0, 25)
                num_pipe_cands = pipeline_count
                for pc in range(num_pipe_cands):
                    cand_id += 1
                    g = random.choice(["M", "F"])
                    fn = random.choice(FIRST_NAMES_M if g == "M" else FIRST_NAMES_F)
                    ln = random.choice(LAST_NAMES)
                    candidates.append({
                        "CANDIDATE_ID": str(cand_id),
                        "FIRST_NAME": fn,
                        "LAST_NAME": ln,
                        "EMAIL": f"{fn.lower()}.{ln.lower()}{random.randint(1,99)}@email.com",
                        "PHONE": f"({random.randint(200,999)}) {random.randint(200,999)}-{random.randint(1000,9999)}",
                        "SOURCE": random.choice(["LinkedIn", "Indeed", "Referral", "Career Site", "Recruiter", "University"]),
                        "CREATE_DATE": req_open_dt + timedelta(days=random.randint(0, max(1, days_open))),
                    })
                    app_id += 1
                    pipe_stage = random.choices(
                        ["Resume Review", "Phone Screen", "Technical Interview", "Final Interview", "Offer Extended"],
                        weights=[0.30, 0.25, 0.20, 0.15, 0.10], k=1
                    )[0]
                    applications.append({
                        "APPLICATION_ID": str(app_id),
                        "CANDIDATE_ID": str(cand_id),
                        "REQUISITION_ID": str(req_id),
                        "APPLY_DATE": req_open_dt + timedelta(days=random.randint(0, max(1, days_open))),
                        "STATUS": "Active",
                        "STATUS_DATE": END_DATE - timedelta(days=random.randint(0, 14)),
                        "STAGE": pipe_stage,
                        "RATING": random.randint(1, 5),
                    })

            pos_candidates = positions_by_job.get(jc, [])
            pos_id_val = random.choice(pos_candidates)["OBJID"] if pos_candidates else str(random.choice(positions)["OBJID"])

            close_dt = None
            if status_label == "Cancelled":
                close_dt = req_open_dt + timedelta(days=days_open)

            requisitions.append({
                "REQUISITION_ID": str(req_id),
                "POSITION_ID": pos_id_val,
                "JOB_CODE": jc,
                "JOB_TITLE": jt,
                "DIVISION": div_name,
                "LOCATION": US_LOCATIONS[loc_key]["city"],
                "LOCATION_KEY": loc_key,
                "COST_CENTER": f"CC{div_code}{random.randint(100,999)}",
                "OPEN_DATE": req_open_dt,
                "CLOSE_DATE": close_dt,
                "STATUS": status_label,
                "HIRING_MANAGER_ID": random.choice(current_active) if current_active else "",
                "COMP_LEVEL_MIN": comp_min,
                "COMP_LEVEL_MAX": comp_max,
                "HEADCOUNT_REQUESTED": 1,
                "BUDGET_ALLOCATED": budget_allocated,
                "ROLE_CRITICALITY": criticality,
                "JUSTIFICATION": justification,
                "DAYS_OPEN": days_open,
                "PIPELINE_CANDIDATES": pipeline_count,
            })

            if status_label in ["Open", "Pending Approval", "On Hold"]:
                realloc_eligible = "Y" if (status_label == "On Hold" or (status_label == "Open" and days_open > 90 and pipeline_count < 3)) else "N"
                if realloc_eligible == "Y":
                    if criticality == "Low":
                        realloc_rec = "Recommend reallocation: low criticality, consider redistributing budget to higher-priority open reqs"
                    elif days_open > 120 and pipeline_count < 2:
                        realloc_rec = "Recommend reallocation: stale req with weak pipeline, budget better used elsewhere"
                    elif status_label == "On Hold":
                        realloc_rec = "On hold >30 days: evaluate if business need still exists before releasing budget"
                    else:
                        realloc_rec = "Monitor: borderline case, reassess in 30 days"
                else:
                    realloc_rec = "Retain: active req with justified need"

                req_budget_alloc.append({
                    "REQUISITION_ID": str(req_id),
                    "DIVISION": div_name,
                    "COST_CENTER": f"CC{div_code}{random.randint(100,999)}",
                    "FISCAL_YEAR": req_open_dt.year,
                    "BUDGET_POOL": f"BP-{req_open_dt.year}-{div_code}",
                    "BUDGET_ALLOCATED": budget_allocated,
                    "BUDGET_SPENT": 0.0,
                    "BUDGET_REMAINING": budget_allocated,
                    "ALLOCATION_STATUS": status_label,
                    "REALLOCATION_ELIGIBLE": realloc_eligible,
                    "REALLOCATION_RECOMMENDATION": realloc_rec,
                })
            elif status_label == "Cancelled":
                req_budget_alloc.append({
                    "REQUISITION_ID": str(req_id),
                    "DIVISION": div_name,
                    "COST_CENTER": f"CC{div_code}{random.randint(100,999)}",
                    "FISCAL_YEAR": req_open_dt.year,
                    "BUDGET_POOL": f"BP-{req_open_dt.year}-{div_code}",
                    "BUDGET_ALLOCATED": budget_allocated,
                    "BUDGET_SPENT": 0.0,
                    "BUDGET_REMAINING": budget_allocated,
                    "ALLOCATION_STATUS": "Released",
                    "REALLOCATION_ELIGIBLE": "Y",
                    "REALLOCATION_RECOMMENDATION": "Budget released from cancelled req, available for reallocation",
                })

    df_requisitions = pd.DataFrame(requisitions) if requisitions else pd.DataFrame()
    df_candidates = pd.DataFrame(candidates) if candidates else pd.DataFrame()
    df_applications = pd.DataFrame(applications) if applications else pd.DataFrame()
    df_req_budget = pd.DataFrame(req_budget_alloc) if req_budget_alloc else pd.DataFrame()
    print(f"   {len(requisitions)} requisitions ({NUM_OPEN_REQS} open, {NUM_PENDING_REQS} pending, {NUM_ON_HOLD_REQS} on hold, {NUM_CANCELLED_REQS} cancelled)")
    print(f"   {len(candidates)} candidates, {len(applications)} applications")
    print(f"   {len(req_budget_alloc)} budget allocation records")

    print("   Building BPC planning tables...")
    bpc_headcount = []
    bpc_cost = []
    for year in range(2020, 2027):
        for div_code, div_info in DIVISIONS.items():
            for q in range(1, 5):
                if date(year, q * 3, 1) > END_DATE:
                    break
                planned_hc = int(TARGET_HEADCOUNT / len(DIVISIONS) * random.uniform(0.9, 1.1))
                actual_hc = int(planned_hc * random.uniform(0.85, 1.05))
                bpc_headcount.append({
                    "PLAN_ID": f"HP-{year}-Q{q}-{div_code}",
                    "FISCAL_YEAR": year,
                    "FISCAL_QUARTER": q,
                    "PERIOD": f"{year}-Q{q}",
                    "DIVISION_CODE": div_code,
                    "DIVISION_NAME": div_info["name"],
                    "PLANNED_HEADCOUNT": planned_hc,
                    "ACTUAL_HEADCOUNT": actual_hc,
                    "OPEN_POSITIONS": max(0, planned_hc - actual_hc),
                    "NEW_HIRES_PLANNED": int(planned_hc * random.uniform(0.02, 0.06)),
                    "ATTRITION_PLANNED": int(planned_hc * random.uniform(0.02, 0.04)),
                    "VERSION": "FINAL",
                })

                avg_salary = random.uniform(85000, 120000)
                bpc_cost.append({
                    "PLAN_ID": f"CP-{year}-Q{q}-{div_code}",
                    "FISCAL_YEAR": year,
                    "FISCAL_QUARTER": q,
                    "PERIOD": f"{year}-Q{q}",
                    "DIVISION_CODE": div_code,
                    "DIVISION_NAME": div_info["name"],
                    "PLANNED_LABOR_COST": round(planned_hc * avg_salary / 4, 2),
                    "ACTUAL_LABOR_COST": round(actual_hc * avg_salary / 4 * random.uniform(0.95, 1.08), 2),
                    "BENEFITS_COST": round(actual_hc * avg_salary * 0.3 / 4, 2),
                    "OVERTIME_COST": round(actual_hc * avg_salary * random.uniform(0.01, 0.04) / 4, 2),
                    "CONTRACTOR_COST": round(random.uniform(50000, 500000), 2),
                    "TRAINING_BUDGET": round(actual_hc * random.uniform(500, 2000) / 4, 2),
                    "CURRENCY": "USD",
                    "VERSION": "FINAL",
                })

    df_bpc_headcount = pd.DataFrame(bpc_headcount)
    df_bpc_cost = pd.DataFrame(bpc_cost)
    print(f"   {len(bpc_headcount)} headcount plan rows, {len(bpc_cost)} cost plan rows")

    print("   Building skills & training tables...")
    df_qualifications = pd.DataFrame([
        {"QUAL_ID": s[0], "QUAL_NAME": s[1], "QUAL_CATEGORY": s[2], "PROFICIENCY_SCALE": "1-5", "STATUS": "Active"}
        for s in SKILLS_CATALOG
    ])

    emp_quals = []
    for emp in employees:
        num_skills = random.randint(2, 8)
        selected_skills = random.sample(SKILLS_CATALOG, k=min(num_skills, len(SKILLS_CATALOG)))
        for sk in selected_skills:
            emp_quals.append({
                "PERNR": emp["PERNR"],
                "QUAL_ID": sk[0],
                "PROFICIENCY": random.randint(1, 5),
                "ACQUIRED_DATE": gen_date_between(emp["HIRE_DATE"], min(END_DATE, date.today())),
                "VERIFIED": random.choice(["Y", "N"]),
                "VERIFIED_BY": random.choice(current_active) if current_active and random.random() < 0.5 else "",
            })
    df_emp_quals = pd.DataFrame(emp_quals)

    training_rows = []
    for emp in employees:
        num_trainings = random.randint(1, 6)
        selected_trainings = random.sample(TRAINING_COURSES, k=min(num_trainings, len(TRAINING_COURSES)))
        for tr in selected_trainings:
            start_dt = gen_date_between(max(emp["HIRE_DATE"], START_DATE), END_DATE)
            training_rows.append({
                "PERNR": emp["PERNR"],
                "COURSE_ID": tr[0],
                "COURSE_NAME": tr[1],
                "DURATION_HOURS": tr[2],
                "START_DATE": start_dt,
                "END_DATE": start_dt + timedelta(days=max(1, tr[2] // 8)),
                "STATUS": random.choices(["Completed", "In Progress", "Enrolled", "Cancelled"], weights=[0.65, 0.15, 0.1, 0.1], k=1)[0],
                "SCORE": random.randint(70, 100) if random.random() < 0.7 else None,
                "PROVIDER": random.choice(["Internal", "External - Vendor", "Online - LMS", "Conference"]),
            })
    df_training = pd.DataFrame(training_rows)
    print(f"   {len(emp_quals)} employee qualifications, {len(training_rows)} training records")

    print("   Building attrition risk scores...")
    risk_rows = []
    for eid in current_active:
        emp = active_employees.get(eid)
        if not emp:
            continue
        tenure = (END_DATE - emp["HIRE_DATE"]).days / 365.25
        base_risk = 0.12
        if tenure < 1:
            base_risk = 0.28
        elif tenure < 2:
            base_risk = 0.22
        elif tenure < 3:
            base_risk = 0.16
        elif tenure > 10:
            base_risk = 0.06

        if emp["COMP_LEVEL"] >= 6:
            base_risk *= 0.7
        elif emp["COMP_LEVEL"] <= 2:
            base_risk *= 1.2

        noise = np.random.normal(0, 0.05)
        risk_score = min(1.0, max(0.0, base_risk + noise))

        risk_rows.append({
            "PERNR": eid,
            "RISK_SCORE": round(risk_score, 4),
            "RISK_CATEGORY": "High" if risk_score > 0.25 else "Medium" if risk_score > 0.15 else "Low",
            "MODEL_VERSION": "v2.3",
            "SCORE_DATE": END_DATE,
            "TENURE_YEARS": round(tenure, 1),
            "COMP_RATIO": round(random.uniform(0.85, 1.15), 3),
            "LAST_PROMO_MONTHS": random.randint(0, 60),
            "ENGAGEMENT_SCORE": round(random.uniform(2.5, 5.0), 2),
            "MANAGER_RATING": random.randint(1, 5),
            "FLIGHT_RISK_FACTORS": random.choice([
                "tenure<2yr", "no_promo_3yr", "below_market_comp", "mgr_change",
                "none", "engagement_decline", "peer_departures", "role_stagnation",
            ]),
        })
    df_attrition_risk = pd.DataFrame(risk_rows)
    print(f"   {len(risk_rows)} attrition risk records")

    # ── Location & Market Data (external/"Marketplace-style" enrichment) ────────
    # Separate RNG so these tables never shift the core HR data stream above.

    print("   Building location cost index & market benchmarks...")
    mrng = random.Random(seed + 1984)  # 2026 for the default seed

    # key: (metro, region, COL index, rent 1BR, home price, tech rank, healthcare rank,
    #       commute, university score, QoL, tax %, office lease $/sqft)
    LOCATION_PROFILE = {
        "MARL": ("Boston-Worcester, MA", "Northeast", 148, 2350, 620000, 6, 3, 31, 95, 82, 9.0, 38.5),
        "MGRV": ("Minneapolis-St. Paul, MN", "Midwest", 106, 1450, 365000, 14, 2, 24, 80, 84, 10.8, 27.0),
        "ARDN": ("Minneapolis-St. Paul, MN", "Midwest", 104, 1400, 355000, 14, 2, 23, 82, 85, 10.8, 26.5),
        "VALE": ("Los Angeles, CA", "West", 165, 2600, 850000, 4, 6, 34, 88, 74, 13.3, 44.0),
        "SPEN": ("Bloomington, IN", "Midwest", 84, 950, 215000, 45, 28, 22, 70, 76, 7.1, 18.0),
        "COVI": ("Atlanta Exurbs, GA", "Southeast", 88, 1150, 265000, 30, 22, 33, 55, 72, 8.9, 19.5),
        "FREM": ("San Francisco Bay Area, CA", "West", 192, 3100, 1350000, 1, 5, 36, 98, 78, 13.3, 58.0),
        "QUCY": ("Boston, MA", "Northeast", 152, 2500, 640000, 6, 3, 33, 95, 81, 9.0, 41.0),
        "NATK": ("Boston-Framingham, MA", "Northeast", 150, 2400, 700000, 6, 3, 30, 94, 83, 9.0, 39.0),
        "HTFD": ("Hartford, CT", "Northeast", 112, 1500, 320000, 25, 12, 25, 72, 75, 11.5, 25.0),
        "CHGO": ("Chicago, IL", "Midwest", 118, 1900, 330000, 8, 7, 35, 90, 77, 9.5, 33.0),
        "DALS": ("Dallas-Fort Worth, TX", "South", 102, 1500, 390000, 7, 11, 29, 72, 79, 8.6, 30.0),
        "ATLA": ("Atlanta, GA", "Southeast", 104, 1650, 395000, 10, 9, 34, 78, 76, 8.9, 31.5),
        "MIAM": ("Miami, FL", "Southeast", 124, 2350, 560000, 18, 14, 37, 66, 78, 6.9, 47.0),
        "DENV": ("Denver, CO", "Mountain", 116, 1800, 590000, 9, 15, 27, 76, 86, 9.7, 32.0),
    }

    location_rows = []
    for key, loc in US_LOCATIONS.items():
        metro, region, col, r1, home, tech, hc, commute, uni, qol, tax, lease = LOCATION_PROFILE[key]
        location_rows.append({
            "LOCATION_KEY": key,
            "LOCATION_NAME": loc["city"],
            "METRO_AREA": metro,
            "STATE_CODE": loc["state"],
            "REGION": region,
            "COST_OF_LIVING_INDEX": col,
            "MEDIAN_RENT_1BR": r1,
            "MEDIAN_RENT_2BR": int(r1 * 1.32),
            "MEDIAN_HOME_PRICE": home,
            "TECH_TALENT_DENSITY_RANK": tech,
            "HEALTHCARE_TALENT_DENSITY_RANK": hc,
            "AVG_COMMUTE_MINUTES": commute,
            "UNIVERSITY_PROXIMITY_SCORE": uni,
            "QUALITY_OF_LIFE_SCORE": qol,
            "TAX_BURDEN_PCT": tax,
            "OFFICE_LEASE_PSF": lease,
            "DATA_DATE": date(2026, 3, 31),
        })
    df_location_cost = pd.DataFrame(location_rows)

    JOB_LEVELS = [  # (level label, national P50 base)
        ("Entry", 62000), ("Individual Contributor", 88000), ("Senior", 118000),
        ("Lead", 142000), ("Manager", 165000), ("Director", 215000),
    ]
    FAMILY_PREMIUM = {"ENG": 1.12, "MFG": 0.80, "QA": 0.95, "SLS": 1.05, "MKT": 0.98, "FIN": 1.00,
                      "HR": 0.90, "IT": 1.10, "OPS": 0.88, "RD": 1.15, "REG": 1.02, "MGT": 1.20}
    SCARCE_FAMILIES = {"ENG", "RD", "IT", "REG"}

    market_rows = []
    for fam_code, fam_info in JOB_FAMILIES.items():
        for lvl_idx, (lvl_name, base) in enumerate(JOB_LEVELS):
            for key in US_LOCATIONS:
                col = LOCATION_PROFILE[key][2]
                hc_rank = LOCATION_PROFILE[key][6]
                tech_rank = LOCATION_PROFILE[key][5]
                geo = 0.55 + 0.45 * col / 100
                p50 = base * FAMILY_PREMIUM[fam_code] * geo * mrng.uniform(0.96, 1.04)
                rank = tech_rank if fam_code in {"ENG", "IT"} else hc_rank
                supply = max(5, min(100, 100 - rank * 1.6 + mrng.uniform(-8, 8)))
                demand = max(5, min(100, 55 + (20 if fam_code in SCARCE_FAMILIES else 0)
                                    + (col - 100) * 0.25 + lvl_idx * 3 + mrng.uniform(-10, 10)))
                ratio = supply / demand
                market_rows.append({
                    "JOB_FAMILY": fam_info["name"],
                    "JOB_LEVEL": lvl_name,
                    "LOCATION_KEY": key,
                    "MARKET_SALARY_P25": round(p50 * 0.86, -2),
                    "MARKET_SALARY_P50": round(p50, -2),
                    "MARKET_SALARY_P75": round(p50 * 1.16, -2),
                    "MARKET_SALARY_P90": round(p50 * 1.32, -2),
                    "MARKET_TOTAL_COMP_P50": round(p50 * (1.10 + lvl_idx * 0.04), -2),
                    "TALENT_SUPPLY_INDEX": round(supply, 1),
                    "TALENT_DEMAND_INDEX": round(demand, 1),
                    "SUPPLY_DEMAND_RATIO": round(ratio, 2),
                    "TIME_TO_FILL_BENCHMARK_DAYS": int(max(20, 38 + lvl_idx * 7 + (1 - ratio) * 40 + mrng.uniform(-5, 5))),
                    "VOLUNTARY_TURNOVER_BENCHMARK_PCT": round(max(4.0, 14.0 - lvl_idx * 1.2 + (col - 100) * 0.03 + mrng.uniform(-1.5, 1.5)), 1),
                    "COMPETING_EMPLOYERS_COUNT": int(max(3, 120 - rank * 2.5 + mrng.uniform(-10, 10))),
                    "BENCHMARK_SOURCE": "Synthetic Market Survey 2026",
                    "EFFECTIVE_DATE": date(2026, 1, 1),
                })
    df_market_benchmarks = pd.DataFrame(market_rows)
    print(f"   {len(location_rows)} locations, {len(market_rows)} market benchmark rows")

    # ── Output ───────────────────────────────────────────────────────────────────

    tables_to_load = [
        ("PA0000", df_pa0000),
        ("PA0001", df_pa0001),
        ("PA0002", df_pa0002),
        ("PA0006", df_pa0006),
        ("PA0008", df_pa0008),
        ("PA0014", df_pa0014),
        ("PA0041", df_pa0041),
        ("HRP1000", df_hrp1000),
        ("HRP1001", df_hrp1001),
        ("HRCM_REQUISITION", df_requisitions),
        ("HRCM_CANDIDATE", df_candidates),
        ("HRCM_APPLICATION", df_applications),
        ("REQ_BUDGET_ALLOCATION", df_req_budget),
        ("BPC_HEADCOUNT_PLAN", df_bpc_headcount),
        ("BPC_COST_PLAN", df_bpc_cost),
        ("HCM_QUALIFICATIONS", df_qualifications),
        ("HCM_EMPLOYEE_QUALS", df_emp_quals),
        ("HCM_TRAINING", df_training),
        ("ATTRITION_RISK", df_attrition_risk),
        ("LOCATION_COST_INDEX", df_location_cost),
        ("MARKET_BENCHMARKS", df_market_benchmarks),
    ]

    DATE_COLS = {"BEGDA", "ENDDA", "GBDAT", "DOB", "DAT01", "DAT02", "DAT03", "DAT04",
                 "OPEN_DATE", "CLOSE_DATE", "APPLY_DATE", "STATUS_DATE", "ACQUIRED_DATE",
                 "START_DATE", "END_DATE", "SCORE_DATE", "CREATE_DATE", "DATA_DATE", "EFFECTIVE_DATE"}

    for _, df in tables_to_load:
        df.columns = [c.upper() for c in df.columns]
        for col in df.columns:
            if col in DATE_COLS:
                # 9999-12-31 is outside pandas' ns range; keep these as python dates
                df[col] = pd.to_datetime(df[col], errors="coerce").dt.date.where(
                    pd.to_datetime(df[col], errors="coerce").notna(), df[col])
            elif df[col].dtype == "object":
                df[col] = df[col].astype(str).replace("None", "")

    return tables_to_load


def main(session, seed=42, company="Acme MedTech"):
    """Stored procedure handler: (re)create all 21 tables in the session's current schema."""
    tables = build_tables(int(seed), company)
    for name, df in tables:
        session.write_pandas(df, name, auto_create_table=True, overwrite=True,
                             quote_identifiers=False, use_logical_type=True)
    return ", ".join(f"{name}={len(df):,}" for name, df in tables)


if __name__ == "__main__":
    import argparse
    import os

    ap = argparse.ArgumentParser()
    ap.add_argument("--parquet", metavar="DIR", required=True, help="write one parquet file per table to DIR")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    os.makedirs(args.parquet, exist_ok=True)
    for name, df in build_tables(args.seed):
        df.to_parquet(os.path.join(args.parquet, f"{name}.parquet"), index=False)
        print(f"{name:25s} {len(df):>10,} rows")
