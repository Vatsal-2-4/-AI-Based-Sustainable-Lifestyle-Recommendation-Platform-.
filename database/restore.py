"""Preview and merge account exports into a local account."""

import json
import sqlite3
from datetime import date, datetime
from hashlib import sha256
from math import isfinite

from database.connection import get_connection


MAX_BYTES=10*1024*1024
MAX_RECORDS=10000
TABLES=(
    ("lifestyle_responses","lifestyle_questionnaire_responses","response_id",None,
     "city commute_mode commute_km_day commute_days_week diet_pattern housing_type monthly_budget_inr electricity_kwh_month ac_usage waste_segregation preferences_json created_at"),
    ("footprint_estimates","carbon_footprint_records","record_id","response_id",
     "response_id total_kg_co2e category_breakdown_json input_snapshot_json factor_version is_estimate created_at"),
    ("recommendations","ai_recommendations","recommendation_id","record_id",
     "record_id action_key category title explanation estimated_saving_kg_co2e estimated_cost_inr difficulty relevance_score rank_position status created_at"),
    ("goals","user_progress","progress_id","recommendation_id",
     "recommendation_id goal_title category progress_percent status notes target_date started_at updated_at completed_at"),
)
JSON_FIELDS={"preferences_json":"preferences","category_breakdown_json":"category_breakdown","input_snapshot_json":"input_snapshot"}
PREFERENCE_FIELDS={"water_usage","food_waste","shopping_habit","public_transport_available","shops_in_person","composting_possible"}
OPTIONAL={"response_id","record_id","recommendation_id","estimated_cost_inr","target_date","completed_at"}


def _encoded(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":"))


def _reject_json_constant(value):
    raise ValueError(f"Invalid JSON number: {value}")


def read_backup(raw, *, sqlite_backup=False):
    if not raw or len(raw)>MAX_BYTES:
        raise ValueError("Choose an Evergreen backup no larger than 10 MB.")
    if sqlite_backup:
        bundle=_read_sqlite(raw)
    else:
        try:
            bundle=json.loads(raw.decode("utf-8-sig"),parse_constant=_reject_json_constant)
        except (UnicodeError,RecursionError,ValueError) as exc:
            raise ValueError("Choose a valid Evergreen JSON export.") from exc
    if not isinstance(bundle,dict) or type(bundle.get("format_version",1)) is not int or bundle.get("format_version",1)!=1:
        raise ValueError("Unsupported Evergreen backup format.")
    account=bundle.get("account")
    if not isinstance(account,dict) or not isinstance(account.get("email"),str) or "@" not in account["email"]:
        raise ValueError("The backup is missing its account information.")
    owner_ids=set()
    identifiers=set()
    count=0
    for section,_,identifier,parent,_ in TABLES:
        rows=bundle.get(section)
        if not isinstance(rows,list):
            raise ValueError(f"The backup is missing a valid {section} list.")
        count+=len(rows)
        ids=set()
        for row in rows:
            if not isinstance(row,dict) or type(row.get(identifier)) is not int or row[identifier]<=0 or row[identifier] in ids:
                raise ValueError(f"{section}: invalid or repeated record ID.")
            if type(row.get("user_id")) is not int or row["user_id"]<=0:
                raise ValueError(f"{section}: invalid account ID.")
            owner_ids.add(row["user_id"])
            ids.add(row[identifier])
            link=row.get(parent) if parent else None
            if link is not None and (type(link) is not int or link not in identifiers):
                raise ValueError(f"{section}: a linked record is missing from the backup.")
        identifiers=ids
    feedback=bundle.get("action_feedback",{})
    if not isinstance(feedback,dict) or len(owner_ids)>1 or count+len(feedback)>MAX_RECORDS:
        raise ValueError("The backup must contain one account and at most 10,000 records.")
    return bundle


