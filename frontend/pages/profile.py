import streamlit as st
import json
import csv
from hashlib import sha256
from io import StringIO
from frontend.styles import DEFAULT_PROFILE
from database.repository import export_user_data, backup_user_database, reset_demo_data, delete_user
from database.restore import read_backup, restore_backup
from backend.services.footprint_service import input_coverage


def _estimate_report(bundle):
    estimate=max(bundle["footprint_estimates"],key=lambda row: (row["created_at"],row["record_id"]))
    rows=[
        ("Saved",estimate["created_at"]),
        ("Factor set",estimate["factor_version"]),
        ("Scope","Partial annualized estimate. Transport fuel combustion, grid electricity, and food life-cycle factors use different boundaries. Water and waste are separate indicators."),
        ("Total kg CO₂e/year",estimate["total_kg_co2e"]),
    ]
    coverage=input_coverage(estimate) if estimate["input_snapshot"] else None
    rows.append(("Reported emissions categories",", ".join(coverage) if coverage else "None reported" if coverage==() else "Unavailable"))
    rows.extend((f"{category} kg CO₂e/year",value) for category,value in estimate["category_breakdown"].items())
    rows.append(("Saved activity inputs",json.dumps(estimate["input_snapshot"],ensure_ascii=False)))
    archived=estimate["input_snapshot"].get("factor_details")
    if archived is not None:
        sources={factor["source_url"] for factor in archived.get("energy",[])}
        if archived.get("food"):
            sources.add("https://ourworldindata.org/grapher/ghg-per-kg-poore")
        for source in sorted(sources):
            rows.append(("Factor source",source))
    else:
        rows.append(("Factor sources","Source details unavailable for this saved factor version."))
    rows.extend(("Saved goal",f"{goal['status'].title()}: {goal['goal_title']}") for goal in bundle["goals"])
    output=StringIO()
    writer=csv.writer(output)
    writer.writerow(["Field","Value"])
    writer.writerows(rows)
    return output.getvalue()

def _restore_data(user_id):
    st.subheader("Restore account data")
    st.caption("Choose an Evergreen JSON export or account SQLite backup. Duplicate records are skipped and existing records keep their current values.")
    uploaded=st.file_uploader("Evergreen backup",type=["json","sqlite3","sqlite","db"],key=f"restore_upload_{user_id}")
    if uploaded is None:
        return
    raw=uploaded.getvalue()
    fingerprint=(user_id,sha256(raw).hexdigest())
    preview=st.session_state.get("restore_preview")
    if st.button("Preview backup",key=f"preview_restore_{user_id}"):
        try:
            bundle=read_backup(raw,sqlite_backup=not uploaded.name.lower().endswith(".json"))
            summary=restore_backup(user_id,bundle)
            examples={
                "Lifestyle responses":[f"{row['created_at']} · {row['city']}" for row in bundle["lifestyle_responses"][:5]],
                "Footprint estimates":[f"{row['created_at']} · {row['total_kg_co2e']:,.1f} kg CO₂e/year" for row in bundle["footprint_estimates"][:5]],
                "Recommendations":[row["title"] for row in bundle["recommendations"][:5]],
                "Goals":[row["goal_title"] for row in bundle["goals"][:5]],
            }
            preview=(fingerprint,summary,examples)
            st.session_state.restore_preview=preview
        except ValueError as exc:
            st.session_state.pop("restore_preview",None)
            st.error(str(exc))
            return
    if not preview or preview[0]!=fingerprint:
        return
    summary=preview[1]
    rows=[{"Records":section.replace("_"," ").title(),"New":counts["new"],"Duplicates to skip":counts["duplicates"]}
          for section,counts in summary.items()]
    st.dataframe(rows,hide_index=True,use_container_width=True)
    with st.expander("Preview backup records"):
        st.caption("Up to five examples per record type. The table above covers the entire backup.")
        for section,examples in preview[2].items():
            if examples:
                st.write(f"**{section}**")
                for example in examples:
                    st.text(example)
    new_count=sum(counts["new"] for counts in summary.values())
    if not new_count:
        st.info("This backup contains no new records for this account.")
        return
    if st.button(f"Restore {new_count} new records",key=f"commit_restore_{user_id}",type="primary"):
        st.session_state.pop("restore_preview",None)
        try:
            bundle=read_backup(raw,sqlite_backup=not uploaded.name.lower().endswith(".json"))
            restore_backup(user_id,bundle,preview=False,expected=summary)
        except ValueError as exc:
            st.error(str(exc))
        else:
            prefixes=(f"calc_{user_id}_",f"profile_{user_id}_",f"calculator_inputs_loaded_{user_id}","db_")
            for key in list(st.session_state.keys()):
                if key.startswith(prefixes) or key in {"latest_response_id","latest_footprint_record_id","questionnaire_saved"}:
                    st.session_state.pop(key,None)
            st.session_state.profile_reset_message=f"Restored {new_count} records."
            st.rerun()


