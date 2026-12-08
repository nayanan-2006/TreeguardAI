
import streamlit as st
import pandas as pd
from datetime import date
from database import (
    initialize_database,
    get_connection,
    get_observations,
    insert_observation,
    get_environmental_assessment_data,
    get_environmental_observation_history
)
from environmental_assessment import (
    assess_latest_measurements,
    summarize_historical_coverage
)
from leaf_classifier import (
    load_leaf_classifier,
    predict_probabilities,
    preprocess_image,
    read_uploaded_image
)

# Page configuration
st.set_page_config(
    page_title="TreeGuard AI",
    page_icon="🌱",
    layout="wide"
)

# Initialize database
initialize_database()

# Sidebar
st.sidebar.title("🌳 TreeGuard AI")
st.sidebar.caption("Tree Monitoring & Maintenance")
page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Register Tree",
        "Tree Registry",
        "Health Monitoring",
        "General Environmental Condition Assessment",
        "Maintenance Prioritization",
        "Maintenance Task Management",
        "Leaf Image Classification"
    ]
)


@st.cache_resource
def get_leaf_classifier():
    return load_leaf_classifier()


# Main heading
st.title("🌱 TreeGuard AI")
st.caption("Monitor trees. Track health. Prioritize care.")


if page == "Dashboard":
    st.subheader("Environmental Monitoring Overview")

    conn = get_connection()

    trees = pd.read_sql_query(
        "SELECT * FROM trees", conn
    )

    observations = pd.read_sql_query(
        """
        SELECT o.*, t.species, t.location
        FROM observations o
        JOIN trees t ON o.tree_id = t.tree_id
        WHERE o.observation_id IN (
            SELECT MAX(observation_id)
            FROM observations
            GROUP BY tree_id
        )
        
        """,
        conn
    )

    tasks = pd.read_sql_query(
        "SELECT * FROM maintenance", conn
    )

    conn.close()

    total_trees = len(trees)
    total_observations = pd.read_sql_query(
        "SELECT COUNT(*) AS total FROM observations",
        get_connection()
    ).iloc[0]["total"]

    today = date.today().isoformat()

    pending = int((tasks["status"] == "Pending").sum()) \
        if not tasks.empty else 0

    completed = int((tasks["status"] == "Completed").sum()) \
        if not tasks.empty else 0

    overdue = int(
        (
            (tasks["status"] != "Completed")
            & tasks["due_date"].notna()
            & (tasks["due_date"] < today)
        ).sum()
    ) if not tasks.empty else 0

    high_priority = 0

    if not observations.empty:
        high_priority = int(
            (
                observations["health_status"].isin(
                    ["Poor", "Critical"]
                )
                | observations["damage_observed"].eq(1)
                | observations["soil_moisture"].isin(
                    ["Dry", "Waterlogged"]
                )
            ).sum()
        )

    # Summary cards
    c1, c2, c3 = st.columns(3)
    c1.metric("🌳 Registered Trees", total_trees)
    c2.metric("🩺 Latest Health Records", len(observations))
    c3.metric("🚨 Trees Needing Attention", high_priority)

    c4, c5, c6 = st.columns(3)
    c4.metric("📋 Pending Tasks", pending)
    c5.metric("⏰ Overdue Tasks", overdue)
    c6.metric("✅ Completed Tasks", completed)

    st.divider()

    left, right = st.columns(2)

    with left:
        st.subheader("Latest Health Distribution")

        if observations.empty:
            st.info("Record health observations to see this chart.")
        else:
            health_counts = (
                observations["health_status"]
                .value_counts()
                .reindex(
                    ["Healthy", "Fair", "Poor", "Critical"],
                    fill_value=0
                )
            )
            st.bar_chart(health_counts)

    with right:
        st.subheader("Trees Needing Attention")

        if observations.empty:
            st.info("No health observations available yet.")
        else:
            attention = observations[
                observations["health_status"].isin(
                    ["Poor", "Critical"]
                )
                | observations["damage_observed"].eq(1)
                | observations["soil_moisture"].isin(
                    ["Dry", "Waterlogged"]
                )
            ]

            if attention.empty:
                st.success(
                    "No recorded warning signs in the latest observations."
                )
            else:
                st.dataframe(
                    attention[
                        [
                            "tree_id",
                            "species",
                            "location",
                            "health_status",
                            "soil_moisture"
                        ]
                    ],
                    use_container_width=True,
                    hide_index=True
                )

    st.caption(
        "Dashboard indicators reflect recorded data and "
        "screening rules, not confirmed diagnoses or ML predictions."
    )