def _read_sqlite(raw):
    if not raw.startswith(b"SQLite format 3\x00"):
        raise ValueError("Choose an Evergreen SQLite backup.")
    try:
        with sqlite3.connect(":memory:") as source:
            source.deserialize(raw)
            source.row_factory=sqlite3.Row
            source.execute("PRAGMA trusted_schema=OFF")
            source.execute("PRAGMA query_only=ON")
            tables={row[0] for row in source.execute("SELECT name FROM sqlite_schema WHERE type='table' AND sql LIKE 'CREATE TABLE %'")}
            required={"users",*(item[1] for item in TABLES)}
            if not required.issubset(tables):
                raise ValueError("The SQLite file is missing Evergreen tables.")
            accounts=source.execute("SELECT user_id,email FROM users LIMIT 2").fetchall()
            if len(accounts)!=1:
                raise ValueError("The SQLite backup must contain exactly one account.")
            bundle={"account":dict(accounts[0])}
            for section,table,identifier,_,_ in TABLES:
                rows=[dict(row) for row in source.execute(f"SELECT * FROM {table} ORDER BY {identifier} LIMIT ?",(MAX_RECORDS+1,))]
                if any(row.get("user_id")!=accounts[0]["user_id"] for row in rows):
                    raise ValueError("The SQLite backup contains records from another account.")
                for row in rows:
                    for stored,portable in JSON_FIELDS.items():
                        if stored in row:
                            row[portable]=json.loads(row.pop(stored))
                bundle[section]=rows
            if "action_feedback" in tables:
                bundle["action_feedback"]={
                    row["action_id"]:{"preference":row["preference"],"hidden":bool(row["hidden"])}
                    for row in source.execute("SELECT action_id,preference,hidden FROM action_feedback WHERE user_id=? LIMIT ?",
                                              (accounts[0]["user_id"],MAX_RECORDS+1))
                }
            if "footprint_factor_versions" in tables:
                bundle["factor_versions"]=[
                    dict(row) for row in source.execute(
                        "SELECT factor_version,catalogue_json,recorded_at FROM footprint_factor_versions LIMIT ?",
                        (MAX_RECORDS+1,),
                    )
                ]
            return bundle
    except (sqlite3.Error,AttributeError,TypeError,RecursionError) as exc:
        raise ValueError("The SQLite backup could not be read as an Evergreen account backup.") from exc


def _row_values(row, columns):
    values={}
    numbers={"commute_km_day","commute_days_week","monthly_budget_inr","electricity_kwh_month","total_kg_co2e",
             "is_estimate","estimated_saving_kg_co2e","estimated_cost_inr","difficulty","relevance_score","rank_position","progress_percent"}
    whole={"commute_days_week","is_estimate","difficulty","rank_position","progress_percent"}
    for column in columns:
        if column in JSON_FIELDS:
            value=row.get(JSON_FIELDS[column],{} if column!="category_breakdown_json" else None)
            if not isinstance(value,dict):
                raise ValueError(f"Invalid {JSON_FIELDS[column]}.")
            if column=="preferences_json":
                value={key:item for key,item in value.items() if key in PREFERENCE_FIELDS}
                if any(type(item) not in {bool,str,type(None)} for item in value.values()):
                    raise ValueError("Invalid lifestyle preferences.")
            if column=="category_breakdown_json" and (
                not value or any(type(item) not in {int,float} or not isfinite(item) or item<0 for item in value.values())
            ):
                raise ValueError("Invalid footprint category values.")
            if column=="input_snapshot_json":
                for key in ("transport","food_kg_week","waste_kg_week","factor_details"):
                    if key in value and not isinstance(value[key],dict):
                        raise ValueError(f"Invalid saved input: {key}.")
                amount_groups=[value.get(key,{}) for key in ("transport","food_kg_week","waste_kg_week")]
                amounts=[amount for group in amount_groups for amount in group.values()]
                amounts.extend(value[key] for key in ("electricity_kwh_month","water_l_person_day") if key in value)
                if any(type(amount) not in {int,float} or not isfinite(amount) or amount<0 for amount in amounts):
                    raise ValueError("Invalid amount in a saved estimate.")
                for label,detail in value.get("factor_details",{}).items():
                    if label not in {"energy","food"} or not isinstance(detail,list) or any(
                        not isinstance(factor,dict) or (label=="energy" and not isinstance(factor.get("source_url"),str))
                        for factor in detail
                    ):
                        raise ValueError("Invalid saved factor details.")
            values[column]=_encoded(value)
            continue
        value=row.get(column)
        if column=="estimated_saving_kg_co2e" and value is None:
            value=0
        if value is None and column in OPTIONAL:
            values[column]=None
            continue
        if column in {"response_id","record_id","recommendation_id"}:
            pass  # Already validated against the parent section.
        elif column in numbers:
            if type(value) not in {int,float} or not isfinite(value) or value<0 or (column in whole and int(value)!=value):
                raise ValueError(f"Invalid {column}.")
        elif not isinstance(value,str) or len(value)>10000 or ("\x00" in value):
            raise ValueError(f"Invalid {column}.")
        if column=="target_date":
            date.fromisoformat(value)
        elif column.endswith("_at"):
            datetime.fromisoformat(value)
        values[column]=value
    return values


