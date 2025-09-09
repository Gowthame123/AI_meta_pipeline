
import sqlite3
import datetime

def init_db():
    """
    Initializes the SQLite database and creates the necessary tables.
    """
    conn = sqlite3.connect('pipelines.db')
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS data_flow_control_header (
            DATA_FLOW_GROUP_ID STRING PRIMARY KEY,
            BUSINESS_UNIT STRING,
            PRODUCT_OWNER STRING,
            TRIGGER_TYPE STRING,
            BUSINESS_OBJECT_NAME STRING,
            ETL_LAYER STRING,
            COMPUTE_CLASS STRING,
            COMPUTE_CLASS_DEV STRING,
            DATA_SME STRING,
            INGESTION_MODE STRING,
            INGESTION_BUCKET STRING,
            SPARK_CONFIGS STRING,
            COST_CENTER STRING,
            WARNING_THRESHOLD_MINS INT,
            WARNING_DL_GROUP STRING,
            min_version DECIMAL(10,2),
            max_version DECIMAL(10,2),
            IS_ACTIVE STRING,
            INSERTED_BY STRING,
            UPDATED_BY STRING,
            INSERTED_TS STRING,
            UPDATED_TS STRING
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS data_flow_l0_detail (
            l0_id INTEGER PRIMARY KEY AUTOINCREMENT,
            DATA_FLOW_GROUP_ID STRING,
            SOURCE STRING NOT NULL,
            SOURCE_OBJ_SCHEMA STRING NOT NULL,
            SOURCE_OBJ_NAME STRING NOT NULL,
            INPUT_FILE_FORMAT STRING,
            STORAGE_TYPE STRING,
            CUSTOM_SCHEMA STRING,
            DELIMETER STRING,
            DQ_LOGIC STRING,
            CDC_LOGIC STRING,
            TRANSFORM_QUERY STRING,
            LOAD_TYPE STRING,
            PRESTAG_FLAG STRING,
            PARTITION STRING,
            LS_FLAG STRING,
            LS_DETAIL STRING,
            LOB STRING,
            FOREIGN KEY (DATA_FLOW_GROUP_ID) REFERENCES data_flow_control_header(DATA_FLOW_GROUP_ID),
            PRIMARY KEY (SOURCE, SOURCE_OBJ_SCHEMA, SOURCE_OBJ_NAME)
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS data_flow_pb_detail (
            pb_id INTEGER PRIMARY KEY AUTOINCREMENT,
            DATA_FLOW_GROUP_ID STRING,
            TARGET_OBJ_SCHEMA STRING,
            TARGET_OBJ_NAME STRING,
            PRIORITY STRING,
            TARGET_OBJ_TYPE STRING,
            TRANSFORM_QUERY STRING,
            GENERIC_SCRIPTS STRING,
            SOURCE_PK STRING,
            TARGET_PK STRING,
            LOAD_TYPE STRING,
            PARTITION_METHOD STRING,
            PARTITION_OR_INDEX STRING,
            CUSTOM_SCRIPT_PARAMS STRING,
            RETENTION_DETAILS STRING,
            LOB STRING,
            FOREIGN KEY (DATA_FLOW_GROUP_ID) REFERENCES data_flow_control_header(DATA_FLOW_GROUP_ID)
        )
    """)

    conn.commit()
    conn.close()

def save_general_info(general_data):
    """Inserts or updates the header record based on DATA_FLOW_GROUP_ID."""
    conn = sqlite3.connect('pipelines.db')
    cursor = conn.cursor()
    
    data_flow_group_id = general_data.get('DATA_FLOW_GROUP_ID')
    
    expected_columns = [
        "DATA_FLOW_GROUP_ID", "BUSINESS_UNIT", "PRODUCT_OWNER", "TRIGGER_TYPE", 
        "BUSINESS_OBJECT_NAME", "ETL_LAYER", "COMPUTE_CLASS", "COMPUTE_CLASS_DEV", 
        "DATA_SME", "INGESTION_MODE", "INGESTION_BUCKET", "SPARK_CONFIGS", 
        "COST_CENTER", "WARNING_THRESHOLD_MINS", "WARNING_DL_GROUP", 
        "min_version", "max_version", "IS_ACTIVE", "INSERTED_BY", 
        "UPDATED_BY", "INSERTED_TS", "UPDATED_TS"
    ]
    
    data_for_db = {key: general_data[key] for key in expected_columns if key in general_data}
    
    cursor.execute("SELECT COUNT(*) FROM data_flow_control_header WHERE DATA_FLOW_GROUP_ID = ?", (data_flow_group_id,))
    exists = cursor.fetchone()[0]
    
    columns = ', '.join(data_for_db.keys())
    placeholders = ', '.join('?' * len(data_for_db))
    values = tuple(data_for_db.values())
    
    if exists > 0:
        update_cols = ', '.join([f'{col} = ?' for col in data_for_db.keys()])
        cursor.execute(f"UPDATE data_flow_control_header SET {update_cols} WHERE DATA_FLOW_GROUP_ID = ?", values + (data_flow_group_id,))
    else:
        cursor.execute(f"INSERT INTO data_flow_control_header ({columns}) VALUES ({placeholders})", values)
    
    conn.commit()
    conn.close()

def save_l0_details(l0_data_list, data_flow_group_id):
    """Saves a list of L0 detail records for a given pipeline header."""
    conn = sqlite3.connect('pipelines.db')
    cursor = conn.cursor()

    cursor.execute("DELETE FROM data_flow_l0_detail WHERE DATA_FLOW_GROUP_ID = ?", (data_flow_group_id,))

    for l0_data in l0_data_list:
        l0_data['DATA_FLOW_GROUP_ID'] = data_flow_group_id
        columns = ', '.join(l0_data.keys())
        placeholders = ', '.join('?' * len(l0_data))
        values = tuple(l0_data.values())
        cursor.execute(f"INSERT INTO data_flow_l0_detail ({columns}) VALUES ({placeholders})", values)
    
    conn.commit()
    conn.close()

def save_pb_details(pb_data, data_flow_group_id):
    """Saves a single L1/L2 detail record for a given pipeline header."""
    conn = sqlite3.connect('pipelines.db')
    cursor = conn.cursor()

    cursor.execute("DELETE FROM data_flow_pb_detail WHERE DATA_FLOW_GROUP_ID = ?", (data_flow_group_id,))

    pb_data['DATA_FLOW_GROUP_ID'] = data_flow_group_id
    columns = ', '.join(pb_data.keys())
    placeholders = ', '.join('?' * len(pb_data))
    values = tuple(pb_data.values())
    cursor.execute(f"INSERT INTO data_flow_pb_detail ({columns}) VALUES ({placeholders})", values)
    
    conn.commit()
    conn.close()

def get_all_pipelines():
    """
    Fetches all pipelines by selecting only from the header table.
    This prevents KeyErrors when other detail tables are missing.
    """
    conn = sqlite3.connect('pipelines.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM data_flow_control_header")
    headers = [dict(zip([col[0] for col in cursor.description], row)) for row in cursor.fetchall()]
    conn.close()
    return headers

def get_pipeline_by_id(data_flow_group_id):
    """Fetches a single pipeline and its detail records by ID."""
    conn = sqlite3.connect('pipelines.db')
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM data_flow_control_header WHERE DATA_FLOW_GROUP_ID = ?", (data_flow_group_id,))
    columns = [col[0] for col in cursor.description]
    pipeline_data = cursor.fetchone()

    if not pipeline_data:
        conn.close()
        return None

    pipeline_dict = dict(zip(columns, pipeline_data))

    cursor.execute("SELECT * FROM data_flow_l0_detail WHERE DATA_FLOW_GROUP_ID = ?", (data_flow_group_id,))
    l0_columns = [col[0] for col in cursor.description]
    l0_details = [dict(zip(l0_columns, row)) for row in cursor.fetchall()]
    pipeline_dict['l0_details'] = l0_details

    cursor.execute("SELECT * FROM data_flow_pb_detail WHERE DATA_FLOW_GROUP_ID = ?", (data_flow_group_id,))
    pb_columns = [col[0] for col in cursor.description]
    pb_details = [dict(zip(pb_columns, row)) for row in cursor.fetchall()]
    pipeline_dict['pb_details'] = pb_details
    
    conn.close()
    return pipeline_dict

def delete_pipeline(data_flow_group_id):
    """Deletes a complete pipeline and all its associated records."""
    conn = sqlite3.connect('pipelines.db')
    cursor = conn.cursor()
    
    try:
        cursor.execute("DELETE FROM data_flow_l0_detail WHERE DATA_FLOW_GROUP_ID = ?", (data_flow_group_id,))
        cursor.execute("DELETE FROM data_flow_pb_detail WHERE DATA_FLOW_GROUP_ID = ?", (data_flow_group_id,))
        cursor.execute("DELETE FROM data_flow_control_header WHERE DATA_FLOW_GROUP_ID = ?", (data_flow_group_id,))
        conn.commit()
        return True
    except sqlite3.Error as e:
        print(f"Error deleting pipeline: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()

def delete_l0_detail(l0_id):
    """Deletes a single L0 source table record."""
    conn = sqlite3.connect('pipelines.db')
    cursor = conn.cursor()
    
    try:
        cursor.execute("DELETE FROM data_flow_l0_detail WHERE l0_id = ?", (l0_id,))
        conn.commit()
        return True
    except sqlite3.Error as e:
        print(f"Error deleting L0 detail: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()