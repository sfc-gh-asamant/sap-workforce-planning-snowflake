# Example data

21 parquet files, one per table, totalling ~1.6M rows of synthetic SAP HCM data for "Acme MedTech".
`2_setup_scripts/setup.sql` (Section 1) loads them; you don't need to touch them.

You can open them with any parquet reader, e.g. `pandas.read_parquet("PA0000.parquet")`.
To regenerate them identically: `python ../2_setup_scripts/generate_workforce_data.py --parquet .`
For column meanings, see `4_demo_info/data_dictionary.html`.
