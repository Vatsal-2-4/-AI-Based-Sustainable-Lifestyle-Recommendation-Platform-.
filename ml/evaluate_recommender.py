"""Offline ranking evaluation against a small manually labeled scenario set.

Labels are project-team judgments for demonstration, not population ground truth.
Run: python -m ml.evaluate_recommender
"""
from pathlib import Path
from collections import Counter
import math
import pandas as pd
from ml.models.content_recommender import load_catalogue, recommend

DATA = Path(__file__).resolve().parents[1] / "dataset" / "evaluation_profiles.csv"
BOOLEAN_FIELDS = (
    "public_transport_available","composting_possible","shops_in_person",
    "short_trips_suitable","planning_appliance_purchase","has_outdoor_cleaning",
    "has_plants","planning_fixture_replacement","segregation_service_available",
    "refill_access","has_e_waste","planning_purchase",
)
ACTION_THEMES = {
    "fewer solo vehicle trips": {"TR01","TR02","TR03","TR04"},
    "preventing household food waste": {"FO03","FO04","FO06"},
    "buying longer-lasting goods": {"SH01","SH03"},
    "reusable containers": {"WM02","WM03","WM04"},
}
CONDITIONAL_ACTIONS = {
    "TR01":"public_transport_available","TR02":"short_trips_suitable",
    "EL03":"planning_appliance_purchase","FO05":"composting_possible",
    "WA03":"has_outdoor_cleaning","WA04":"has_plants","WA05":"planning_fixture_replacement",
    "WM01":"segregation_service_available","WM02":"shops_in_person","WM03":"refill_access",
    "WM05":"has_e_waste","SH03":"planning_purchase",
}


def action_ids(value):
    return set(filter(None,str(value).split("|")))


def repeated_themes(ids):
    return ", ".join(
        f"{theme} ({'/'.join(hits)})"
        for theme, members in ACTION_THEMES.items()
        if len(hits := [action_id for action_id in ids if action_id in members]) > 1
    )

def precision_at_k(predicted, relevant, k):
    return sum(item["action_id"] in relevant for item in predicted[:k]) / k

def recall_at_k(predicted, relevant, k):
    return sum(item["action_id"] in relevant for item in predicted[:k]) / len(relevant) if relevant else 0.0

def ndcg_at_k(predicted, relevant, k):
    dcg=sum((1.0 if item["action_id"] in relevant else 0.0)/math.log2(i+2) for i,item in enumerate(predicted[:k]))
    ideal=sum(1.0/math.log2(i+2) for i in range(min(k,len(relevant))))
    return dcg/ideal if ideal else 0.0

def evaluate(k=5):
    scenarios=pd.read_csv(DATA).fillna("")
    catalogue=load_catalogue()
    known_ids=set(catalogue["action_id"])
    recommended_ids={"TF-IDF":set(),"Rules only":set()}
    results=[]
    for _,row in scenarios.iterrows():
        profile=row.drop(labels=["scenario_id","expected_action_ids","unsuitable_action_ids","scenario_notes"]).to_dict()
        for key in BOOLEAN_FIELDS:
            value=str(profile.pop(key,"")).strip().lower()
            if value in {"yes","no"}:
                profile[key]=value=="yes"
        relevant=action_ids(row["expected_action_ids"])
        unsuitable=action_ids(row["unsuitable_action_ids"])
        if not relevant or relevant & unsuitable or (relevant | unsuitable)-known_ids:
            raise ValueError(f"Invalid action labels for {row['scenario_id']}")
        for model,use_text in (("TF-IDF",True),("Rules only",False)):
            ranked=recommend(profile,top_n=k,catalogue=catalogue,use_text=use_text)
            ids=[item["action_id"] for item in ranked]
            recommended_ids[model].update(ids)
            results.append({
                "scenario":row["scenario_id"],"model":model,
                f"precision@{k}":precision_at_k(ranked,relevant,k),
                f"recall@{k}":recall_at_k(ranked,relevant,k),
                f"ndcg@{k}":ndcg_at_k(ranked,relevant,k),
                "top_actions":" ".join(ids),
                "unsuitable":" ".join(item for item in ids if item in unsuitable) if unsuitable else None,
                "unconfirmed":" ".join(item for item in ids if item in CONDITIONAL_ACTIONS
                                       and CONDITIONAL_ACTIONS[item] not in profile),
                "max_same_category":max(Counter(a["category"] for a in ranked).values(),default=0),
                "repeated_themes":repeated_themes(ids),
            })
    return pd.DataFrame(results), {model:len(ids)/len(catalogue) for model,ids in recommended_ids.items()}

if __name__ == "__main__":
    scores, extra=evaluate()
    metrics=["precision@5","recall@5","ndcg@5"]
    print(f"Scenarios: {scores['scenario'].nunique()} manually labeled profiles.")
    print(scores[["scenario","model",*metrics,"top_actions"]].to_string(index=False))
    print("\nMacro averages")
    print(scores.groupby("model")[metrics].mean().round(3).to_string())
    for model,rows in scores.groupby("model"):
        audited=rows[rows["unsuitable"].notna()]
        misses=audited[audited["unsuitable"].ne("")]
        repeated=rows[rows["repeated_themes"].ne("")]
        unconfirmed=rows[rows["unconfirmed"].ne("")]
        print(f"\n{model}: coverage={extra[model]:.3f}; unsuitable in {len(misses)}/{len(audited)} audited lists; "
              f"repeated themes in {len(repeated)}/{len(rows)} lists; "
              f"unconfirmed prerequisites in {len(unconfirmed)}/{len(rows)} lists; "
              f"at least three actions in one category in {rows['max_same_category'].ge(3).sum()}/{len(rows)} lists.")
        for row in misses.itertuples():
            print(f"  Unsuitable: {row.scenario}: {row.unsuitable}")
        for row in unconfirmed.itertuples():
            print(f"  Unconfirmed prerequisite: {row.scenario}: {row.unconfirmed}")
        for row in repeated.itertuples():
            print(f"  Repetition: {row.scenario}: {row.repeated_themes}")
