"""Validate factor inputs and derive stable catalogue versions."""

import argparse
import hashlib
import json
import math
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd


DATASET=Path(__file__).resolve().parents[2]/"dataset"
ENERGY_UNITS={
    "ELEC_IN_CEA_2023_24":("kWh","kg_CO2_per_kWh"),
    "PETROL_IPCC_EF":("TJ","kg_CO2_per_TJ"),
    "PETROL_IPCC_NCV":("kg","MJ_per_kg"),
    "PETROL_DENSITY":("L","kg_per_L"),
    "DIESEL_IPCC_EF":("TJ","kg_CO2_per_TJ"),
    "DIESEL_IPCC_NCV":("kg","MJ_per_kg"),
    "DIESEL_DENSITY":("L","kg_per_L"),
}
ENERGY_FIELDS=("factor_id","category","activity","unit","factor_value","factor_unit","source_name",
               "source_year","region","method","source_url","limitations")
FOOD_FIELDS=("food_key","food_label","kg_co2e_per_kg_product","unit","geographic_scope","data_year","source")
CALCULATOR_FOODS=set("beef lamb pork poultry prawns eggs milk cheese rice wheat pulses tofu vegetables tomatoes bananas".split())


def _read_table(path,fields,value_field):
    table=pd.read_csv(path,dtype=str,keep_default_na=False)
    missing=set(fields)-set(table.columns)
    if missing:
        raise ValueError(f"{path}: missing columns: {', '.join(sorted(missing))}")
    table=table.loc[:,list(fields)].apply(lambda column: column.str.strip())
    if table.empty or table.eq("").any().any():
        raise ValueError(f"{path}: every required field must have a value")
    if table[fields[0]].duplicated().any():
        raise ValueError(f"{path}: {fields[0]} must be unique")
    values=pd.to_numeric(table[value_field],errors="coerce")
    if not values.map(lambda value: math.isfinite(value) and value>=0).all():
        raise ValueError(f"{path}: {value_field} must be finite and non-negative")
    table[value_field]=values.astype(float)
    return table


def load_catalogue(energy_path,food_path):
    energy=_read_table(energy_path,ENERGY_FIELDS,"factor_value")
    food=_read_table(food_path,FOOD_FIELDS,"kg_co2e_per_kg_product")
    indexed=energy.set_index("factor_id")
    missing=set(ENERGY_UNITS)-set(indexed.index)
    if missing:
        raise ValueError(f"{energy_path}: missing factors: {', '.join(sorted(missing))}")
    unsupported=set(indexed.index)-set(ENERGY_UNITS)
    if unsupported:
        raise ValueError(f"{energy_path}: unsupported factor IDs: {', '.join(sorted(unsupported))}")
    for factor_id,(unit,factor_unit) in ENERGY_UNITS.items():
        row=indexed.loc[factor_id]
        if (row["unit"],row["factor_unit"])!=(unit,factor_unit):
            raise ValueError(f"{factor_id}: expected input unit {unit} and factor unit {factor_unit}")
    for address in energy["source_url"]:
        url=urlparse(address)
        if url.scheme not in {"http","https"} or not url.hostname or any(char.isspace() for char in address):
            raise ValueError("Energy factor source URLs must use HTTP or HTTPS")
    if not food["unit"].eq("kgCO2e/kg").all():
        raise ValueError("Food factors must use kgCO2e/kg")
    missing_food=CALCULATOR_FOODS-set(food["food_key"])
    if missing_food:
        raise ValueError(f"{food_path}: missing food factors: {', '.join(sorted(missing_food))}")
    return energy,food


def catalogue_payload(tables):
    energy,food=tables
    return {
        "energy":energy.sort_values("factor_id").to_dict("records"),
        "food":food.sort_values("food_key").to_dict("records"),
    }


def catalogue_version(tables):
    payload=json.dumps(catalogue_payload(tables),sort_keys=True,separators=(",",":"),ensure_ascii=False)
    digest=hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return f"factors-{digest[:32]}"


if __name__=="__main__":
    parser=argparse.ArgumentParser(description="Validate candidate footprint factor CSV files.")
    parser.add_argument("--energy",type=Path,default=DATASET/"emission_factors.csv")
    parser.add_argument("--food",type=Path,default=DATASET/"food_emission_factors.csv")
    args=parser.parse_args()
    try:
        print(catalogue_version(load_catalogue(args.energy,args.food)))
    except (OSError,ValueError) as exc:
        parser.exit(1,f"Factor validation failed: {exc}\n")
