import streamlit as st
from backend.services.recommendation_service import recommend_for_profile
from database.repository import save_recommendation_goal, update_progress
from database.repository import get_action_feedback, save_action_feedback
from frontend.components.journey import completed_steps, next_step_button
from frontend.components.action_summary import render_action_summary, render_ranking_details

PREFERENCES = ("Useful", "Not relevant", "Already doing this", "Unavailable", "Too costly", "Too difficult")
COST_ORDER = {"low": 0, "medium": 1, "high": 2}

def _open_progress():
    st.session_state.page="Progress tracking"
    st.session_state.nav="Progress tracking"

def _complete_goal(progress_id):
    goal=next((g for g in st.session_state.goals if g.get("db_id")==progress_id),None)
    if not goal: return
    try:
        update_progress(st.session_state.user_id,progress_id,progress_percent=100,status="completed")
        goal.update(progress=1.0,status="completed",done=True)
        st.session_state["goal_saved_message"]=f"Completed '{goal['title']}'."
    except ValueError as exc:
        st.session_state["goal_save_error"]=str(exc)
    except Exception:
        st.session_state["goal_save_error"]="Could not complete this goal. Check the local database and try again."

def _add_goal(action, rank):
    try:
        first_action=not st.session_state.goals and all(completed_steps()[:2])
        goal=save_recommendation_goal(st.session_state.user_id,{
            "action_key":action["action_id"], "category":action["category"],
            "title":action["title"], "explanation":action["reason"],
            "estimated_saving_kg_co2e":0, "difficulty":max(1,min(5,int(action["difficulty"]))),
            "relevance_score":action["relevance_score"], "rank_position":rank,
        },record_id=st.session_state.get("latest_footprint_record_id"))
        existing=next((g for g in st.session_state.goals if g["db_id"]==goal["progress_id"]),None)
        if not existing:
            st.session_state.goals.append({
                "db_id":goal["progress_id"],"recommendation_id":goal["recommendation_id"],
                "action_key":goal["action_key"],"title":goal["goal_title"],"category":goal["category"],
                "progress":goal["progress_percent"]/100,"status":goal["status"],"done":goal["status"]=="completed",
            })
        st.session_state["goal_saved_message"]=f"Saved '{action['title']}' to your goals."
        if first_action:
            st.session_state.progress_success=st.session_state.pop("goal_saved_message")
            _open_progress()
    except ValueError as exc:
        st.session_state["goal_save_error"]=str(exc)
    except Exception:
        st.session_state["goal_save_error"]="Could not save this action. Check the local database and try again."