elif page == "Register Tree":
    st.subheader("Register a New Tree")

    with st.form("tree_registration_form"):
        species = st.text_input(
            "Tree species",
            placeholder="e.g., Neem"
        )

        location = st.text_input(
            "Location",
            placeholder="e.g., College campus, Block A"
        )

        planting_date = st.date_input(
            "Planting date",
            value=date.today(),
            max_value=date.today()
        )

        initial_condition = st.selectbox(
            "Initial condition",
            ["Healthy", "Fair", "Poor", "Not assessed"]
        )

        notes = st.text_area(
            "Additional notes",
            placeholder="Optional observations"
        )

        submitted = st.form_submit_button(
            "Register Tree",
            type="primary"
        )

        if submitted:
            if not species.strip() or not location.strip():
                st.error(
                    "Please enter both species and location."
                )
            else:
                conn = get_connection()
                conn.execute(
                    """
                    INSERT INTO trees
                    (species, location, planting_date,
                     initial_condition, notes)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        species.strip(),
                        location.strip(),
                        planting_date.isoformat(),
                        initial_condition,
                        notes.strip()
                    )
                )
                conn.commit()
                conn.close()

                st.success(
                    f"{species.strip()} registered successfully!"
                )
                st.rerun()

elif page == "Tree Registry":
    st.subheader("Registered Trees")

    conn = get_connection()
    trees = pd.read_sql_query(
        """
        SELECT tree_id, species, location, planting_date,
               initial_condition, notes
        FROM trees
        ORDER BY tree_id DESC
        """,
        conn
    )
    conn.close()

    if trees.empty:
        st.info(
            "No trees registered yet. Go to Register Tree "
            "to add your first tree."
        )
    else:
        st.dataframe(
            trees,
            use_container_width=True,
            hide_index=True
        )
        st.caption(f"Total registered trees: {len(trees)}")

elif page == "Health Monitoring":
    st.subheader("🌿 Record Tree Health Observation")

    conn = get_connection()

    trees = pd.read_sql_query(
        """
        SELECT tree_id, species, location
        FROM trees
        ORDER BY tree_id
        """,
        conn
    )

    conn.close()

    if trees.empty:
        st.warning(
            "No trees registered yet. Please register a tree first."
        )
    else:
        tree_options = {
            f"ID {row.tree_id} - {row.species} ({row.location})":
            int(row.tree_id)
            for row in trees.itertuples(index=False)
        }

        with st.form("health_observation_form"):
            selected_tree = st.selectbox(
                "Select tree",
                list(tree_options.keys())
            )

            observation_date = st.date_input(
                "Observation date",
                value=date.today(),
                max_value=date.today()
            )

            health_status = st.selectbox(
                "Observed health condition",
                ["Healthy", "Fair", "Poor", "Critical"]
            )

            soil_moisture = st.selectbox(
                "Soil moisture",
                ["Adequate", "Dry", "Waterlogged", "Not measured"]
            )

            watering_done = st.checkbox(
                "Watering completed during this observation"
            )

            damage_observed = st.checkbox(
                "Visible damage or disease symptoms observed"
            )

            st.subheader("Environmental Measurements (Optional)")
            temperature_c = st.number_input(
                "Temperature (°C; -10 to 60)",
                min_value=-10.0,
                max_value=60.0,
                value=None,
                step=0.1,
                format="%.1f"
            )

            humidity_pct = st.number_input(
                "Relative humidity (%; 0 to 100)",
                min_value=0.0,
                max_value=100.0,
                value=None,
                step=0.1,
                format="%.1f"
            )

            rainfall_mm = st.number_input(
                "Rainfall (mm; 0 to 500)",
                min_value=0.0,
                max_value=500.0,
                value=None,
                step=0.1,
                format="%.1f",
                help=(
                    "Optional. Record the measurement period in the "
                    "observation notes; no daily period is assumed."
                )
            )

            st.caption(
                "These ranges are data-entry limits, not disease-risk "
                "thresholds. Rainfall's measurement period is not inferred."
            )

            notes = st.text_area(
                "Observation notes",
                placeholder="Describe leaves, stem, pests or other signs"
            )

            submitted = st.form_submit_button(
                "Save Observation",
                type="primary"
            )

            if submitted:
                try:
                    insert_observation(
                        tree_options[selected_tree],
                        observation_date.isoformat(),
                        health_status,
                        soil_moisture,
                        int(watering_done),
                        int(damage_observed),
                        notes.strip(),
                        temperature_c=temperature_c,
                        humidity_pct=humidity_pct,
                        rainfall_mm=rainfall_mm
                    )
                except ValueError as error:
                    st.error(str(error))
                else:
                    st.success("Health observation saved successfully!")
                    st.rerun()

        st.divider()
        st.subheader("Recent Observations")

        observations = pd.DataFrame(get_observations())

        if observations.empty:
            st.info("No health observations recorded yet.")
        else:
            display_labels = {
                "temperature_c": "Temperature (°C)",
                "humidity_pct": "Relative humidity (%)",
                "rainfall_mm": "Rainfall (mm)"
            }
            observations = observations.rename(columns=display_labels)
            for label in display_labels.values():
                observations[label] = observations[label].map(
                    lambda value: (
                        "Not recorded" if pd.isna(value) else f"{value:g}"
                    )
                )

            st.dataframe(
                observations,
                use_container_width=True,
                hide_index=True
            )

elif page == "General Environmental Condition Assessment":
    st.subheader("General Environmental Condition Assessment")
    st.info(
        "Assessment statuses describe the completeness of recorded "
        "environmental measurements only. They do not indicate tree health, "
        "environmental suitability, or disease risk. Missing values are not "
        "treated as zero."
    )
    st.caption(
        "Rainfall values may represent different measurement periods because "
        "the application does not yet store a dedicated rainfall-period field."
    )

    assessment_records = get_environmental_assessment_data()
    if not assessment_records:
        st.info("No registered trees are available for assessment.")
    else:
        assessment_counts = {
            "Insufficient Data": 0,
            "No Environmental Measurements": 0,
            "Partially Recorded": 0,
            "Measurements Available": 0,
        }
        tree_rows = []
        historical_rows = []
        for record in assessment_records:
            assessment = assess_latest_measurements(record)
            assessment_counts[assessment["status"]] += 1
            historical = summarize_historical_coverage(record)
            has_observation = record["observation_count"] > 0

            def display_measurement(value):
                if not has_observation:
                    return "N/A"
                return "Not recorded" if value is None else value

            tree_rows.append({
                "Tree ID": record["tree_id"],
                "Species": record["species"] or "Not recorded",
                "Latest observation date": (
                    record["latest_observation_date"]
                    if has_observation else "N/A"
                ),
                "Assessment status": assessment["status"],
                "Completeness": assessment["completeness"] or "N/A",
                "Temperature (°C)": display_measurement(
                    record["temperature_c"]
                ),
                "Humidity (%)": display_measurement(record["humidity_pct"]),
                "Rainfall (mm)": display_measurement(record["rainfall_mm"]),
                "Historical observation count": (
                    historical["observation_count"]
                ),
            })
            historical_rows.append({
                "Tree ID": record["tree_id"],
                "Species": record["species"] or "Not recorded",
                "Observation count (denominator)": (
                    historical["observation_count"]
                ),
                "Temperature records": historical["measurement_counts"][
                    "temperature_c"
                ],
                "Humidity records": historical["measurement_counts"][
                    "humidity_pct"
                ],
                "Rainfall records": historical["measurement_counts"][
                    "rainfall_mm"
                ],
                "Observations with any measurement": (
                    historical["observations_with_any_measurement"]
                ),
                "Observations with all three": (
                    historical["observations_with_all_measurements"]
                ),
            })

        st.subheader("Overall Latest-Observation Coverage")
        total_trees = len(assessment_records)
        coverage_columns = st.columns(5)
        summary_metrics = (
            ("Registered trees", total_trees),
            ("Trees with no observations", assessment_counts["Insufficient Data"]),
            (
                "No measurements in latest observation",
                assessment_counts["No Environmental Measurements"],
            ),
            (
                "Partially recorded latest measurements",
                assessment_counts["Partially Recorded"],
            ),
            (
                "All latest measurements recorded",
                assessment_counts["Measurements Available"],
            ),
        )
        for column, (label, count) in zip(coverage_columns, summary_metrics):
            column.metric(label, f"{count} / {total_trees}")

        st.subheader("Tree-wise Assessment")
        st.dataframe(
            pd.DataFrame(tree_rows),
            use_container_width=True,
            hide_index=True
        )

        st.subheader("Historical Measurement Coverage")
        st.caption(
            "Values are counts of recorded observations; the observation "
            "count column is the denominator. No percentages are calculated."
        )
        st.dataframe(
            pd.DataFrame(historical_rows),
            use_container_width=True,
            hide_index=True
        )

        st.subheader("Observation History")
        tree_by_id = {
            record["tree_id"]: record for record in assessment_records
        }
        selected_tree_id = st.selectbox(
            "Select a tree",
            options=list(tree_by_id),
            format_func=lambda tree_id: (
                f'{tree_id} — {tree_by_id[tree_id]["species"] or "Unknown species"}'
            ),
            key="environmental_history_tree"
        )
        history = get_environmental_observation_history(selected_tree_id)
        if not history:
            st.info("No observations are recorded for this tree.")
        else:
            history_rows = []
            for observation in history:
                history_rows.append({
                    "Observation ID": observation["observation_id"],
                    "Observation date": observation["observation_date"],
                    "Temperature (°C)": (
                        "Not recorded"
                        if observation["temperature_c"] is None
                        else observation["temperature_c"]
                    ),
                    "Humidity (%)": (
                        "Not recorded"
                        if observation["humidity_pct"] is None
                        else observation["humidity_pct"]
                    ),
                    "Rainfall (mm)": (
                        "Not recorded"
                        if observation["rainfall_mm"] is None
                        else observation["rainfall_mm"]
                    ),
                    "Notes": observation["notes"] or "Not recorded",
                })
            st.dataframe(
                pd.DataFrame(history_rows),
                use_container_width=True,
                hide_index=True
            )
        st.caption(
            "Observation history is shown in chronological order. It does not "
            "calculate trends or infer missing values."
        )

elif page == "Maintenance Prioritization":
    st.subheader("🚨 Tree Maintenance Prioritization")

    st.write(
        "Review recorded observations to identify trees "
        "that may need inspection or maintenance."
    )

    conn = get_connection()

    records = pd.read_sql_query(
        """
        SELECT
            t.tree_id,
            t.species,
            t.location,
            o.observation_date,
            o.health_status,
            o.soil_moisture,
            o.damage_observed,
            o.watering_done,
            o.notes
        FROM trees t
        LEFT JOIN observations o
            ON t.tree_id = o.tree_id
            AND o.observation_id = (
                SELECT o2.observation_id
                FROM observations o2
                WHERE o2.tree_id = t.tree_id
                ORDER BY o2.observation_date DESC,
                         o2.observation_id DESC
                LIMIT 1
            )
        ORDER BY t.tree_id
        """,
        conn
    )

    conn.close()

    if records.empty:
        st.info("Register a tree to get started.")

    else:
        def assess_priority(row):
            score = 0
            reasons = []

            status = row["health_status"]
            moisture = row["soil_moisture"]

            if status == "Critical":
                score += 5
                reasons.append("Critical health condition")
            elif status == "Poor":
                score += 4
                reasons.append("Poor health condition")
            elif status == "Fair":
                score += 2
                reasons.append("Fair health condition")

            if moisture == "Dry":
                score += 2
                reasons.append("Dry soil")

            if moisture == "Waterlogged":
                score += 2
                reasons.append("Waterlogged soil")

            if row["damage_observed"] == 1:
                score += 3
                reasons.append("Visible damage reported")

            if pd.isna(row["observation_date"]):
                score += 2
                reasons.append("No health observation recorded")

            if not reasons:
                reasons.append("No issue identified in latest record")

            if score >= 6:
                priority = "High"
            elif score >= 3:
                priority = "Medium"
            else:
                priority = "Low"

            return pd.Series({
                "priority_score": score,
                "priority": priority,
                "reason": "; ".join(reasons)
            })

        assessments = records.apply(assess_priority, axis=1)
        result = pd.concat([records, assessments], axis=1)

        priority_order = {"High": 0, "Medium": 1, "Low": 2}

        result["_order"] = result["priority"].map(priority_order)
        result = result.sort_values(
            ["_order", "priority_score"],
            ascending=[True, False]
        ).drop(columns="_order")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "High Priority",
            int((result["priority"] == "High").sum())
        )
        col2.metric(
            "Medium Priority",
            int((result["priority"] == "Medium").sum())
        )
        col3.metric(
            "Low Priority",
            int((result["priority"] == "Low").sum())
        )

        st.caption(
            "Rule-based screening only. Priorities are not "
            "ML predictions or confirmed diagnoses."
        )

        st.dataframe(
            result[
                [
                    "tree_id",
                    "species",
                    "location",
                    "observation_date",
                    "health_status",
                    "soil_moisture",
                    "priority_score",
                    "priority",
                    "reason"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

        st.subheader("Create a Maintenance Task")

        with st.form("maintenance_form"):
            tree_ids = result["tree_id"].tolist()

            selected_id = st.selectbox(
                "Select tree ID",
                tree_ids
            )

            task = st.selectbox(
                "Maintenance action",
                [
                    "Inspect tree",
                    "Water tree",
                    "Check soil drainage",
                    "Inspect for pests or disease",
                    "Assess physical damage"
                ]
            )

            task_priority = st.selectbox(
                "Task priority",
                ["High", "Medium", "Low"]
            )

            due_date = st.date_input("Due date")

            task_notes = st.text_area("Task notes")

            save_task = st.form_submit_button(
                "Create Maintenance Task",
                type="primary"
            )

            if save_task:
                conn = get_connection()

                conn.execute(
                    """
                    INSERT INTO maintenance
                    (tree_id, task, priority, due_date, status, notes)
                    VALUES (?, ?, ?, ?, 'Pending', ?)
                    """,
                    (
                        int(selected_id),
                        task,
                        task_priority,
                        due_date.isoformat(),
                        task_notes.strip()
                    )
                )

                conn.commit()
                conn.close()

                st.success("Maintenance task created successfully!")
                st.rerun()

        st.subheader("Maintenance Task Register")

        conn = get_connection()

        tasks = pd.read_sql_query(
            """
            SELECT
                m.maintenance_id,
                t.species,
                t.location,
                m.task,
                m.priority,
                m.due_date,
                m.status,
                m.notes
            FROM maintenance m
            JOIN trees t ON m.tree_id = t.tree_id
            ORDER BY
                CASE m.priority
                    WHEN 'High' THEN 1
                    WHEN 'Medium' THEN 2
                    ELSE 3
                END,
                m.due_date
            """,
            conn
        )

        conn.close()

        if tasks.empty:
            st.info("No maintenance tasks created yet.")
        else:
            st.dataframe(
                tasks,
                use_container_width=True,
                hide_index=True
            )

elif page == "Maintenance Task Management":
    st.subheader("📋 Maintenance Task Management")

    conn = get_connection()

    tasks = pd.read_sql_query(
        """
        SELECT
            m.maintenance_id,
            m.tree_id,
            t.species,
            t.location,
            m.task,
            m.priority,
            m.due_date,
            m.status,
            m.notes
        FROM maintenance m
        JOIN trees t ON m.tree_id = t.tree_id
        ORDER BY
            CASE m.status
                WHEN 'Pending' THEN 1
                WHEN 'In Progress' THEN 2
                ELSE 3
            END,
            m.due_date
        """,
        conn
    )

    conn.close()

    if tasks.empty:
        st.info(
            "No maintenance tasks yet. Create one from "
            "Maintenance Prioritization."
        )
    else:
        today = date.today().isoformat()

        pending_count = int((tasks["status"] == "Pending").sum())
        progress_count = int(
            (tasks["status"] == "In Progress").sum()
        )
        completed_count = int(
            (tasks["status"] == "Completed").sum()
        )

        overdue_mask = (
            (tasks["status"] != "Completed")
            & tasks["due_date"].notna()
            & (tasks["due_date"] < today)
        )
        overdue_count = int(overdue_mask.sum())

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Pending", pending_count)
        c2.metric("In Progress", progress_count)
        c3.metric("Completed", completed_count)
        c4.metric("Overdue", overdue_count)

        tasks["Overdue"] = overdue_mask.map(
            {True: "Yes", False: "No"}
        )

        st.subheader("All Maintenance Tasks")
        st.dataframe(
            tasks,
            use_container_width=True,
            hide_index=True
        )

        st.divider()
        st.subheader("Update Task Status")

        task_ids = tasks["maintenance_id"].tolist()

        selected_task_id = st.selectbox(
            "Select maintenance task",
            task_ids,
            format_func=lambda task_id: (
                f"Task #{task_id} — "
                f"{tasks.loc[
                    tasks['maintenance_id'] == task_id,
                    'task'
                ].iloc[0]}"
            )
        )

        current_status = tasks.loc[
            tasks["maintenance_id"] == selected_task_id,
            "status"
        ].iloc[0]

        new_status = st.selectbox(
            "New status",
            ["Pending", "In Progress", "Completed"],
            index=[
                "Pending", "In Progress", "Completed"
            ].index(current_status)
            if current_status in [
                "Pending", "In Progress", "Completed"
            ] else 0
        )

        if st.button("Save Status", type="primary"):
            conn = get_connection()
            conn.execute(
                """
                UPDATE maintenance
                SET status = ?
                WHERE maintenance_id = ?
                """,
                (new_status, int(selected_task_id))
            )
            conn.commit()
            conn.close()

            st.success("Maintenance task status updated!")
            st.rerun()

elif page == "Leaf Image Classification":
    st.subheader("Apple Leaf Image Classification")
    st.write(
        "Upload an apple leaf image for an experimental classification "
        "result from the saved baseline model."
    )

    uploaded_file = st.file_uploader(
        "Choose a JPG, JPEG, or PNG image",
        type=["jpg", "jpeg", "png"],
        key="leaf_classification_upload"
    )

    if uploaded_file is not None:
        try:
            image = read_uploaded_image(uploaded_file.getvalue())
        except ValueError as error:
            st.error(f"Unable to read this image: {error}")
        else:
            st.image(image, caption="Uploaded leaf image", width=400)

            try:
                with st.spinner("Loading model and classifying image..."):
                    model, class_names = get_leaf_classifier()
                    probabilities = predict_probabilities(
                        model,
                        preprocess_image(image)
                    )
            except (ImportError, OSError, RuntimeError, ValueError) as error:
                st.error(f"Image classification is unavailable: {error}")
            else:
                predicted_index = int(probabilities.argmax())
                predicted_class = class_names[predicted_index]
                confidence = float(probabilities[predicted_index])

                st.success(f"Predicted class: {predicted_class}")
                st.metric("Predicted-class confidence", f"{confidence:.1%}")
                st.subheader("Class scores")
                for class_name, probability in zip(
                    class_names,
                    probabilities
                ):
                    st.write(f"{class_name}: {float(probability):.1%}")
                    st.progress(float(probability))

                st.warning(
                    "This is an experimental image-classification result, "
                    "not a substitute for expert assessment. The model score "
                    "is not the probability that a tree biologically has a "
                    "disease, and the folder-derived labels have not been "
                    "independently scientifically verified."
                )
