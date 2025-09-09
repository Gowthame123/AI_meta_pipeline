import streamlit as st
import database
import uuid
import pandas as pd
import datetime
import google.generativeai as genai
import sqlite3

# # --- Add this code at the top of your file ---

# # Replace 'YOUR_GEMINI_PRO_API_KEY_HERE' with your actual key.
# gemini_api_key = 0
# # Load the API key from st.secrets and configure the API
# if not gemini_api_key or gemini_api_key == "YOUR_GEMINI_PRO_API_KEY_HERE":
#     st.error("Please provide your Gemini Pro API key.")
#     st.stop()

# # This dictionary stores the conversational state of the chatbot.
# # We'll use it to track what information we need to collect from the user.
# chat_states = {
#     "initial": "ask_action",
#     "awaiting_action": "action_received",
#     "awaiting_pipeline_selection": "pipeline_selected",
#     "awaiting_field_to_modify": "field_to_modify_selected",
#     "awaiting_new_value": "new_value_received",
#     "collecting_create_vars": "collecting_vars"
# }

# # Define the required variables for creating a new pipeline
# required_create_vars = [
#     "DATA_FLOW_GROUP_ID", "BUSINESS_UNIT", "PRODUCT_OWNER", "TRIGGER_TYPE",
#     "BUSINESS_OBJECT_NAME", "ETL_LAYER", "COMPUTE_CLASS", "COMPUTE_CLASS_DEV",
#     "DATA_SME", "INGESTION_MODE", "INGESTION_BUCKET", "SPARK_CONFIGS",
#     "COST_CENTER", "WARNING_THRESHOLD_MINS", "WARNING_DL_GROUP",
#     "min_version", "max_version", "IS_ACTIVE", "INSERTED_BY", "UPDATED_BY"
# ]

def show():
    """
    Renders the AI chatbot interface for interacting with the pipeline database.
    """
    st.subheader("🤖 AI Assistant")

#     # Initialize chat history and chatbot state
#     if "messages" not in st.session_state:
#         st.session_state.messages = []
#     if "chatbot" not in st.session_state:
#         st.session_state.chatbot = {
#             "state": chat_states["initial"],
#             "action": None,
#             "pipeline_name": None,
#             "collected_vars": {},
#             "current_create_var_index": 0
#         }

#     # Display chat messages from history on app rerun
#     for message in st.session_state.messages:
#         with st.chat_message(message["role"]):
#             st.markdown(message["content"])

#     # Initial bot message
#     if st.session_state.chatbot["state"] == chat_states["initial"]:
#         with st.chat_message("assistant"):
#             st.markdown("Hello! I can help you manage your pipeline metadata. What would you like to do: **create**, **modify**, or **delete** a pipeline?")
#             st.session_state.chatbot["state"] = chat_states["awaiting_action"]
#             st.session_state.messages.append({"role": "assistant", "content": "Hello! I can help you manage your pipeline metadata. What would you like to do: **create**, **modify**, or **delete** a pipeline?"})

#     # Main user input handler
#     if prompt := st.chat_input("Enter your command..."):
#         st.chat_message("user").markdown(prompt)
#         st.session_state.messages.append({"role": "user", "content": prompt})
#         handle_user_prompt(prompt)

# def handle_user_prompt(prompt):
#     """
#     Manages the conversational flow of the chatbot.
#     """
#     current_state = st.session_state.chatbot["state"]
#     action = st.session_state.chatbot["action"]
    
#     response = ""
#     next_state = current_state

#     if prompt.lower() == "cancel":
#         response = "Okay, I have canceled the current operation. How can I help you next?"
#         next_state = chat_states["initial"]
#         st.session_state.chatbot = {
#             "state": next_state,
#             "action": None,
#             "pipeline_name": None,
#             "collected_vars": {},
#             "current_create_var_index": 0
#         }
    
#     # --- State: Awaiting the user's initial action ---
#     elif current_state == chat_states["awaiting_action"]:
#         if "create" in prompt.lower():
#             st.session_state.chatbot["action"] = "create"
#             st.session_state.chatbot["collected_vars"] = {}
#             st.session_state.chatbot["current_create_var_index"] = 0
#             response = "Okay, let's create a new pipeline. What is the **Pipeline Name** (DATA_FLOW_GROUP_ID)?"
#             next_state = chat_states["collecting_create_vars"]
#         elif "modify" in prompt.lower():
#             st.session_state.chatbot["action"] = "modify"
#             show_pipelines_for_selection()
#             response = "Please type the name of the pipeline you want to modify."
#             next_state = chat_states["awaiting_pipeline_selection"]
#         elif "delete" in prompt.lower():
#             st.session_state.chatbot["action"] = "delete"
#             show_pipelines_for_selection()
#             response = "Please type the name of the pipeline you want to delete."
#             next_state = chat_states["awaiting_pipeline_selection"]
#         else:
#             response = "I didn't understand that. Please choose **create**, **modify**, or **delete**."
#             next_state = chat_states["awaiting_action"]

#     # --- State: Awaiting pipeline selection for modify/delete ---
#     elif current_state == chat_states["awaiting_pipeline_selection"]:
#         pipeline_name_to_act_on = prompt.strip()
#         all_pipelines = database.get_all_pipelines()
        