def _find_duplicate(db,user_id,section,table,identifier,values):
    if section=="recommendations":
        match={"action_key":values["action_key"],"record_id":values["record_id"]}
    elif section=="goals" and values["recommendation_id"] is not None:
        return db.execute("""SELECT p.progress_id FROM user_progress p
            JOIN ai_recommendations old ON old.recommendation_id=p.recommendation_id AND old.user_id=p.user_id
            JOIN ai_recommendations incoming ON incoming.action_key=old.action_key AND incoming.user_id=old.user_id
            WHERE p.user_id=? AND incoming.recommendation_id=? ORDER BY p.progress_id LIMIT 1""",
            (user_id,values["recommendation_id"])).fetchone()
    else:
        match=values
    # Compare JSON objects in Python so key order in older exports does not matter.
    scalar=[column for column in match if column not in JSON_FIELDS]
    predicates=[f"{column} IS ?" for column in scalar]
    rows=db.execute(f"SELECT * FROM {table} WHERE user_id=? AND {' AND '.join(predicates)} ORDER BY {identifier}",
                    (user_id,*(match[column] for column in scalar)))
    return next((row for row in rows if all(
        json.loads(row[column])==json.loads(match[column]) for column in match if column in JSON_FIELDS
    )),None)


def restore_backup(user_id,bundle, *, preview=True, expected=None):
    """Dry run or atomically merge. Existing records win on duplicates."""
    report={}
    try:
        with get_connection() as db:
            db.execute("BEGIN IMMEDIATE")
            user=db.execute("SELECT email FROM users WHERE user_id=?",(user_id,)).fetchone()
            if not user or user["email"].casefold()!=bundle["account"]["email"].strip().casefold():
                raise ValueError("This backup belongs to a different account. Sign in with the email used to create it.")
            parents={}
            for section,table,identifier,parent,fields in TABLES:
                counts=report[section]={"new":0,"duplicates":0}
                imported={}
                columns=fields.split()
                for row in bundle[section]:
                    values=_row_values(row,columns)
                    if parent and values[parent] is not None:
                        values[parent]=parents[values[parent]]
                    duplicate=_find_duplicate(db,user_id,section,table,identifier,values)
                    if duplicate:
                        new_id=duplicate[identifier]
                        counts["duplicates"]+=1
                    else:
                        sql=f"INSERT INTO {table}(user_id,{','.join(columns)}) VALUES({','.join('?' for _ in range(len(columns)+1))})"
                        new_id=db.execute(sql,(user_id,*(values[column] for column in columns))).lastrowid
                        counts["new"]+=1
                    imported[row[identifier]]=new_id
                parents=imported
            counts=report["action_feedback"]={"new":0,"duplicates":0}
            for action_id,feedback in bundle.get("action_feedback",{}).items():
                if not isinstance(action_id,str) or not action_id.strip() or len(action_id)>100 or not isinstance(feedback,dict) or type(feedback.get("hidden")) is not bool:
                    raise ValueError("Invalid action feedback.")
                inserted=db.execute("""INSERT INTO action_feedback(user_id,action_id,preference,hidden) VALUES(?,?,?,?)
                    ON CONFLICT(user_id,action_id) DO NOTHING""",
                    (user_id,action_id,feedback.get("preference"),int(feedback["hidden"]))).rowcount
                counts["new" if inserted else "duplicates"]+=1
            archives=bundle.get("factor_versions",[])
            if not isinstance(archives,list) or len(archives)>MAX_RECORDS:
                raise ValueError("Invalid factor version archive.")
            if archives:
                counts=report["factor_versions"]={"new":0,"duplicates":0}
                used={row.get("factor_version") for row in bundle["footprint_estimates"]}
                for row in archives:
                    if not isinstance(row,dict) or row.get("factor_version") not in used:
                        raise ValueError("The backup contains an unrelated factor version.")
                    catalogue=_encoded(json.loads(row["catalogue_json"],parse_constant=_reject_json_constant))
                    version="factors-"+sha256(catalogue.encode("utf-8")).hexdigest()[:32]
                    if version!=row["factor_version"]:
                        raise ValueError("A factor catalogue does not match its saved version.")
                    datetime.fromisoformat(row["recorded_at"])
                    inserted=db.execute("""INSERT INTO footprint_factor_versions(factor_version,catalogue_json,recorded_at)
                        VALUES(?,?,?) ON CONFLICT DO NOTHING""",(version,catalogue,row["recorded_at"])).rowcount
                    counts["new" if inserted else "duplicates"]+=1
            if expected is not None and report!=expected:
                raise ValueError("Account records changed after the preview. Preview the backup again.")
            if preview:
                db.rollback()
    except (sqlite3.IntegrityError,sqlite3.ProgrammingError,KeyError,OverflowError,TypeError,RecursionError) as exc:
        raise ValueError("The backup contains records that do not match the Evergreen format.") from exc
    return report
