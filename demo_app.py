"""Run a seeded classroom demo in a temporary database."""

from pathlib import Path
from tempfile import TemporaryDirectory

import streamlit as st

from backend.services.footprint_service import calculate_footprint
from database import connection, repository
from database.schema import initialize_database
from frontend.main import run_app


@st.cache_resource
def prepare_demo():
    directory=TemporaryDirectory(prefix="evergreen-demo-")
    connection.DB_PATH=Path(directory.name)/"demo.db"
    initialize_database()
    user_id=repository.get_or_create_user("demo@example.local","Demo User")
    for fuel,electricity in ((12.0,220.0),(9.0,190.0)):
        inputs={"petrol_l_month":fuel,"electricity_kwh_month":electricity}
        result=calculate_footprint(inputs)
        repository.create_footprint_record(
            user_id,result["total_kg_co2e"],result["category_kg_co2e"],
            factor_version=result["factor_version"],
            input_snapshot={
                "schema_version":1,"reported_fields":["electricity","petrol"],
                "transport":{"petrol_l_month":fuel},"electricity_kwh_month":electricity,
            },
        )
    repository.create_progress(user_id,"Switch off unused lights and appliances","Electricity")
    return directory


st.set_page_config(page_title="Evergreen classroom demo",layout="wide")
prepare_demo()
st.info("Classroom demo · sample estimates and a sample goal. Data is stored in a temporary database.")
run_app()