def render():
    st.title("Profile")
    st.caption("Your saved lifestyle information and preferences.")
    if st.session_state.get("profile_reset_message"):
        st.success(st.session_state.pop("profile_reset_message"))
    p=st.session_state.profile
    st.markdown(f"### {p['name']}  ·  {p['city']}")
    st.caption(st.session_state.get("user_email","Demo profile"))
    a,b,c=st.columns(3)
    a.metric("Commute mode",p['commute']); b.metric("Housing",p['housing']); c.metric("Monthly budget",f"₹{p['budget']:,.0f}")
    st.write(f"Diet: **{p['diet']}** · Electricity: **{p['electricity']} kWh/month** · Waste separation: **{p['segregation']}**")
    st.button("Edit lifestyle questionnaire",type="primary",on_click=lambda: _go_questionnaire())
    st.info("Your lifestyle responses, estimates, recommendations, and goals are stored in the local SQLite database on this computer.")
    st.subheader("Your data")
    st.caption("Choose JSON for a portable data copy, or SQLite for an account-only database backup. Password credentials are not included in either download.")
    data_cols=st.columns(2)
    try:
        bundle=export_user_data(st.session_state.user_id)
        data_cols[0].download_button("Download my data · JSON",data=json.dumps(bundle,ensure_ascii=False,indent=2),file_name="evergreen-data-export.json",mime="application/json",use_container_width=True)
    except Exception:
        st.error("Your data export is temporarily unavailable. Please try again.")
    else:
        if bundle["footprint_estimates"]:
            try:
                st.download_button("Download latest estimate summary · CSV",_estimate_report(bundle),
                                   file_name="evergreen-estimate-summary.csv",mime="text/csv")
            except Exception:
                st.error("The estimate summary is temporarily unavailable.")
    try:
        backup=backup_user_database(st.session_state.user_id)
        data_cols[1].download_button("Download account backup · SQLite",data=backup,file_name=f"evergreen-account-{st.session_state.user_id}-backup.sqlite3",mime="application/x-sqlite3",use_container_width=True)
    except Exception:
        st.error("The account database backup is temporarily unavailable. Your JSON export may still be downloaded.")
    _restore_data(st.session_state.user_id)
    is_demo=(not st.session_state.get("authenticated",False) and st.session_state.get("user_email")=="demo@example.local")
    if is_demo:
        st.subheader("Reset demo data")
        st.warning("This clears the demo profile’s saved answers, estimates, action feedback, recommendations, and goals. It keeps the built-in demo profile and cannot be undone.")
        confirmed=st.checkbox("I understand this will permanently clear the demo profile’s saved data",key="confirm_reset_demo")
        if st.button("Reset demo data",disabled=not confirmed,use_container_width=True):
            try:
                reset_demo_data(st.session_state.user_id)
                uid=st.session_state.user_id
                st.session_state.profile=DEFAULT_PROFILE.copy()
                st.session_state.goals=[]
                st.session_state.pop("latest_response_id",None)
                st.session_state.pop("latest_footprint_record_id",None)
                st.session_state.pop("questionnaire_saved",None)
                for key in list(st.session_state.keys()):
                    if key.startswith((f"calc_{uid}_",f"profile_{uid}_",f"calculator_inputs_loaded_{uid}","progress_","dashboard_progress_")):
                        st.session_state.pop(key,None)
                st.session_state.db_profile_loaded=True
                st.session_state.db_latest_footprint_loaded=True
                st.session_state.db_goals_loaded=True
                st.session_state.profile_reset_message="Demo data reset. Your profile is ready to start again."
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
            except Exception:
                st.error("We could not reset the demo data. Check that the local database is writable and try again.")
    st.divider()
    st.subheader("Delete account and saved data")
    st.warning("This permanently removes this profile, questionnaire responses, estimates, recommendations, and goals from the local database.")
    confirmed=st.checkbox("I understand this cannot be undone",key="confirm_delete_account")
    if st.button("Delete account and data",type="secondary",disabled=not confirmed):
        try:
            delete_user(st.session_state.user_id)
            st.session_state.authenticated=False
            st.session_state.user_email="demo@example.local"
            st.session_state.profile={**DEFAULT_PROFILE}
            st.session_state.goals=[]
            for key in list(st.session_state.keys()):
                if key.startswith("db_") or key.startswith("calculator_inputs_loaded_") or key in {"latest_response_id","latest_footprint_record_id","questionnaire_saved"}:
                    st.session_state.pop(key,None)
            st.session_state.page="Dashboard"; st.session_state.pending_navigation="Dashboard"
            st.success("The account and associated data were deleted.")
            st.rerun()
        except Exception:
            st.error("We could not delete this data. Please try again or inspect the local database status.")

def _go_questionnaire():
    st.session_state.page="Questionnaire"; st.session_state.nav="Questionnaire"
