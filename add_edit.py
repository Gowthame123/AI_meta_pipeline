import streamlit as st
import uuid
import database
import datetime

def show():
    """
    Main function to display the application UI for creating and editing pipelines.
    """
    # --- 1. Session State Initialization ---
    if 'form_visible' not in st.session_state:
        st.session_state['form_visible'] = False
    if 'current_pipeline_layer' not in st.session_state:
        st.session_state['current_pipeline_layer'] = "L0"
    if 'edit_pipeline_id' not in st.session_state:
        st.session_state['edit_pipeline_id'] = None
    if 'l0_num_tables' not in st.session_state:
        st.session_state['l0_num_tables'] = 1

    if st.session_state.form_visible:
        if st.button("← Back to Dashboard"):
            st.session_state.form_visible = False
            st.session_state.edit_pipeline_id = None
            st.rerun()

        current_pipeline = {}
        if st.session_state.edit_pipeline_id:
            current_pipeline = database.get_pipeline_by_id(st.session_state.edit_pipeline_id)
            if not current_pipeline:
                st.error("Pipeline not found.")
                st.session_state.form_visible = False
                st.session_state.edit_pipeline_id = None
                st.rerun()
            
            if st.session_state.current_pipeline_layer == "L0":
                if 'l0_details' in current_pipeline and current_pipeline['l0_details']:
                    st.session_state.l0_num_tables = len(current_pipeline['l0_details'])
                else:
                    st.session_state.l0_num_tables = 1

        general_data_values = current_pipeline or {}
        
        st.subheader("Create Pipeline Metadata")
        layer_options = ["L0 Raw Layer", "L1 Curated Layer", "L2 Data Product Layer"]
        layer_map = {"L0": 0, "L1": 1, "L2": 2}
        selected_layer_index = layer_map.get(general_data_values.get('ETL_LAYER', st.session_state.current_pipeline_layer), 0)
        selected_layer = st.selectbox(
            "Select Pipeline Type/Layer",
            layer_options,
            index=selected_layer_index,
            key='layer_selector'
        )
        st.session_state.current_pipeline_layer = selected_layer.split(" ")[0]
        current_layer = st.session_state.current_pipeline_layer

        with st.form("pipeline_main_form"):
            # --- General Configuration Section ---
            with st.container(border=True):
                st.subheader("General Information")
                pipeline_name = st.text_input("Pipeline Name *", value=general_data_values.get('DATA_FLOW_GROUP_ID', ''), disabled=bool(st.session_state.edit_pipeline_id))
                business_unit = st.text_input("Business Unit", value=general_data_values.get('BUSINESS_UNIT', ''))
                product_owner = st.text_input("Product Owner (e.g., your_name@company.com)", value=general_data_values.get('PRODUCT_OWNER', ''), placeholder="e.g., jane.doe@company.com")
                general_data = {
                    "DATA_FLOW_GROUP_ID": pipeline_name,
                    "layer": current_layer,
                    "BUSINESS_UNIT": business_unit,
                    "PRODUCT_OWNER": product_owner,
                    "INSERTED_TS": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "UPDATED_TS": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "IS_ACTIVE": 'Y'
                }
                col1, col2 = st.columns(2)
                with col1:
                    general_data["TRIGGER_TYPE"] = st.selectbox("Trigger type *", ["DLT", "JOB"], index=["DLT", "JOB"].index(general_data_values.get('TRIGGER_TYPE', "DLT")))
                    general_data["ETL_LAYER"] = st.text_input("ETL Layer *", value=general_data_values.get('ETL_LAYER', ''))
                    general_data["DATA_SME"] = st.text_input("Data SME *", value=general_data_values.get('DATA_SME', ''))
                    general_data["INGESTION_MODE"] = st.text_input("Ingestion Mode *", value=general_data_values.get('INGESTION_MODE', ''))
                    general_data["INGESTION_BUCKET"] = st.text_input("Ingestion bucket", value=general_data_values.get('INGESTION_BUCKET', ''))
                    general_data["SPARK_CONFIGS"] = st.text_input("Spark configs", value=general_data_values.get('SPARK_CONFIGS', ''))
                    general_data["WARNING_THRESHOLD_MINS"] = st.number_input("Warning threshold(minutes) *", min_value=0, value=int(general_data_values.get('WARNING_THRESHOLD_MINS', 0)))
                    general_data["WARNING_DL_GROUP"] = st.text_input("Warning DL group *", value=general_data_values.get('WARNING_DL_GROUP', ''))

                with col2:
                    general_data["BUSINESS_OBJECT_NAME"] = st.text_input("Business Object Name", value=general_data_values.get('BUSINESS_OBJECT_NAME', ''))
                    general_data["COMPUTE_CLASS"] = st.selectbox("Compute class *", ["Small", "Medium", "Large", "X-large"], index=["Small", "Medium", "Large", "X-large"].index(general_data_values.get('COMPUTE_CLASS', "Small")))
                    general_data["COMPUTE_CLASS_DEV"] = st.selectbox("Compute class Dev *", ["Small", "Medium", "Large", "X-large"], index=["Small", "Medium", "Large", "X-large"].index(general_data_values.get('COMPUTE_CLASS_DEV', "Small")))
                    general_data["COST_CENTER"] = st.text_input("Cost center", value=general_data_values.get('COST_CENTER', ''))
                    general_data["min_version"] = st.number_input("Min version *", value=float(general_data_values.get('min_version', 0.0)))
                    general_data["max_version"] = st.number_input("Max version *", value=float(general_data_values.get('max_version', 0.0)))
                    general_data["INSERTED_BY"] = st.text_input("Inserted By", value=general_data_values.get('INSERTED_BY', ''))
                    general_data["UPDATED_BY"] = st.text_input("Updated By", value=general_data_values.get('UPDATED_BY', ''))

            # --- L0 Forms: Dynamic Section ---
            if current_layer == "L0":
                st.header("Source Configuration")
                st.info(" The combination of Source, Source Schema, and Source Object Name for each table must also be unique and not null.")

                num_tables = st.number_input(
                    "Number of Source Tables",
                    min_value=1,
                    max_value=5,
                    value=st.session_state.l0_num_tables,
                    key='num_tables'
                )
                
                l0_tables_data_list = []
                for i in range(int(num_tables)):
                    table_data_values = current_pipeline['l0_details'][i] if 'l0_details' in current_pipeline and i < len(current_pipeline['l0_details']) else {}
                    
                    with st.expander(f"Table {i+1}", expanded=True):
                        # A delete icon for each individual L0 table
                        col_exp, col_del = st.columns([0.9, 0.1])
                        with col_exp:
                             st.subheader(f"Source Table {i+1}")
                        with col_del:
                            # Use a unique key for the delete button
                            if 'l0_id' in table_data_values:
                                if st.form_submit_button("🗑️", key=f"delete_l0_table_{table_data_values['l0_id']}"):
                                    database.delete_l0_detail(table_data_values['l0_id'])
                                    st.success(f"Source table {table_data_values['SOURCE_OBJ_NAME']} deleted.")
                                    st.rerun()

                        # Source Configuration
                        with st.container(border=True):
                            st.subheader("Source Configuration")
                            col1, col2 = st.columns(2)
                            with col1:
                                source = st.text_input("Source *", value=table_data_values.get('SOURCE', ''), key=f"source_{i}")
                                source_obj_name = st.text_input("Source object name *", value=table_data_values.get('SOURCE_OBJ_NAME', ''), key=f"source_obj_name_{i}")
                                storage_type = st.selectbox("Storage type *", ["R", "C"], index=["R", "C"].index(table_data_values.get('STORAGE_TYPE', "R")), key=f"storage_type_{i}")
                                delimeter = st.text_input("Delimeter", value=table_data_values.get('DELIMETER', ''), key=f"delimeter_{i}")
                            with col2:
                                source_obj_schema = st.text_input("Source schema *", value=table_data_values.get('SOURCE_OBJ_SCHEMA', ''), key=f"source_schema_{i}")
                                input_file_format = st.text_input("Input file format *", value=table_data_values.get('INPUT_FILE_FORMAT', ''), key=f"input_file_format_{i}")
                                custom_schema = st.text_area("Custom schema", value=table_data_values.get('CUSTOM_SCHEMA', ''), key=f"custom_schema_{i}")
                        
                        # Data Quality & Processing
                        with st.container(border=True):
                            st.subheader("Data Quality & Processing")
                            dq_logic = st.text_area("DQ Logic *", value=table_data_values.get('DQ_LOGIC', ''), key=f"dq_logic_{i}")
                            cdc_logic = st.text_area("CDC Logic *", value=table_data_values.get('CDC_LOGIC', ''), key=f"cdc_logic_{i}")
                            transform_query = st.text_area("Transform query *", value=table_data_values.get('TRANSFORM_QUERY', ''), key=f"transform_query_{i}")
                        
                        # Target Configuration
                        with st.container(border=True):
                            st.subheader("Target Configuration")
                            col1, col2 = st.columns(2)
                            with col1:
                                load_type = st.selectbox("Load type *", ["FULL", "DELTA"], index=["FULL", "DELTA"].index(table_data_values.get('LOAD_TYPE', "FULL")), key=f"load_type_{i}")
                                prestag_flag = st.selectbox("Prestag flag *", ["Y", "N"], index=["Y", "N"].index(table_data_values.get('PRESTAG_FLAG', "Y")), key=f"prestag_flag_{i}")
                                partition = st.text_input("Partition", value=table_data_values.get('PARTITION', ''), key=f"partition_{i}")
                                lob = st.text_input("LOB", value=table_data_values.get('LOB', ''), key=f"lob_{i}")
                            with col2:
                                st.subheader("Lift & Shift")
                                ls_flag = st.selectbox("LS Flag", ["Y", "N"], index=["Y", "N"].index(table_data_values.get('LS_FLAG', "N")), key=f"ls_flag_{i}")
                                ls_detail = st.text_area("LS Detail", value=table_data_values.get('LS_DETAIL', ''), key=f"ls_detail_{i}")
                        
                        table_data = {
                            "l0_id": table_data_values.get('l0_id'),
                            "LOB": lob, "SOURCE": source, "SOURCE_OBJ_SCHEMA": source_obj_schema,
                            "SOURCE_OBJ_NAME": source_obj_name, "INPUT_FILE_FORMAT": input_file_format,
                            "STORAGE_TYPE": storage_type, "CUSTOM_SCHEMA": custom_schema,
                            "DELIMETER": delimeter, "DQ_LOGIC": dq_logic,
                            "CDC_LOGIC": cdc_logic, "TRANSFORM_QUERY": transform_query,
                            "LOAD_TYPE": load_type, "PRESTAG_FLAG": prestag_flag,
                            "PARTITION": partition, "LS_FLAG": ls_flag,
                            "LS_DETAIL": ls_detail
                        }
                        l0_tables_data_list.append(table_data)

            # --- L1/L2 Forms: Static Section with Unique Keys ---
            elif current_layer in ["L1", "L2"]:
                form_data = {}
                with st.container(border=True):
                    st.subheader("Target configuration")
                    col1, col2 = st.columns(2)
                    with col1:
                        form_data["TARGET_OBJ_SCHEMA"] = st.text_input("Target schema *", value=general_data_values.get('TARGET_OBJ_SCHEMA', ''), key="target_obj_schema_L1_L2")
                        priority_options = ["Low", "Medium", "High", "Critical"]
                        try:
                            priority_index = priority_options.index(general_data_values.get('PRIORITY', 'Medium') or 'Medium')
                        except ValueError:
                            priority_index = 1
                        form_data["PRIORITY"] = st.selectbox("Priority *", priority_options, index=priority_index, key="priority_L1_L2")
                        form_data["TRANSFORM_QUERY"] = st.text_area("Transform query *", value=general_data_values.get('TRANSFORM_QUERY', ''), key="transform_query_L1_L2")
                        form_data["SOURCE_PK"] = st.text_input("Source PK", value=general_data_values.get('SOURCE_PK', ''), key="source_pk_L1_L2")
                    with col2:
                        form_data["TARGET_OBJ_NAME"] = st.text_input("Target name *", value=general_data_values.get('TARGET_OBJ_NAME', ''), key="target_obj_name_L1_L2")
                        target_obj_options = ["Table", "MV"]
                        try:
                            target_obj_index = target_obj_options.index(general_data_values.get('TARGET_OBJ_TYPE', 'Table') or 'Table')
                        except ValueError:
                            target_obj_index = 0
                        form_data["TARGET_OBJ_TYPE"] = st.selectbox("Target object type *", target_obj_options, index=target_obj_index, key="target_obj_type_L1_L2")
                        form_data["GENERIC_SCRIPTS"] = st.text_input("Generic scripts", value=general_data_values.get('GENERIC_SCRIPTS', ''), key="generic_scripts_L1_L2")
                        form_data["TARGET_PK"] = st.text_input("Target PK", value=general_data_values.get('TARGET_PK', ''), key="target_pk_L1_L2")
                        form_data["LOB"] = st.text_input("LOB *", value=general_data_values.get('LOB', ''), key="lob_L1_L2")

                with st.container(border=True):
                    st.subheader("Data Management")
                    col1, col2 = st.columns(2)
                    with col1:
                        load_type_options = ["FULL", "DELTA", "SCD"]
                        try:
                            load_type_index = load_type_options.index(general_data_values.get('LOAD_TYPE', "FULL") or "FULL")
                        except ValueError:
                            load_type_index = 0
                        form_data["LOAD_TYPE"] = st.selectbox("Load type *", load_type_options, index=load_type_index, key="load_type_L1_L2")
                        partition_method_options = ["Partition", "Liquid cluster"]
                        try:
                            partition_method_index = partition_method_options.index(general_data_values.get('PARTITION_METHOD', 'Partition') or 'Partition')
                        except ValueError:
                            partition_method_index = 0
                        form_data["PARTITION_METHOD"] = st.selectbox("Partition method", partition_method_options, index=partition_method_index, key="partition_method_L1_L2")
                        form_data["PARTITION_OR_INDEX"] = st.text_input("Partition or Index", value=general_data_values.get('PARTITION_OR_INDEX', ''), key="partition_or_index_L1_L2")
                        form_data["CUSTOM_SCRIPT_PARAMS"] = st.text_input("Custom script parameters", value=general_data_values.get('CUSTOM_SCRIPT_PARAMS', ''), key="custom_script_params_L1_L2")
                    with col2:
                        form_data["RETENTION_DETAILS"] = st.text_input("Retention details *", value=general_data_values.get('RETENTION_DETAILS', ''), key="retention_details_L1_L2")
            
            submitted = st.form_submit_button("Save All Data", type="primary")

            if submitted:
                is_valid = True
                required_general_fields = ["DATA_FLOW_GROUP_ID", "TRIGGER_TYPE", "ETL_LAYER", "COMPUTE_CLASS", "COMPUTE_CLASS_DEV", "DATA_SME", "PRODUCT_OWNER", "WARNING_THRESHOLD_MINS", "WARNING_DL_GROUP", "min_version", "max_version", "INGESTION_MODE"]
                for field in required_general_fields:
                    if not general_data.get(field):
                        st.error(f"Please fill in all required General fields marked with an asterisk (*). Missing field: '{field}'")
                        is_valid = False
                        break
                if is_valid and current_layer == "L0":
                    required_l0_fields = ["LOB", "SOURCE", "SOURCE_OBJ_SCHEMA", "SOURCE_OBJ_NAME", "INPUT_FILE_FORMAT", "STORAGE_TYPE", "DQ_LOGIC", "CDC_LOGIC", "TRANSFORM_QUERY", "LOAD_TYPE", "PRESTAG_FLAG"]
                    for table_data in l0_tables_data_list:
                        for field in required_l0_fields:
                            if not table_data.get(field):
                                st.error(f"Please fill in all required fields for all tables. Missing field: {field}")
                                is_valid = False
                                break
                        if not is_valid: break
                if is_valid and current_layer in ["L1", "L2"]:
                    required_pb_fields = ["LOB", "TARGET_OBJ_SCHEMA", "PRIORITY", "TARGET_OBJ_TYPE", "TARGET_OBJ_NAME", "TRANSFORM_QUERY", "LOAD_TYPE", "RETENTION_DETAILS", "INGESTION_MODE"]
                    for field in required_pb_fields:
                        if not form_data.get(field):
                            st.error(f"Please fill in all required fields for L{current_layer}. Missing field: '{field}'")
                            is_valid = False
                            break
                if is_valid:
                    data_for_db = general_data.copy()
                    data_for_db.pop('layer', None)
                    database.save_general_info(data_for_db)
                    if current_layer == "L0":
                        database.save_l0_details(l0_tables_data_list, data_for_db['DATA_FLOW_GROUP_ID'])
                    elif current_layer in ["L1", "L2"]:
                        database.save_pb_details(form_data, data_for_db['DATA_FLOW_GROUP_ID'])
                    st.success("Pipeline data saved successfully! ✅")
                    st.session_state.form_visible = False
                    st.session_state.edit_pipeline_id = None
                    st.rerun()
    else:
        st.subheader("Quick Actions")
        st.write("Start creating a new pipeline or choose from templates")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.container(border=True, height=120).markdown(f"""### Raw (L0) Layer\nRaw layer...""")
            if st.button("Create Raw Pipeline", key="create_raw", use_container_width=True):
                st.session_state.edit_pipeline_id = None
                st.session_state.current_pipeline_layer = "L0"
                st.session_state.form_visible = True
                st.rerun()
        with col2:
            st.container(border=True, height=120).markdown(f"""### Curated (L1) Layer\nCurated layer...""")
            if st.button("Create Curated Pipeline", key="create_curated", use_container_width=True):
                st.session_state.edit_pipeline_id = None
                st.session_state.current_pipeline_layer = "L1"
                st.session_state.form_visible = True
                st.rerun()
        with col3:
            st.container(border=True, height=120).markdown(f"""### Data Product (L2) Layer\nData Product layer...""")
            if st.button("Create Data Product Pipeline", key="create_data_product", use_container_width=True):
                st.session_state.edit_pipeline_id = None
                st.session_state.current_pipeline_layer = "L2"
                st.session_state.form_visible = True
                st.rerun()
        st.subheader("Recent Activity")
        st.write("Recently modified pipelines across all layers")
        pipelines = database.get_all_pipelines()
        if not pipelines:
            st.info("No pipelines found. Create one to get started!")
        else:
            for p in pipelines:
                col1, col2 = st.columns([4, 1])
                with col1:
                    st.markdown(f"**{p.get('DATA_FLOW_GROUP_ID', 'N/A')}**")
                    st.markdown(f"*{p.get('BUSINESS_UNIT', 'N/A')}* • Updated {p.get('UPDATED_TS', 'N/A')}")
                with col2:
                    if st.button("Edit", key=f"edit_{p.get('DATA_FLOW_GROUP_ID')}"):
                        st.session_state.edit_pipeline_id = p.get('DATA_FLOW_GROUP_ID')
                        st.session_state.current_pipeline_layer = p['ETL_LAYER']
                        st.session_state.form_visible = True
                        st.rerun()
                st.markdown("---")