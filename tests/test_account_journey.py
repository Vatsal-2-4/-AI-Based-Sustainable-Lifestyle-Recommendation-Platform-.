"""Exercise the main Streamlit journey against an isolated SQLite database."""

import json
import tempfile
import unittest
from pathlib import Path

import streamlit as st
from streamlit.testing.v1 import AppTest

from backend.services.footprint_service import comparison_difference
from database import connection, repository, schema
from database.restore import read_backup, restore_backup


class AccountJourneyTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.previous_path=connection.DB_PATH
        self.addCleanup(setattr,connection,"DB_PATH",self.previous_path)
        self.addCleanup(st.cache_resource.clear)
        connection.DB_PATH=Path(self.temp.name)/"journey.db"
        st.cache_resource.clear()
        self.app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=45)
        self.run_page()

    def run_page(self):
        self.app.run()
        self.assertFalse(list(self.app.exception))
        self.assertFalse([error.value for error in self.app.error])

    @staticmethod
    def by_label(widgets,label):
        return next(widget for widget in widgets if widget.label==label)

    def navigate(self,page):
        self.app.sidebar.radio(key="nav").set_value(page)
        self.run_page()

    def click(self,label):
        self.by_label(self.app.button,label).click()
        self.run_page()

    def account(self,email,create=False):
        self.navigate("Login / Register")
        if create:
            self.by_label(self.app.radio,"Account").set_value("Create account")
            self.run_page()
            self.by_label(self.app.text_input,"Full name").set_value("Journey User")
            self.by_label(self.app.text_input,"Confirm password").set_value("Journey test password")
        self.by_label(self.app.text_input,"Email address").set_value(email)
        self.by_label(self.app.text_input,"Password").set_value("Journey test password")
        self.click("Create account" if create else "Sign in")

    def test_profile_estimate_goal_and_relogin(self):
        email="journey@example.test"
        self.account(email,create=True)
        self.assertEqual(self.app.session_state.page,"Questionnaire")
        self.by_label(self.app.text_input,"City").set_value("Pune")
        self.click("Save profile and open calculator")
        self.assertEqual(self.app.session_state.page,"Carbon footprint")
        self.by_label(self.app.number_input,"Petrol · litres/month").set_value(12.0)
        self.run_page()
        self.navigate("Dashboard")
        self.navigate("Carbon footprint")
        self.assertEqual(self.by_label(self.app.number_input,"Petrol · litres/month").value,12.0)
        self.click("Save estimate and continue")
        self.assertEqual(self.app.session_state.page,"Recommendations")
        self.click("Add goal")
        self.assertEqual(self.app.session_state.page,"Progress tracking")
        owner=self.app.session_state.user_id
        saved=repository.get_footprint_records(owner)[0]
        goal=repository.get_progress(owner)[0]
        self.assertEqual(saved["input_snapshot"]["transport"]["petrol_l_month"],12.0)
        self.by_label(self.app.slider,"Progress").set_value(40)
        self.run_page()
        self.assertEqual(repository.get_progress(owner)[0]["progress_percent"],40)

        legacy_id=repository.create_footprint_record(owner,10,{"Electricity":10},factor_version="legacy-v1")
        with connection.get_connection() as db:
            db.execute("UPDATE carbon_footprint_records SET created_at='2020-01-01 00:00:00' WHERE record_id=?",(legacy_id,))
        older=next(row for row in repository.get_footprint_records(owner) if row["record_id"]==legacy_id)
        self.assertIn("older format",comparison_difference(older,saved))
        self.assertEqual(len(repository.get_footprint_records(owner)),2)

        self.click("Sign out")
        self.account("other@example.test",create=True)
        other=self.app.session_state.user_id
        self.assertNotEqual(other,owner)
        self.navigate("Dashboard")
        self.assertFalse(self.app.session_state.goals)
        self.assertEqual(repository.get_footprint_records(other),[])
        self.assertEqual(repository.get_progress(other),[])
        self.click("Sign out")
        self.account(email)
        self.assertEqual(self.app.session_state.page,"Dashboard")
        self.assertEqual(self.app.session_state.profile["city"],"Pune")
        self.assertEqual(self.app.session_state.goals[0]["db_id"],goal["progress_id"])
        self.assertEqual(self.app.session_state.goals[0]["progress"],0.4)
        self.navigate("Progress tracking")
        self.assertTrue(any("older format" in item.value for item in self.app.markdown))

        exported=repository.export_user_data(owner)
        source_path=connection.DB_PATH
        for raw,sqlite_backup in (
            (json.dumps(exported).encode(),False),
            (repository.backup_user_database(owner),True),
        ):
            backup=read_backup(raw,sqlite_backup=sqlite_backup)
            preview=restore_backup(owner,backup)
            self.assertEqual(sum(item["new"] for item in preview.values()),0)
            with self.assertRaisesRegex(ValueError,"different account"):
                restore_backup(other,backup)
            connection.DB_PATH=Path(self.temp.name)/f"restored-{sqlite_backup}.db"
            try:
                schema.initialize_database()
                restored_user=repository.get_or_create_user(email,"Restored account")
                plan=restore_backup(restored_user,backup)
                self.assertEqual(plan["goals"]["new"],1)
                self.assertEqual(repository.get_progress(restored_user),[])
                restore_backup(restored_user,backup,preview=False,expected=plan)
                self.assertEqual(repository.get_progress(restored_user)[0]["progress_percent"],40)
                self.assertEqual(len(repository.get_footprint_records(restored_user)),2)
                self.assertEqual(sum(item["new"] for item in restore_backup(restored_user,backup).values()),0)
            finally:
                connection.DB_PATH=source_path