def render():
    st.markdown("<div class='page-kicker'>Actions shaped around your habits</div>",unsafe_allow_html=True)
    st.title("Personalized recommendations")
    st.caption("Actions are matched to the habits and constraints in your lifestyle profile.")
    profile_saved,estimate_saved,goal_saved=completed_steps()
    if not (profile_saved and estimate_saved):
        next_step_button("recommendations_resume")
    elif not goal_saved:
        st.info("Step 3 of 3 · Pick an action and save it as your first goal.")
    if st.session_state.get("goal_saved_message"):
        st.success(st.session_state.pop("goal_saved_message"))
    if st.session_state.get("goal_save_error"):
        st.error(f"Could not save goal: {st.session_state.pop('goal_save_error')}")
    profile=st.session_state.profile.copy()
    if not st.session_state.get("questionnaire_saved",False):
        st.info("Using the demo profile. Complete the lifestyle questionnaire for recommendations based on your habits.")
    try:
        ranked=recommend_for_profile(profile,top_n=None)
        feedback=get_action_feedback(st.session_state.user_id)
    except Exception:
        st.error("Recommendations are temporarily unavailable. Check the action catalogue and try again.")
        return
    filters=st.columns([2,2,1.4],vertical_alignment="center")
    category=filters[0].selectbox("Category", ["All categories", *sorted({action["category"] for action in ranked})])
    order=filters[1].selectbox("Sort by", ["Profile relevance", "Lowest effort", "Lowest cost"])
    show_hidden=filters[2].checkbox("Show hidden actions")
    actions=[(rank,action) for rank,action in enumerate(ranked,1)
             if (category=="All categories" or action["category"]==category)
             and (show_hidden or not feedback.get(action["action_id"],{}).get("hidden"))]
    if order=="Lowest effort":
        actions.sort(key=lambda pair: int(pair[1]["difficulty"]))
    elif order=="Lowest cost":
        actions.sort(key=lambda pair: COST_ORDER[pair[1]["cost_tier"]])
    if not actions:
        st.info("Try a different category or show hidden actions. You can also review your lifestyle profile.")
        return
    page_size=8
    page_count=(len(actions)+page_size-1)//page_size
    count_col,page_col=st.columns([3,1],vertical_alignment="center")
    count_col.markdown(f"**{len(actions)} actions matched**")
    page=page_col.selectbox("Results page",range(1,page_count+1)) if page_count>1 else 1
    for index,action in actions[(page-1)*page_size:page*page_size]:
        with st.container(border=True):
            saved_goal=next((g for g in st.session_state.goals if g.get("action_key")==action["action_id"] or g["title"]==action["title"]),None)
            already_added=saved_goal is not None
            left,right=st.columns([4,1.25])
            with left:
                render_action_summary(action)
                st.caption(action["category"])
                with st.expander("Why this matched · ranking and source"):
                    eligibility=action.get("eligibility","general")
                    eligibility_text={"public_transport_available":"The questionnaire says public transport is practical for your commute.","short_trip_suitable":"This action is for short trips where walking or cycling is suitable.","uses_private_vehicle":"This action applies to a private vehicle commute.","has_non_plant_based_meals":"This action is shown for profiles that include non-plant-based meals.","food_waste_reported":"This action is shown when some food waste is reported.","composting_possible":"This action requires access to composting.","shops_in_person":"This action applies to in-person shopping."}.get(eligibility,"This action passed the catalogue's applicability checks for your profile.")
                    st.write(eligibility_text+" Review the action and decide whether it fits your circumstances.")
                    render_ranking_details(action,index)
                action_id=action["action_id"]
                saved_feedback=feedback.get(action_id,{})
                with st.expander("Give feedback"):
                    with st.form(f"feedback_{st.session_state.user_id}_{action_id}"):
                        preference=st.selectbox("How does this action fit?",PREFERENCES,
                                                index=PREFERENCES.index(saved_feedback.get("preference","Useful")))
                        hidden=st.checkbox("Hide this action",value=saved_feedback.get("hidden",False))
                        if st.form_submit_button("Save feedback"):
                            try:
                                save_action_feedback(st.session_state.user_id,action_id,preference,hidden)
                                st.rerun()
                            except Exception:
                                st.error("Could not save your feedback. Try again.")
                preference=saved_feedback.get("preference")
                if preference in {"Unavailable","Too costly","Too difficult"}:
                    alternatives=[item for item in ranked if item["category"]==action["category"]
                                  and item["action_id"]!=action_id and not feedback.get(item["action_id"],{}).get("hidden")
                                  and (preference!="Too costly" or COST_ORDER[item["cost_tier"]]<COST_ORDER[action["cost_tier"]])
                                  and (preference!="Too difficult" or int(item["difficulty"])<int(action["difficulty"]))
                                  and (preference!="Unavailable" or item["eligibility"]!=action["eligibility"])]
                    if alternatives:
                        alternative=alternatives[0]
                        st.caption("Alternative to consider")
                        st.write(alternative["title"])
                        st.write(alternative["description"])
            with right:
                if not already_added:
                    st.button("Add goal",key=f"add_goal_{action['action_id']}",use_container_width=True,on_click=_add_goal,args=(action,index))
                else:
                    st.success("Goal saved")
                    if saved_goal.get("status")=="completed":
                        st.caption("Completed")
                    elif saved_goal.get("status")=="paused":
                        st.caption("Paused")
                    else:
                        st.progress(saved_goal.get("progress",0),text=f"Progress · {saved_goal.get('progress',0):.0%}")
                        st.button("Mark complete",key=f"complete_recommendation_{saved_goal['db_id']}",use_container_width=True,on_click=_complete_goal,args=(saved_goal["db_id"],))
                    st.button("Track progress →",key=f"track_recommendation_{saved_goal['db_id']}",use_container_width=True,on_click=_open_progress)
    st.caption("No kg CO₂e savings are displayed because the catalogue does not yet contain validated, user-specific savings calculations.")