#         if pipeline_name_to_act_on in [p["DATA_FLOW_GROUP_ID"] for p in all_pipelines]:
#             st.session_state.chatbot["pipeline_name"] = pipeline_name_to_act_on
            
#             if action == "delete":
#                 if database.delete_pipeline(pipeline_name_to_act_on):
#                     response = f"Pipeline '{pipeline_name_to_act_on}' and all its related data have been successfully deleted."
#                     next_state = chat_states["initial"]
#                 else:
#                     response = f"An error occurred while trying to delete '{pipeline_name_to_act_on}'. Please check the logs."
#                     next_state = chat_states["initial"]
#             elif action == "modify":
#                 st.session_state.chatbot["collected_vars"] = database.get_pipeline_by_id(pipeline_name_to_act_on)
#                 response = f"Which field would you like to modify for '{pipeline_name_to_act_on}'? You can choose from: {list(st.session_state.chatbot['collected_vars'].keys())}."
#                 next_state = chat_states["awaiting_field_to_modify"]
#         else:
#             response = "That pipeline name was not found. Please try again or type 'cancel'."
#             next_state = chat_states["awaiting_pipeline_selection"]
    
#     # --- State: Awaiting the field to modify ---
#     elif current_state == chat_states["awaiting_field_to_modify"]:
#         field_to_modify = prompt.strip().upper()
#         if field_to_modify in st.session_state.chatbot["collected_vars"]:
#             st.session_state.chatbot["field_to_modify"] = field_to_modify
#             response = f"The current value for **{field_to_modify}** is '{st.session_state.chatbot['collected_vars'].get(field_to_modify)}'. What is the new value?"
#             next_state = chat_states["awaiting_new_value"]
#         else:
#             response = "That is not a valid field. Please choose from the list I provided."
#             next_state = chat_states["awaiting_field_to_modify"]

#     # --- State: Awaiting the new value for the field ---
#     elif current_state == chat_states["awaiting_new_value"]:
#         field_to_modify = st.session_state.chatbot["field_to_modify"]
#         pipeline_data = st.session_state.chatbot["collected_vars"]
#         pipeline_data[field_to_modify] = prompt.strip()
#         pipeline_data["UPDATED_TS"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

#         try:
#             database.save_general_info(pipeline_data)
#             response = f"The field **{field_to_modify}** has been updated successfully for pipeline '{pipeline_data['DATA_FLOW_GROUP_ID']}'. What would you like to do next?"
#             next_state = chat_states["initial"]
#         except Exception as e:
#             response = f"An error occurred while updating the pipeline: {e}"
#             next_state = chat_states["initial"]

#     # --- State: Collecting variables for a new pipeline ---
#     elif current_state == chat_states["collecting_create_vars"]:
#         collected_vars = st.session_state.chatbot["collected_vars"]
#         current_var_index = st.session_state.chatbot["current_create_var_index"]
        
#         # Store the variable from the last prompt
#         last_var = required_create_vars[current_var_index]
#         collected_vars[last_var] = prompt
        
#         st.session_state.chatbot["current_create_var_index"] += 1
        
#         # Ask for the next variable
#         if st.session_state.chatbot["current_create_var_index"] < len(required_create_vars):
#             next_var = required_create_vars[st.session_state.chatbot["current_create_var_index"]]
#             response = f"What is the **{next_var}**?"
#             next_state = chat_states["collecting_create_vars"]
#         else:
#             # All variables collected, save to database
#             final_data = collected_vars
#             final_data["INSERTED_TS"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#             final_data["UPDATED_TS"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#             final_data["ETL_LAYER"] = final_data.get("ETL_LAYER", "L0")

#             try:
#                 database.save_general_info(final_data)
#                 response = f"New pipeline '{final_data['DATA_FLOW_GROUP_ID']}' created successfully!"
#             except sqlite3.IntegrityError:
#                 response = "Error creating pipeline: a pipeline with that ID already exists. Please start over."
#             except Exception as e:
#                 response = f"An unexpected error occurred: {e}"
            
#             next_state = chat_states["initial"]

#     # Send the bot's response and update the state
#     with st.chat_message("assistant"):
#         st.markdown(response)
#         st.session_state.messages.append({"role": "assistant", "content": response})
#         st.session_state.chatbot["state"] = next_state
#         if next_state == chat_states["initial"]:
#             st.rerun()


# def show_pipelines_for_selection():
#     """
#     Fetches and displays all pipelines in a list format for user selection.
#     """
#     all_pipelines = database.get_all_pipelines()
#     if all_pipelines:
#         df = pd.DataFrame(all_pipelines)
#         df_display = df[['DATA_FLOW_GROUP_ID', 'ETL_LAYER', 'BUSINESS_UNIT', 'PRODUCT_OWNER']].copy()
#         df_display.rename(columns={'DATA_FLOW_GROUP_ID': 'Pipeline Name', 'ETL_LAYER': 'Layer', 'BUSINESS_UNIT': 'Business Unit', 'PRODUCT_OWNER': 'Owner'}, inplace=True)
        
#         st.chat_message("assistant").dataframe(df_display, use_container_width=True)
#     else:
#         st.chat_message("assistant").info("No pipelines found in the database.")