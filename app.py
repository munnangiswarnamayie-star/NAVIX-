
import streamlit as st
import pandas as pd
import plotly.express as px

from datetime import datetime
from pathlib import Path
import tempfile

from modules.config import APP_NAME
from modules.database import initialize_database, get_connection

from modules.document_intelligence import analyze_document
from modules.document_reconciliation import (
    reconcile_invoice_with_purchase_order
)

from modules.dashboard_data import (
    get_dashboard_metrics,
    get_shipment_status_data,
    get_fleet_status_data,
    get_shipment_table,
    get_fleet_table
)

from modules.exception_engine import (
    run_exception_engine,
    get_saved_exceptions
)

from modules.scenario_engine import (
    simulate_shipment_delay,
    get_active_shipments,
    get_scenario_summary,
    simulate_network_delay
)

from modules.supplier_disruption_engine import (
    simulate_supplier_disruption
)

from modules.combined_scenario_engine import (
    simulate_combined_disruption
)

from modules.resolution_engine import (
    get_exception_investigation,
    get_resolution_options,
    create_resolution_proposal,
    approve_resolution,
    reject_resolution,
    get_resolution_history
)

from modules.data_bridge import prepare_import, import_records

from modules.copilot import ask_logistics_copilot, get_operational_context


# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="NAVIX | Logistics Intelligence",
    page_icon="🚛",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==================================================
# 2. DATABASE INITIALIZATION
# ==================================================

initialize_database()


# ==================================================
# 3. NAVIX ENTERPRISE UI SYSTEM
# ==================================================

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    --navix-bg: #0C1826;
    --navix-sidebar: #091521;
    --navix-surface: #132638;
    --navix-surface-2: #193246;
    --navix-surface-3: #203D50;
    --navix-teal: #36BFAE;
    --navix-teal-soft: rgba(54, 191, 174, 0.13);
    --navix-seaglass: #8BD5C6;
    --navix-amber: #D9A85F;
    --navix-coral: #E27D68;
    --navix-text: #EDF3F5;
    --navix-muted: #B9C9D2;
    --navix-border: #294154;
}

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: var(--navix-bg);
    color: var(--navix-text);
}

[data-testid="stHeader"] {
    background: rgba(12, 24, 38, 0.96);
}

[data-testid="stSidebar"] {
    background: var(--navix-sidebar);
    border-right: 1px solid var(--navix-border);
}

[data-testid="stSidebar"] * {
    font-family: 'Inter', sans-serif;
}

h1, h2, h3, h4 {
    color: var(--navix-text) !important;
    font-weight: 650 !important;
    letter-spacing: -0.35px;
}

h1 { font-size: 2rem !important; }
h2 { font-size: 1.55rem !important; }
h3 { font-size: 1.16rem !important; }
h4 { font-size: 1rem !important; }

p, li {
    color: var(--navix-muted);
    line-height: 1.65;
}

label, [data-testid="stWidgetLabel"] p {
    color: var(--navix-text) !important;
    font-weight: 500;
}

[data-testid="stCaptionContainer"] {
    color: var(--navix-muted) !important;
}

[data-testid="stMetric"] {
    background: linear-gradient(145deg, #172D40, #112536);
    border: 1px solid var(--navix-border);
    border-radius: 13px;
    padding: 17px 18px;
}

[data-testid="stMetricLabel"] {
    color: var(--navix-muted) !important;
    font-size: 0.83rem !important;
}

[data-testid="stMetricValue"] {
    color: var(--navix-text) !important;
    font-weight: 700 !important;
}

[data-testid="stMetricDelta"] {
    color: var(--navix-seaglass) !important;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    border-color: var(--navix-border) !important;
    border-radius: 13px;
    background: rgba(19, 38, 56, 0.42);
}

.stButton > button,
.stDownloadButton > button {
    background: var(--navix-teal);
    color: #08202A !important;
    border: 1px solid var(--navix-teal);
    border-radius: 9px;
    font-weight: 650;
    min-height: 2.55rem;
    transition: all 0.18s ease;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    background: #55D0BF;
    border-color: #55D0BF;
    color: #071B22 !important;
}

.stButton > button:focus,
.stDownloadButton > button:focus {
    box-shadow: 0 0 0 2px rgba(54, 191, 174, 0.28);
}

button[kind="secondary"] {
    background: var(--navix-surface-2);
    color: var(--navix-text) !important;
    border: 1px solid var(--navix-border);
}

[data-baseweb="select"] > div {
    background: var(--navix-surface) !important;
    border-color: var(--navix-border) !important;
    color: var(--navix-text) !important;
}

[data-baseweb="select"] input,
[data-baseweb="select"] span {
    color: var(--navix-text) !important;
}

[data-baseweb="popover"],
[data-baseweb="menu"],
[data-baseweb="select"] ul {
    background: var(--navix-surface-2) !important;
}

[data-baseweb="menu"] * {
    color: var(--navix-text) !important;
}

[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input {
    background: var(--navix-surface) !important;
    color: var(--navix-text) !important;
    border: 1px solid var(--navix-border) !important;
    border-radius: 9px;
    caret-color: var(--navix-teal);
}

[data-testid="stTextInput"] input::placeholder,
[data-testid="stTextArea"] textarea::placeholder {
    color: #91A7B5 !important;
}

[data-testid="stCheckbox"] label,
[data-testid="stRadio"] label {
    color: var(--navix-text) !important;
}

[data-testid="stFileUploader"] {
    background: rgba(25, 50, 70, 0.55);
    border: 1px dashed #527286;
    border-radius: 12px;
    padding: 10px;
}

[data-testid="stFileUploader"] * {
    color: var(--navix-text) !important;
}

[data-testid="stDataFrame"],
[data-testid="stTable"] {
    border: 1px solid var(--navix-border);
    border-radius: 10px;
    overflow: hidden;
}

[data-testid="stAlert"] {
    border-radius: 10px;
}

[data-testid="stAlert"] p {
    color: var(--navix-text) !important;
}

[data-testid="stSidebar"] [aria-current="true"] {
    background: var(--navix-teal-soft);
    border-radius: 8px;
}

[data-testid="stRadio"] label {
    padding-top: 5px;
    padding-bottom: 5px;
}

hr {
    border-color: var(--navix-border);
}

/* NAVIX MAIN HEADER */

.navix-header {
    background: linear-gradient(
        110deg,
        #10283B 0%,
        #17394A 58%,
        #17443F 100%
    );
    border: 1px solid #31566D;
    border-radius: 17px;
    padding: 28px 32px;
    margin: 8px 0 20px 0;
    position: relative;
    overflow: hidden;
}

.navix-brand {
    color: var(--navix-seaglass);
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 2px;
    margin-bottom: 13px;
}

.navix-title {
    color: #F3F7F8;
    font-size: 2rem;
    font-weight: 750;
    letter-spacing: -0.8px;
}

.navix-subtitle {
    color: #C4D3DA;
    font-size: 0.96rem;
    line-height: 1.6;
    max-width: 760px;
    margin-top: 9px;
}

.navix-tagline {
    color: #8BD5C6;
    font-size: 0.69rem;
    font-weight: 700;
    letter-spacing: 1.5px;
    margin-top: 17px;
}

.navix-footer {
    color: var(--navix-muted);
    font-size: 0.78rem;
    text-align: center;
    padding: 12px 4px 18px 4px;
}

/* LOGISTICS VISUAL ELEMENTS */

.navix-section-label {
    color: var(--navix-seaglass);
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 1.3px;
    text-transform: uppercase;
}

.navix-panel {
    background: linear-gradient(145deg, #132638, #102334);
    border: 1px solid #294154;
    border-radius: 13px;
    padding: 18px;
}

.navix-status {
    display: inline-block;
    padding: 5px 10px;
    border-radius: 20px;
    font-size: 0.74rem;
    font-weight: 600;
    background: rgba(54, 191, 174, 0.13);
    color: #8BD5C6;
}

@media (max-width: 768px) {
    .navix-header {
        padding: 22px 20px;
    }

    .navix-title {
        font-size: 1.55rem;
    }

    .navix-subtitle {
        font-size: 0.88rem;
    }
}

/* ==================================================
   NAVIX - LIGHT SURFACE TEXT CONTRAST
   ================================================== */

/* Standard HTML tables: dark text on light cells */
[data-testid="stTable"] table {
    background-color: #FFFFFF !important;
    border-collapse: collapse;
}

[data-testid="stTable"] th,
[data-testid="stTable"] td {
    background-color: #FFFFFF !important;
    color: #172B3A !important;
    border-color: #D5E0E6 !important;
}

/* Table text and nested elements */
[data-testid="stTable"] th *,
[data-testid="stTable"] td * {
    color: #172B3A !important;
}

/* Dataframe / Glide Data Grid theme variables */
[data-testid="stDataFrame"] {
    --gdg-bg-cell: #FFFFFF;
    --gdg-bg-cell-medium: #F3F6F8;
    --gdg-bg-header: #E8EEF2;
    --gdg-text-dark: #172B3A;
    --gdg-text-medium: #334B5C;
    --gdg-text-light: #526879;
    --gdg-border-color: #D5E0E6;
}

/* Date and time inputs */
[data-testid="stDateInput"] input,
[data-testid="stTimeInput"] input {
    background-color: var(--navix-surface) !important;
    color: var(--navix-text) !important;
    border: 1px solid var(--navix-border) !important;
}

/* Multiselect selected items */
[data-testid="stMultiSelect"] span {
    color: var(--navix-text) !important;
}

/* Expander - preserve dark NAVIX appearance */
[data-testid="stExpander"] {
    background-color: var(--navix-surface) !important;
    border: 1px solid var(--navix-border) !important;
    border-radius: 10px;
}

[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary span,
[data-testid="stExpander"] summary p {
    color: var(--navix-text) !important;
}

/* Alerts - consistent dark surface and readable light text */
[data-testid="stAlert"] {
    background-color: #193246 !important;
    border: 1px solid var(--navix-border) !important;
}

[data-testid="stAlert"] p,
[data-testid="stAlert"] span {
    color: var(--navix-text) !important;
}

/* Light-background Markdown tables */
.stMarkdown table {
    background-color: #FFFFFF;
}

.stMarkdown table th,
.stMarkdown table td {
    color: #172B3A !important;
    border-color: #D5E0E6 !important;
}

/* Ensure text inside light input surfaces remains readable */
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input {
    color: #EDF3F5 !important;
}


/* ==================================================
   NAVIX - FORCE DARK TEXT INSIDE LIGHT COMPONENTS
   ================================================== */

:root {
    --navix-light-text: #111827;
}

/* Text input fields */
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stDateInput"] input,
[data-testid="stTimeInput"] input {
    color: #111827 !important;
    -webkit-text-fill-color: #111827 !important;
}

/* Selectbox selected value */
[data-testid="stSelectbox"] [data-baseweb="select"] *,
[data-testid="stMultiSelect"] [data-baseweb="select"] * {
    color: #111827 !important;
}

/* Dropdown menus and their options */
div[data-baseweb="popover"],
div[data-baseweb="popover"] *,
div[data-baseweb="menu"],
div[data-baseweb="menu"] * {
    color: #111827 !important;
}

/* Standard tables */
[data-testid="stTable"] table,
[data-testid="stTable"] th,
[data-testid="stTable"] td,
[data-testid="stTable"] th *,
[data-testid="stTable"] td * {
    color: #111827 !important;
}

/* Markdown tables */
.stMarkdown table,
.stMarkdown table th,
.stMarkdown table td,
.stMarkdown table th *,
.stMarkdown table td * {
    color: #111827 !important;
}

/* Dataframe text */
[data-testid="stDataFrame"] {
    --gdg-text-dark: #111827;
    --gdg-text-medium: #111827;
    --gdg-text-light: #374151;
    --gdg-bg-cell: #FFFFFF;
    --gdg-bg-header: #E8EEF2;
}

/* File uploader: dark text on its light inner surface */
[data-testid="stFileUploader"] section {
    background-color: #FFFFFF !important;
}

[data-testid="stFileUploader"] section *,
[data-testid="stFileUploader"] section button {
    color: #111827 !important;
}

/* Light-background alerts */
[data-testid="stAlert"] {
    color: #111827 !important;
}

[data-testid="stAlert"] p,
[data-testid="stAlert"] span {
    color: #111827 !important;
}

/* Light-background expander content */
[data-testid="stExpander"] div[role="region"] {
    color: #111827 !important;
}

/* Light-background containers */
div[data-testid="stVerticalBlockBorderWrapper"]:has(
    [data-testid="stTable"]
) {
    color: #111827 !important;
}


</style>
""", unsafe_allow_html=True)


# ==================================================
# 4. SIDEBAR NAVIGATION
# ==================================================

with st.sidebar:
    
    # NAVIX LOGO
    st.image("assets/navix_logo.png", width=140)

    # NAVIX BRANDING
    st.html("""
    <div style="
        padding: 4px 4px 18px 4px;
        border-bottom: 1px solid #294154;
        margin-bottom: 16px;
    ">
        <div style="
            color: #8BD5C6;
            font-size: 1.65rem;
            font-weight: 800;
            letter-spacing: 2px;
        ">NAVIX</div>

        <div style="
            color: #8BD5C6;
            font-size: 0.76rem;
            font-weight: 600;
            margin-top: 5px;
        ">Smarter Logistics. Stronger Supply Chains.</div>

        <div style="
            color: #8BD5C6;
            font-size: 0.68rem;
            font-weight: 600;
            margin-top: 7px;
            letter-spacing: 1.2px;
        ">LOGISTICS INTELLIGENCE PLATFORM</div>
    </div>
    """)

    st.divider()

    page = st.radio(
        "NAVIGATION",
        [
            "Command Center",
            "Fleet Overview",
            "Shipment Monitoring",
            "Exception Engine",
            "Scenario Simulator",
            "Document Intelligence",
            "Legacy Data Bridge",
            "Logistics Copilot",
            "Analytics & Reports",
            "Audit Centre"
        ],
        key="main_navigation"
    )


    st.divider()

    

    st.markdown("### ORGANISATION")

    st.write("EastCoast Freight & Transport")

    st.caption("Visakhapatnam Operations")

    st.divider()

    st.caption("DEMONSTRATION ENVIRONMENT")
    st.caption("Synthetic operational data")


# ==================================================
# 5. NAVIX APPLICATION HEADER
# ==================================================

st.html("""
<div class="navix-header">

    <div class="navix-brand">
        NAVIX / LOGISTICS INTELLIGENCE
    </div>

    <div class="navix-title">
        Logistics Command Center
    </div>

    <div class="navix-subtitle">
        Unified operational visibility across port operations,
        fleet movement, supplier networks and cargo transportation.
    </div>

    <div class="navix-tagline">
        SMARTER LOGISTICS. STRONGER SUPPLY CHAINS.
    </div>

</div>
""")


st.info(
    "DEMONSTRATION ENVIRONMENT  |  All operational records and "
    "metrics currently displayed are synthetic demonstration data."
)


# ==================================================
# 6. COMMAND CENTER
# ==================================================

if page == "Command Center":

    metrics = get_dashboard_metrics()

    st.markdown("### Operational Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Shipments",
        metrics["total_shipments"]
    )

    col2.metric(
        "In Transit",
        metrics["in_transit_shipments"]
    )

    col3.metric(
        "Delayed Shipments",
        metrics["delayed_shipments"]
    )

    col4.metric(
        "Active Trucks",
        f'{metrics["active_trucks"]} / {metrics["total_trucks"]}'
    )

    st.write("")

    left, right = st.columns([1.5, 1])

    with left:

        st.markdown("### Shipment Status Distribution")

        status_data = get_shipment_status_data()

        fig = px.pie(
            status_data,
            names="shipment_status",
            values="shipment_count",
            hole=0.65,
            title=f'{metrics["total_shipments"]} Total Shipments',
            color_discrete_sequence=[
                "#36BFAE",
                "#D9A85F",
                "#E27D68",
                "#527D96",
                "#8BD5C6"
            ]
        )

        fig.update_layout(
            paper_bgcolor="#132638",
            plot_bgcolor="#132638",
            font=dict(
                family="Inter",
                color="#EDF3F5",
                size=12
            ),
            title_font=dict(
                color="#EDF3F5",
                size=15
            ),
            legend_title_text="",
            margin=dict(l=15, r=15, t=55, b=15)
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with right:

        st.markdown("### Fleet Status Distribution")

        fleet_data = get_fleet_status_data()

        fig2 = px.bar(
            fleet_data,
            x="status",
            y="truck_count",
            title=f'{metrics["total_trucks"]} Registered Trucks',
            labels={
                "status": "Fleet Status",
                "truck_count": "Number of Trucks"
            },
            color="status",
            color_discrete_sequence=[
                "#36BFAE",
                "#D9A85F",
                "#E27D68",
                "#527D96"
            ],
            text="truck_count"
        )

        fig2.update_layout(
            paper_bgcolor="#132638",
            plot_bgcolor="#132638",
            font=dict(
                family="Inter",
                color="#EDF3F5",
                size=12
            ),
            title_font=dict(
                color="#EDF3F5",
                size=15
            ),
            showlegend=False,
            margin=dict(l=15, r=15, t=55, b=15),
            xaxis=dict(
                gridcolor="#294154",
                linecolor="#294154"
            ),
            yaxis=dict(
                gridcolor="#294154",
                linecolor="#294154",
                title_font_color="#B9C9D2"
            )
        )

        fig2.update_traces(
            textposition="outside",
            textfont_color="#EDF3F5"
        )

        st.plotly_chart(
            fig2,
            use_container_width=True
        )

    st.markdown("### Operational Snapshot")

    a, b, c, d = st.columns(4)

    a.metric("Pending Shipments", metrics["pending_shipments"])
    b.metric("Delivered Shipments", metrics["delivered_shipments"])
    c.metric("Available Trucks", metrics["available_trucks"])
    d.metric("Under Maintenance", metrics["maintenance_trucks"])

    st.markdown("### Live Shipment Monitor")

    shipments = get_shipment_table()

    st.dataframe(
        shipments,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Operational records retrieved from the NAVIX SQLite "
        "database. Synthetic demonstration data — "
        "not live company tracking."
    )

# ==================================================
# 7. FLEET OVERVIEW
# ==================================================

elif page == "Fleet Overview":

    st.markdown("### Fleet Overview")
    st.markdown(
        "Monitor fleet capacity, vehicle availability and "
        "the resources supporting logistics operations."
    )

    metrics = get_dashboard_metrics()

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Registered Trucks", metrics["total_trucks"])
    col2.metric("Active Trucks", metrics["active_trucks"])
    col3.metric("Available Trucks", metrics["available_trucks"])

    st.divider()

    st.markdown("### Fleet Register")

    fleet = get_fleet_table()

    st.dataframe(
        fleet,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Fleet and driver records are retrieved directly "
        "from the NAVIX SQLite demonstration database."
    )


# ==================================================
# 8. SHIPMENT MONITORING
# ==================================================

elif page == "Shipment Monitoring":

    st.markdown("### Shipment Monitoring")
    st.markdown(
        "Track shipment records across their operational "
        "lifecycle, from pending dispatch to final delivery."
    )

    shipments = get_shipment_table()

    status_filter = st.selectbox(
        "Filter by shipment status",
        [
            "All",
            "In Transit",
            "Delivered",
            "Delayed",
            "Pending"
        ],
        key="shipment_status_filter"
    )

    filtered = shipments.copy()

    if status_filter != "All":
        filtered = filtered[
            filtered["shipment_status"] == status_filter
        ]

    st.markdown(
        f"### Showing {len(filtered)} Shipment Records"
    )

    st.dataframe(
        filtered,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Shipment information is retrieved directly "
        "from the SQLite database."
    )


# ==================================================
# 9. EXCEPTION ENGINE
# ==================================================

elif page == "Exception Engine":

    st.markdown("### Automated Exception Detection Engine")

    st.markdown(
        "Identify shipment delays, fleet availability "
        "problems and driver-related operational risks."
    )

    st.divider()

    # --------------------------------------------------
    # 1. RUN EXCEPTION DETECTION
    # --------------------------------------------------

    st.markdown("### Run Operational Scan")

    st.write(
        "Scan the current logistics database for "
        "operational exceptions."
    )

    if st.button(
        "Run Exception Detection",
        type="primary",
        key="run_exception_detection"
    ):

        result = run_exception_engine()

        st.success(
            f"Scan completed! "
            f"{result['detected_count']} issues identified. "
            f"{result['saved_count']} new exceptions saved."
        )

    exceptions = get_saved_exceptions()

    if exceptions:

        exception_df = pd.DataFrame(exceptions)

        total = len(exception_df)

        critical = len(
            exception_df[
                exception_df["severity"] == "Critical"
            ]
        )

        high = len(
            exception_df[
                exception_df["severity"] == "High"
            ]
        )

        open_count = len(
            exception_df[
                exception_df["resolution_status"] == "Open"
            ]
        )

        # --------------------------------------------------
        # 2. EXCEPTION OVERVIEW
        # --------------------------------------------------

        st.markdown("### Exception Overview")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total Exceptions", total)
        col2.metric("Critical", critical)
        col3.metric("High Severity", high)
        col4.metric("Open Exceptions", open_count)

        # --------------------------------------------------
        # 3. EXCEPTION REGISTER
        # --------------------------------------------------

        st.markdown("### Exception Register")

        filter1, filter2 = st.columns(2)

        with filter1:

            severity_filter = st.selectbox(
                "Filter by severity",
                ["All", "Critical", "High", "Medium", "Low"],
                key="exception_severity_filter"
            )

        with filter2:

            status_filter = st.selectbox(
                "Filter by resolution status",
                ["All", "Open", "Resolved"],
                key="exception_status_filter"
            )

        filtered = exception_df.copy()

        if severity_filter != "All":

            filtered = filtered[
                filtered["severity"] == severity_filter
            ]

        if status_filter != "All":

            filtered = filtered[
                filtered["resolution_status"] == status_filter
            ]

        st.caption(
            f"Displaying {len(filtered)} of {total} exceptions."
        )

        display_columns = [
            "exception_id",
            "shipment_id",
            "container_number",
            "exception_type",
            "severity",
            "description",
            "detected_at",
            "resolution_status"
        ]

        st.dataframe(
            filtered[display_columns],
            use_container_width=True,
            hide_index=True
        )

        # --------------------------------------------------
        # 4. EXCEPTION INVESTIGATION
        # --------------------------------------------------

        st.divider()

        st.markdown("### Exception Investigation & Resolution")

        st.write(
            "Investigate operational exceptions and identify "
            "possible corrective actions."
        )

        resource_exception_types = [
            "Truck Unavailable",
            "Driver Unavailable"
        ]

        for exception in exceptions:

            exception_id = exception["exception_id"]

            with st.expander(
                f"{exception['severity']} | "
                f"{exception['exception_type']} | "
                f"{exception['shipment_id']}"
            ):

                investigation = get_exception_investigation(
                    exception_id
                )

                if not investigation:

                    st.error("Investigation details unavailable.")

                    continue

                col1, col2 = st.columns(2)

                with col1:

                    st.write(
                        f"**Exception ID:** {exception_id}"
                    )

                    st.write(
                        f"**Shipment:** "
                        f"{investigation['shipment_id']}"
                    )

                    st.write(
                        f"**Container:** "
                        f"{investigation['container_number']}"
                    )

                    st.write(
                        f"**Origin:** "
                        f"{investigation['origin']}"
                    )

                    st.write(
                        f"**Destination:** "
                        f"{investigation['destination']}"
                    )

                with col2:

                    st.write(
                        f"**Cargo:** "
                        f"{investigation['cargo_description']}"
                    )

                    st.write(
                        f"**Cargo Weight:** "
                        f"{investigation['cargo_weight_tonnes']} tonnes"
                    )

                    st.write(
                        f"**Priority:** "
                        f"{investigation['priority']}"
                    )

                    st.write(
                        f"**Shipment Status:** "
                        f"{investigation['shipment_status']}"
                    )

                    st.write(
                        f"**Expected Delivery:** "
                        f"{investigation['expected_delivery']}"
                    )

                st.write(
                    f"**Exception Description:** "
                    f"{investigation['description']}"
                )

                st.write(
                    f"**Resolution Status:** "
                    f"{investigation['resolution_status']}"
                )

                # Resource reassignment applies only
                # to truck and driver availability issues.

                if (
                    investigation["resolution_status"] == "Open"
                    and exception["exception_type"]
                    in resource_exception_types
                ):

                    st.markdown("#### Recommended Replacement Resources")

                    options_result = get_resolution_options(
                        exception_id
                    )

                    if options_result["success"]:

                        available_options = options_result["options"]

                        if available_options:

                            st.success(
                                options_result["message"]
                            )

                            option_labels = {}

                            for option in available_options:

                                label = (
                                    f"{option['truck_id']} | "
                                    f"{option['registration_number']} | "
                                    f"{option['driver_name']} | "
                                    f"{option['capacity_tonnes']} tonnes"
                                )

                                option_labels[label] = option

                            selected_label = st.selectbox(
                                "Select replacement truck and driver",
                                list(option_labels.keys()),
                                key=f"resource_option_{exception_id}"
                            )

                            selected_option = option_labels[
                                selected_label
                            ]

                            col1, col2, col3 = st.columns(3)

                            col1.metric(
                                "Truck Capacity",
                                f"{selected_option['capacity_tonnes']} tonnes"
                            )

                            col2.metric(
                                "Cargo Weight",
                                f"{selected_option['cargo_weight_tonnes']} tonnes"
                            )

                            col3.metric(
                                "Remaining Capacity",
                                f"{selected_option['remaining_capacity_tonnes']} tonnes"
                            )

                            st.caption(
                                f"Driver: {selected_option['driver_name']} | "
                                f"Licence: {selected_option['license_category']} | "
                                f"Truck Location: {selected_option['current_location']}"
                            )

                            if st.button(
                                "Create Resolution Proposal",
                                key=f"create_proposal_{exception_id}",
                                type="primary"
                            ):

                                proposal = create_resolution_proposal(
                                    exception_id,
                                    selected_option["truck_id"],
                                    selected_option["driver_id"]
                                )

                                if proposal["success"]:

                                    st.success(
                                        proposal["message"]
                                    )

                                    st.write(
                                        f"**Action ID:** "
                                        f"{proposal['action_id']}"
                                    )

                                    st.info(
                                        "The proposal is awaiting "
                                        "human approval. Shipment "
                                        "records have not yet been changed."
                                    )

                                else:

                                    st.error(proposal["message"])

                        else:

                            st.warning(
                                options_result["message"]
                            )

                    else:

                        st.warning(
                            options_result["message"]
                        )

                elif investigation["resolution_status"] == "Resolved":

                    st.success(
                        "This exception has already been resolved."
                    )

                else:

                    st.info(
                        "This exception requires operational review. "
                        "Truck-driver reassignment is not an appropriate "
                        "automatic resolution for this exception type."
                    )

        # --------------------------------------------------
        # 5. HUMAN APPROVAL CENTRE
        # --------------------------------------------------

        st.divider()

        st.markdown("### Human Approval Centre")

        st.write(
            "Review proposed resource changes before they are "
            "applied to shipment records."
        )

        resolution_history = get_resolution_history()

        pending_actions = [
            action
            for action in resolution_history
            if action["status"] == "Pending Approval"
        ]

        if pending_actions:

            action_labels = {}

            for action in pending_actions:

                label = (
                    f"{action['action_id']} | "
                    f"{action['shipment_id']} | "
                    f"Truck {action['proposed_truck_id']} | "
                    f"Driver {action['proposed_driver_id']}"
                )

                action_labels[label] = action

            selected_action_label = st.selectbox(
                "Select pending proposal",
                list(action_labels.keys()),
                key="pending_resolution_action"
            )

            selected_action = action_labels[
                selected_action_label
            ]

            st.info(
                selected_action["proposal_details"]
            )

            reviewer_note = st.text_input(
                "Reviewer note",
                value="Reviewed by operations manager",
                key="resolution_reviewer_note"
            )

            approve_col, reject_col = st.columns(2)

            with approve_col:

                if st.button(
                    "Approve Resolution",
                    type="primary",
                    key="approve_resolution_button"
                ):

                    result = approve_resolution(
                        selected_action["action_id"],
                        reviewer_note
                    )

                    if result["success"]:

                        st.success(result["message"])

                    else:

                        st.error(result["message"])

            with reject_col:

                if st.button(
                    "Reject Resolution",
                    key="reject_resolution_button"
                ):

                    result = reject_resolution(
                        selected_action["action_id"],
                        reviewer_note
                    )

                    if result["success"]:

                        st.warning(result["message"])

                    else:

                        st.error(result["message"])

        else:

            st.info(
                "No resolution proposals are currently awaiting approval."
            )

        # --------------------------------------------------
        # 6. RESOLUTION HISTORY
        # --------------------------------------------------

        st.markdown("### Resolution History")

        resolution_history = get_resolution_history()

        if resolution_history:

            history_df = pd.DataFrame(resolution_history)

            st.dataframe(
                history_df,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.caption(
                "No resolution proposals have been recorded yet."
            )

    else:

        st.info(
            "No exceptions have been recorded yet. "
            "Run the detection engine to scan your logistics data."
        )

    st.caption(
        "Exception detection uses deterministic Python rules "
        "and synthetic demonstration data. Resource reassignment "
        "requires human approval and is recorded in the audit log."
    )


# ==================================================
# 10. SCENARIO SIMULATOR
# ==================================================

elif page == "Scenario Simulator":

    st.markdown("### What-if Logistics Simulator")

    st.markdown(
        "Simulate operational disruptions, evaluate shipment "
        "risks and understand the potential impact before "
        "making real-world decisions."
    )

    st.info(
        "SIMULATION ENVIRONMENT — All scenarios are hypothetical. "
        "No operational database records are modified."
    )

    st.divider()

    # BASELINE

    scenario_summary = get_scenario_summary()

    st.markdown("### Operational Baseline")

    c1, c2, c3 = st.columns(3)

    c1.metric("Total Shipments", scenario_summary["total_shipments"])
    c2.metric("Active Shipments", scenario_summary["active_shipments"])
    c3.metric("Currently Delayed", scenario_summary["delayed_shipments"])

    st.divider()

    # LOAD SUPPLIER ORDERS

    with get_connection() as conn:

        supplier_orders = pd.read_sql_query(
            """
            SELECT
                so.supplier_order_id,
                s.supplier_name,
                m.material_name,
                so.ordered_quantity,
                so.received_quantity,
                m.unit,
                so.order_status
            FROM supplier_orders so
            JOIN suppliers s
                ON so.supplier_id = s.supplier_id
            JOIN materials m
                ON so.material_id = m.material_id
            ORDER BY so.supplier_order_id
            """,
            conn
        )

    supplier_labels = {
        row["supplier_order_id"]: (
            f'{row["supplier_order_id"]} — '
            f'{row["supplier_name"]} — '
            f'{row["material_name"]}'
        )
        for _, row in supplier_orders.iterrows()
    }

    # SIMULATION TYPE

    st.markdown("### Configure Your Scenario")

    simulation_mode = st.selectbox(
        "Select simulation type",
        [
            "Individual Shipment Delay",
            "Network-wide Delay",
            "Supplier Disruption",
            "Combined Supplier + Transport Disruption"
        ],
        key="simulation_mode"
    )

    # ----------------------------------------------
    # MODE 1: INDIVIDUAL SHIPMENT DELAY
    # ----------------------------------------------

    if simulation_mode == "Individual Shipment Delay":

        st.markdown("#### Individual Shipment Risk Analysis")

        active_shipments = get_active_shipments()

        if not active_shipments:

            st.warning("No active shipments are available.")

        else:

            shipment_options = {
                item["shipment_id"]: item
                for item in active_shipments
            }

            selected_shipment = st.selectbox(
                "Select shipment",
                options=list(shipment_options.keys()),
                format_func=lambda sid: (
                    f"{sid} — "
                    f"{shipment_options[sid]['destination']}"
                ),
                key="individual_shipment"
            )

            delay_days = st.number_input(
                "Simulated delay (days)",
                min_value=1,
                max_value=60,
                value=3,
                step=1,
                key="individual_delay"
            )

            if st.button(
                "Run Shipment Simulation",
                type="primary"
            ):

                simulation_result = simulate_shipment_delay(
                    selected_shipment,
                    int(delay_days)
                )

                st.session_state["scenario_result"] = {
                    "mode": simulation_mode,
                    "result": simulation_result
                }

    # ----------------------------------------------
    # MODE 2: NETWORK-WIDE DELAY
    # ----------------------------------------------

    elif simulation_mode == "Network-wide Delay":

        st.markdown("#### Network-wide Transport Risk Analysis")

        delay_days = st.number_input(
            "Common network delay (days)",
            min_value=1,
            max_value=60,
            value=3,
            step=1,
            key="network_delay"
        )

        st.write(
            "This scenario applies the same hypothetical "
            "delay to every active shipment."
        )

        if st.button(
            "Simulate Network Disruption",
            type="primary"
        ):

            simulation_result = simulate_network_delay(
                int(delay_days)
            )

            st.session_state["scenario_result"] = {
                "mode": simulation_mode,
                "result": simulation_result
            }

    # ----------------------------------------------
    # MODE 3: SUPPLIER DISRUPTION
    # ----------------------------------------------

    elif simulation_mode == "Supplier Disruption":

        st.markdown("#### Supplier Shortfall Analysis")

        if supplier_orders.empty:

            st.warning("No supplier orders are available.")

        else:

            supplier_options = supplier_orders[
                "supplier_order_id"
            ].tolist()

            selected_supplier_order = st.selectbox(
                "Select supplier order",
                options=supplier_options,
                format_func=lambda order_id: supplier_labels[order_id],
                key="supplier_disruption_order"
            )

            st.write(
                "The engine compares the expected supplier delivery "
                "with a disruption scenario in which the outstanding "
                "quantity is unavailable."
            )

            if st.button(
                "Simulate Supplier Disruption",
                type="primary"
            ):

                simulation_result = simulate_supplier_disruption(
                    selected_supplier_order
                )

                st.session_state["scenario_result"] = {
                    "mode": simulation_mode,
                    "result": simulation_result
                }

    # ----------------------------------------------
    # MODE 4: COMBINED DISRUPTION
    # ----------------------------------------------

    elif simulation_mode == "Combined Supplier + Transport Disruption":

        st.markdown("#### Combined Operational Risk Analysis")

        if supplier_orders.empty:

            st.warning("No supplier orders are available.")

        else:

            supplier_options = supplier_orders[
                "supplier_order_id"
            ].tolist()

            selected_supplier_order = st.selectbox(
                "Select supplier order",
                options=supplier_options,
                format_func=lambda order_id: supplier_labels[order_id],
                key="combined_supplier_order"
            )

            delay_days = st.number_input(
                "Additional network delay (days)",
                min_value=0,
                max_value=60,
                value=3,
                step=1,
                key="combined_delay"
            )

            st.write(
                "Evaluate the combined consequences of a supplier "
                "shortfall and a transport network delay."
            )

            if st.button(
                "Run Combined Disruption Simulation",
                type="primary"
            ):

                simulation_result = simulate_combined_disruption(
                    selected_supplier_order,
                    int(delay_days)
                )

                st.session_state["scenario_result"] = {
                    "mode": simulation_mode,
                    "result": simulation_result
                }

    # ==================================================
    # DISPLAY SIMULATION RESULTS
    # ==================================================

    saved_scenario = st.session_state.get("scenario_result")

    if (
        saved_scenario
        and saved_scenario["mode"] == simulation_mode
    ):

        result = saved_scenario["result"]

        st.divider()

        st.markdown("### Simulation Results")

        if not result.get("success"):

            st.error(
                result.get("message", "Simulation failed.")
            )

        else:

            st.success(
                result.get("message", "Simulation completed.")
            )

            # ------------------------------------------
            # INDIVIDUAL SHIPMENT RESULTS
            # ------------------------------------------

            if simulation_mode == "Individual Shipment Delay":

                shipment = result["shipment"]
                data = result["simulation"]

                st.markdown("#### Shipment Information")

                a, b, c = st.columns(3)

                a.metric("Shipment ID", shipment["shipment_id"])
                b.metric("Destination", shipment["destination"])
                c.metric("Priority", shipment["priority"])

                st.markdown("#### Projected Delivery Impact")

                a, b, c, d = st.columns(4)

                a.metric("Delay", f'{data["delay_days"]} days')
                b.metric("Original Delivery", data["original_delivery_date"])
                c.metric("Projected Delivery", data["simulated_delivery_date"])
                d.metric("Days Until Delivery", data["days_until_simulated_delivery"])

                if data["risk_level"] == "Critical":

                    st.error(
                        f'Risk Level: {data["risk_level"]} — '
                        f'{data["delivery_risk"]}'
                    )

                elif data["risk_level"] == "High":

                    st.warning(
                        f'Risk Level: {data["risk_level"]} — '
                        f'{data["delivery_risk"]}'
                    )

                else:

                    st.info(
                        f'Risk Level: {data["risk_level"]} — '
                        f'{data["delivery_risk"]}'
                    )

                st.write(
                    f'**Commitment Breached:** '
                    f'{"Yes" if data["commitment_breached"] else "No"}'
                )

                st.write(
                    f'**Already Past Due:** '
                    f'{"Yes" if data["was_already_past_due"] else "No"}'
                )

            # ------------------------------------------
            # NETWORK-WIDE RESULTS
            # ------------------------------------------

            elif simulation_mode == "Network-wide Delay":

                data = result["scenario"]

                st.markdown("#### Network Impact Summary")

                a, b, c, d = st.columns(4)

                a.metric("Affected Shipments", data["affected_shipments"])
                b.metric("High Priority", data["high_priority_shipments"])
                c.metric("Commitment Breaches", data["commitment_breaches"])
                d.metric("Already Past Due", data["already_past_due_shipments"])

                st.markdown("#### Shipment-level Impact")

                impact_df = pd.DataFrame(data["shipments"])

                st.dataframe(
                    impact_df,
                    use_container_width=True,
                    hide_index=True
                )

            # ------------------------------------------
            # SUPPLIER DISRUPTION RESULTS
            # ------------------------------------------

            elif simulation_mode == "Supplier Disruption":

                summary = result["summary"]

                st.markdown("#### Supplier Information")

                a, b, c = st.columns(3)

                a.metric("Supplier", result["supplier"]["supplier_name"])
                b.metric("Material", result["material"]["material_name"])
                c.metric("Supplier Order", result["supplier"]["supplier_order_id"])

                st.markdown("#### Material Impact Summary")

                a, b, c, d = st.columns(4)

                unit = result["material"]["unit"]

                a.metric(
                    "Supplier Shortfall",
                    f'{summary["supplier_shortfall"]:g} {unit}'
                )

                b.metric(
                    "Current Inventory",
                    f'{summary["current_inventory"]:g} {unit}'
                )

                c.metric(
                    "Incremental Shortage",
                    f'{summary["incremental_shortage"]:g} {unit}'
                )

                d.metric(
                    "Affected Shipments",
                    summary["affected_shipments"]
                )

                st.metric(
                    "Disruption Severity",
                    summary["severity"]
                )

                st.markdown("#### Shipment-level Material Allocation")

                impact_df = pd.DataFrame(
                    result["shipment_impacts"]
                )

                st.dataframe(
                    impact_df,
                    use_container_width=True,
                    hide_index=True
                )

                st.markdown("#### Operational Recommendations")

                for recommendation in result["recommendations"]:
                    st.write(f"• {recommendation}")

            # ------------------------------------------
            # COMBINED DISRUPTION RESULTS
            # ------------------------------------------

            elif simulation_mode == "Combined Supplier + Transport Disruption":

                summary = result["summary"]

                st.markdown("#### Combined Scenario")

                a, b, c = st.columns(3)

                a.metric(
                    "Supplier",
                    result["scenario"]["supplier_name"]
                )

                b.metric(
                    "Material",
                    result["scenario"]["material"]
                )

                c.metric(
                    "Network Delay",
                    f'{result["scenario"]["network_delay_days"]} days'
                )

                st.markdown("#### Combined Operational Impact")

                a, b, c, d = st.columns(4)

                a.metric(
                    "Supplier-Affected",
                    summary["supplier_affected_shipments"]
                )

                b.metric(
                    "Transport-Affected",
                    summary["transport_affected_shipments"]
                )

                c.metric(
                    "Affected by Both",
                    summary["shipments_affected_by_both"]
                )

                d.metric(
                    "Unique Affected",
                    summary["total_unique_affected_shipments"]
                )

                e, f, g = st.columns(3)

                e.metric(
                    "Material Shortage",
                    summary["incremental_material_shortage"]
                )

                f.metric(
                    "Delivery Breaches",
                    summary["projected_commitment_breaches"]
                )

                g.metric(
                    "Supplier Risk",
                    summary["supplier_disruption_severity"]
                )

                st.markdown("#### Combined Shipment Impact Register")

                impact_df = pd.DataFrame(
                    result["shipment_impacts"]
                )

                st.dataframe(
                    impact_df,
                    use_container_width=True,
                    hide_index=True
                )

                st.markdown("#### Operational Recommendations")

                for recommendation in result["recommendations"]:
                    st.write(f"• {recommendation}")

                st.caption(
                    "Combined impact identifies shipments affected by "
                    "supplier disruption, transport delay, or both."
                )

    st.divider()

    st.caption(
        "Scenario results are hypothetical calculations based on "
        "the current synthetic SQLite dataset. Simulations are read-only "
        "and do not modify shipment, supplier or inventory records."
    )

# ==================================================
# 11. DOCUMENT INTELLIGENCE
# ==================================================

elif page == "Document Intelligence":

    st.markdown("### Document Intelligence")

    st.markdown(
        "Extract structured information from supplier documents "
        "and verify invoice details against purchase orders."
    )

    st.divider()

    with get_connection() as conn:

        purchase_orders = pd.read_sql_query(
            """
            SELECT
                so.supplier_order_id,
                s.supplier_name,
                m.material_name,
                so.ordered_quantity,
                m.unit,
                so.order_status,
                so.received_quantity
            FROM supplier_orders so
            JOIN suppliers s
                ON so.supplier_id = s.supplier_id
            JOIN materials m
                ON so.material_id = m.material_id
            ORDER BY so.supplier_order_id
            """,
            conn
        )

    if purchase_orders.empty:

        st.warning(
            "No purchase orders are available in the database. "
            "Add supplier purchase-order records before reconciling invoices."
        )

    else:

        st.markdown("### 1. Upload a logistics document")

        uploaded_file = st.file_uploader(
            "Upload a text-based PDF invoice",
            type=["pdf"],
            help=(
                "Currently supports text-based PDFs. "
                "Scanned PDF OCR is not yet implemented."
            )
        )

        po_options = purchase_orders["supplier_order_id"].tolist()

        selected_po = st.selectbox(
            "Select the purchase order to verify against",
            options=po_options,
            format_func=lambda po_id: (
                f"{po_id} — "
                f"{purchase_orders.loc[purchase_orders['supplier_order_id'] == po_id, 'supplier_name'].iloc[0]} — "
                f"{purchase_orders.loc[purchase_orders['supplier_order_id'] == po_id, 'material_name'].iloc[0]}"
            ),
            key="document_purchase_order"
        )

        analyze_clicked = st.button(
            "Analyze Document & Reconcile",
            type="primary",
            disabled=uploaded_file is None
        )

        if analyze_clicked and uploaded_file is not None:

            temporary_path = None

            try:

                with tempfile.NamedTemporaryFile(
                    suffix=".pdf",
                    delete=False
                ) as temporary_file:

                    temporary_file.write(
                        uploaded_file.getvalue()
                    )

                    temporary_path = temporary_file.name

                with st.spinner(
                    "Gemini is extracting document information and "
                    "NAVIX is checking the purchase order..."
                ):

                    document_result = analyze_document(
                        temporary_path,
                        document_type="invoice"
                    )

                    if document_result.get("success"):
                        document_result["document_name"] = uploaded_file.name

                if not document_result.get("success"):

                    st.session_state["document_analysis"] = None
                    st.session_state["document_reconciliation"] = None

                    st.error(
                        "Document analysis failed: "
                        + document_result.get("message", "Unknown error")
                    )

                else:

                    extracted_data = document_result["extracted_data"]

                    reconciliation_result = (
                        reconcile_invoice_with_purchase_order(
                            extracted_data=extracted_data,
                            purchase_order_id=selected_po
                        )
                    )

                    st.session_state["document_analysis"] = document_result

                    st.session_state["document_reconciliation"] = (
                        reconciliation_result
                    )

                    st.session_state["document_selected_po"] = selected_po

            except Exception as error:

                st.error(
                    f"Unable to process this document: {error}"
                )

            finally:

                if temporary_path and Path(temporary_path).exists():
                    Path(temporary_path).unlink()

    # DISPLAY LATEST ANALYSIS

    document_result = st.session_state.get("document_analysis")

    reconciliation_result = st.session_state.get(
        "document_reconciliation"
    )

    if document_result:

        st.divider()

        st.markdown("### 2. Extracted Document Information")

        st.success(
            f"Document analyzed: "
            f"{document_result.get('document_name', 'Uploaded PDF')} "
            f"| Pages processed: {document_result.get('page_count', 0)}"
        )

        extracted_data = document_result.get("extracted_data", {})

        display_fields = [
            "document_type",
            "supplier_name",
            "document_number",
            "document_date",
            "due_date",
            "material_name",
            "quantity",
            "unit",
            "unit_price",
            "total_amount",
            "currency",
            "purchase_order_reference",
            "delivery_reference",
            "customer_name"
        ]

        extracted_rows = []

        for field in display_fields:

            value = extracted_data.get(field)

            if isinstance(value, list):
                value = ", ".join(map(str, value))

            elif value is None:
                value = "Not found"

            extracted_rows.append({
                "Extracted Field": field.replace("_", " ").title(),
                "Value": str(value)
            })

        st.dataframe(
            pd.DataFrame(extracted_rows),
            use_container_width=True,
            hide_index=True
        )

        missing_fields = extracted_data.get("missing_fields", [])

        if missing_fields:

            st.warning(
                "Important fields missing from the document: "
                + ", ".join(missing_fields)
            )

        else:

            st.success(
                "No required extraction fields were reported missing."
            )

        notes = extracted_data.get("notes", [])

        if notes:

            st.markdown("#### AI Extraction Notes")

            for note in notes:
                st.write(f"• {note}")

    if reconciliation_result:

        st.divider()

        st.markdown("### 3. Purchase Order Reconciliation")

        if not reconciliation_result.get("success"):

            st.error(
                reconciliation_result.get(
                    "message",
                    "Reconciliation failed."
                )
            )

        else:

            summary = reconciliation_result["summary"]

            overall_status = summary["overall_status"]

            if overall_status == "Verified":

                st.success(
                    "Invoice verified against the selected purchase order."
                )

            elif overall_status == "Discrepancy Detected":

                st.error(
                    "Discrepancy detected. Review the mismatched fields "
                    "before approval."
                )

            else:

                st.warning(
                    "Verification is incomplete. "
                    "Some invoice fields are missing."
                )

            metric1, metric2, metric3, metric4 = st.columns(4)

            metric1.metric("Checks", summary["total_checks"])
            metric2.metric("Matched", summary["matched_fields"])
            metric3.metric("Mismatched", summary["mismatched_fields"])
            metric4.metric("Missing", summary["missing_fields"])

            st.markdown("#### Field-by-field comparison")

            comparison_df = pd.DataFrame(
                reconciliation_result["comparisons"]
            ).rename(
                columns={
                    "field": "Field",
                    "invoice_value": "Invoice Value",
                    "purchase_order_value": "Purchase Order Value",
                    "status": "Verification Result"
                }
            )

            st.dataframe(
                comparison_df,
                use_container_width=True,
                hide_index=True
            )

            po_details = reconciliation_result["purchase_order"]

            st.markdown("#### Purchase Order Details")

            po_col1, po_col2, po_col3 = st.columns(3)

            po_col1.metric(
                "Purchase Order",
                po_details["purchase_order_id"]
            )

            po_col2.metric(
                "Ordered Quantity",
                f'{po_details["ordered_quantity"]:g} {po_details["unit"]}'
            )

            po_col3.metric(
                "Already Received",
                f'{po_details["received_quantity"]:g} {po_details["unit"]}'
            )

            st.caption(
                "This verification compares the invoice supplier, material, "
                "ordered quantity and purchase-order reference with the selected "
                "database purchase order. It is a read-only check; it does not "
                "approve invoices or modify supplier-order records."
            )


# ==================================================
# 12. LEGACY DATA BRIDGE
# ==================================================

elif page == "Legacy Data Bridge":

    st.markdown("### NAVIX Data Bridge")

    st.caption(
        "Import, validate and connect legacy logistics records "
        "with the NAVIX operational database."
    )

    st.info(
        "DEMO ENVIRONMENT — Imports are applied to the local "
        "SQLite demonstration database after confirmation."
    )

    st.divider()

    st.markdown("### Upload Operational Data")

    uploaded_file = st.file_uploader(
        "Upload a CSV or Excel file",
        type=["csv", "xlsx"],
        key="bridge_file_uploader"
    )

    table_name = st.selectbox(
        "Select destination database table",
        [
            "shipments",
            "trucks",
            "drivers",
            "suppliers",
            "supplier_orders",
            "inventory"
        ],
        key="bridge_target_table"
    )

    if uploaded_file is not None:

        try:

            if uploaded_file.name.lower().endswith(".csv"):
                uploaded_df = pd.read_csv(uploaded_file)
            else:
                uploaded_df = pd.read_excel(uploaded_file)

            st.success("File uploaded successfully.")

            st.markdown("### Source Data Preview")

            st.write(
                f"Rows detected: **{len(uploaded_df)}**"
            )

            st.dataframe(
                uploaded_df.head(10),
                use_container_width=True
            )

            validated_df, issues = prepare_import(
                uploaded_df,
                table_name
            )

            st.divider()

            st.markdown("### Import Validation Results")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Uploaded Records",
                len(uploaded_df)
            )

            col2.metric(
                "Valid Records",
                len(validated_df)
            )

            col3.metric(
                "Validation Issues",
                len(issues)
            )

            if not validated_df.empty:

                st.success(
                    f"{len(validated_df)} records are ready for import."
                )

                st.markdown("### Validated Data Preview")

                st.dataframe(
                    validated_df,
                    use_container_width=True
                )

            else:

                st.warning(
                    "No valid records are available for import."
                )

            if issues:

                with st.expander(
                    f"View validation issues ({len(issues)})"
                ):

                    for issue in issues:
                        st.warning(issue)

            st.divider()

            if not validated_df.empty:

                confirm_import = st.checkbox(
                    "I have reviewed the records and confirm "
                    "that I want to import them into the database.",
                    key="bridge_confirm_import"
                )

                if st.button(
                    "Import Validated Records",
                    type="primary",
                    disabled=not confirm_import,
                    key="bridge_import_button"
                ):

                    try:

                        imported_count = import_records(
                            table_name,
                            validated_df
                        )

                        st.success(
                            f"Successfully imported "
                            f"{imported_count} records into "
                            f"{table_name}."
                        )

                        try:

                            with get_connection() as conn:

                                conn.execute(
                                    """
                                    INSERT INTO audit_logs
                                    (action, entity_type, entity_id,
                                     details, performed_at)
                                    VALUES (?, ?, ?, ?, ?)
                                    """,
                                    (
                                        "DATA_IMPORT",
                                        "DATABASE_TABLE",
                                        table_name,
                                        f"Imported {imported_count} "
                                        f"records through NAVIX Data Bridge.",
                                        datetime.now().isoformat()
                                    )
                                )

                                conn.commit()

                        except Exception as audit_error:

                            st.warning(
                                "Import completed, but audit logging "
                                f"could not be completed: {audit_error}"
                            )

                        st.info(
                            "The database has been updated. "
                            "Refresh the relevant operational page "
                            "to view the imported records."
                        )

                    except Exception as import_error:

                        st.error(
                            f"Import failed: {import_error}"
                        )

        except Exception as file_error:

            st.error(
                f"Unable to process the uploaded file: {file_error}"
            )

    else:

        st.info(
            "Upload a CSV or Excel file to begin the "
            "data validation and import process."
        )


# ==================================================
# 13. LOGISTICS COPILOT
# ==================================================

elif page == "Logistics Copilot":

    st.markdown("### NAVIX Logistics Copilot")

    st.caption(
        "AI-powered operational intelligence grounded "
        "in your logistics database."
    )

    st.info(
        "DEMO ENVIRONMENT — Answers use the current synthetic "
        "operational records stored in the SQLite database."
    )

    st.divider()

    st.markdown("### Ask Your Logistics Copilot")

    st.markdown(
        "Ask questions about shipments, fleet availability, "
        "suppliers, inventory and operational exceptions."
    )

    try:

        context = get_operational_context()

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Shipments",
            len(context["shipments"])
        )

        col2.metric(
            "Fleet Records",
            len(context["fleet"])
        )

        col3.metric(
            "Operational Exceptions",
            len(context["exceptions"])
        )

    except Exception as error:

        st.error(f"Unable to retrieve database context: {error}")
        context = None

    st.divider()

    st.markdown("### Suggested Questions")

    suggestions = [
        "Which shipments are currently delayed?",
        "How many trucks are available?",
        "What are our critical operational exceptions?",
        "Which suppliers have outstanding quantities?"
    ]

    for index, suggestion in enumerate(suggestions):

        if st.button(
            suggestion,
            key=f"copilot_{index}"
        ):

            st.session_state["copilot_input"] = suggestion

    question = st.text_area(
        "Enter your operational question",
        placeholder="Example: Which shipments need immediate attention?",
        height=100,
        key="copilot_input"
    )

    if st.button(
        "Ask Logistics Copilot",
        type="primary",
        key="ask_copilot_button"
    ):

        if not question.strip():

            st.warning("Please enter a question first.")

        else:

            with st.spinner(
                "Analyzing operational records with Gemini..."
            ):

                answer = ask_logistics_copilot(question)

                st.session_state["copilot_answer"] = answer
                st.session_state["copilot_last_question"] = question

    if st.session_state.get("copilot_answer"):

        st.divider()

        st.markdown("### Copilot Response")

        if st.session_state.get("copilot_last_question"):

            st.caption(
                "Question: "
                + st.session_state["copilot_last_question"]
            )

        st.markdown(
            st.session_state["copilot_answer"]
        )

        st.caption(
            "AI-generated response based on the operational "
            "database context available at query time."
        )

        if st.button(
            "Clear Response",
            key="clear_copilot_response"
        ):

            st.session_state.pop("copilot_answer", None)
            st.session_state.pop("copilot_last_question", None)

            st.rerun()


# ==================================================
# 14. ANALYTICS & REPORTS
# ==================================================

elif page == "Analytics & Reports":

    st.markdown("### Logistics Analytics & Reports")

    st.markdown(
        "Analyze shipment performance, fleet utilization, "
        "operational exceptions and supplier reliability."
    )

    st.caption(
        "DEMO ENVIRONMENT — Analytics are calculated "
        "from synthetic demonstration records."
    )

    st.divider()

    # --------------------------------------------------
    # LOAD DATABASE DATA
    # --------------------------------------------------

    with get_connection() as conn:

        shipments_df = pd.read_sql_query(
            "SELECT * FROM shipments", conn
        )

        trucks_df = pd.read_sql_query(
            "SELECT * FROM trucks", conn
        )

        drivers_df = pd.read_sql_query(
            "SELECT * FROM drivers", conn
        )

        exceptions_df = pd.read_sql_query(
            "SELECT * FROM exceptions", conn
        )

        suppliers_df = pd.read_sql_query(
            "SELECT * FROM suppliers", conn
        )

        supplier_orders_df = pd.read_sql_query(
            """
            SELECT
                so.*,
                s.supplier_name,
                m.material_name
            FROM supplier_orders so
            LEFT JOIN suppliers s
                ON so.supplier_id = s.supplier_id
            LEFT JOIN materials m
                ON so.material_id = m.material_id
            """,
            conn
        )

        fuel_df = pd.read_sql_query(
            "SELECT * FROM fuel_logs", conn
        )

        trips_df = pd.read_sql_query(
            "SELECT * FROM trips", conn
        )

        inventory_df = pd.read_sql_query(
            "SELECT * FROM inventory", conn
        )

    # --------------------------------------------------
    # OVERALL OPERATIONAL METRICS
    # --------------------------------------------------

    total_shipments = len(shipments_df)
    total_trucks = len(trucks_df)
    total_drivers = len(drivers_df)

    delivered_shipments = len(
        shipments_df[
            shipments_df["shipment_status"].str.lower()
            == "delivered"
        ]
    ) if total_shipments else 0

    active_shipments = len(
        shipments_df[
            shipments_df["shipment_status"].str.lower()
            .isin(["in transit", "pending", "delayed"])
        ]
    ) if total_shipments else 0

    open_exceptions = len(
        exceptions_df[
            exceptions_df["resolution_status"].str.lower()
            == "open"
        ]
    ) if not exceptions_df.empty else 0

    fleet_available = len(
        trucks_df[
            trucks_df["status"].str.lower() == "available"
        ]
    ) if total_trucks else 0

    delivery_rate = (
        delivered_shipments / total_shipments * 100
        if total_shipments else 0
    )

    # --------------------------------------------------
    # EXECUTIVE OVERVIEW
    # --------------------------------------------------

    st.markdown("### Executive Operational Overview")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Shipments", total_shipments)
    c2.metric("Delivered Shipments", delivered_shipments)
    c3.metric("Delivery Rate", f"{delivery_rate:.1f}%")
    c4.metric("Open Exceptions", open_exceptions)

    c5, c6, c7, c8 = st.columns(4)

    c5.metric("Total Fleet", total_trucks)
    c6.metric("Available Trucks", fleet_available)
    c7.metric("Total Drivers", total_drivers)
    c8.metric("Active Shipments", active_shipments)

    st.divider()

    # --------------------------------------------------
    # SHIPMENT PERFORMANCE
    # --------------------------------------------------

    st.markdown("### Shipment Performance Analytics")

    if not shipments_df.empty:

        shipment_status = (
            shipments_df["shipment_status"]
            .value_counts()
            .reset_index()
        )

        shipment_status.columns = [
            "Shipment Status", "Count"
        ]

        col1, col2 = st.columns(2)

        with col1:

            fig = px.pie(
                shipment_status,
                names="Shipment Status",
                values="Count",
                hole=0.48,
                title="Shipment Status Distribution",
                color_discrete_sequence=[
                    "#36BFAE",
                    "#D9A85F",
                    "#E27D68",
                    "#8BD5C6",
                    "#31566D"
                ]
            )

            fig.update_layout(
                paper_bgcolor="#132638",
                plot_bgcolor="#132638",
                font_color="#EDF3F5",
                legend_title_text=""
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        with col2:

            priority_data = (
                shipments_df["priority"]
                .value_counts()
                .reset_index()
            )

            priority_data.columns = [
                "Priority", "Count"
            ]

            fig = px.bar(
                priority_data,
                x="Priority",
                y="Count",
                color="Priority",
                title="Shipment Priority Distribution",
                text="Count",
                color_discrete_sequence=[
                    "#36BFAE",
                    "#D9A85F",
                    "#E27D68"
                ]
            )

            fig.update_layout(
                paper_bgcolor="#132638",
                plot_bgcolor="#132638",
                font_color="#EDF3F5"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        destination_data = (
            shipments_df.groupby("destination")
            .size()
            .reset_index(name="Shipment Count")
            .sort_values(
                "Shipment Count",
                ascending=False
            )
        )

        fig = px.bar(
            destination_data,
            x="destination",
            y="Shipment Count",
            title="Shipment Volume by Destination",
            text="Shipment Count",
            color_discrete_sequence=["#36BFAE"]
        )

        fig.update_layout(
            paper_bgcolor="#132638",
            plot_bgcolor="#132638",
            font_color="#EDF3F5"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:

        st.info("No shipment records available.")

    st.divider()

    # --------------------------------------------------
    # FLEET ANALYTICS
    # --------------------------------------------------

    st.markdown("### Fleet & Resource Analytics")

    col1, col2 = st.columns(2)

    if not trucks_df.empty:

        with col1:

            fleet_status = (
                trucks_df["status"]
                .value_counts()
                .reset_index()
            )

            fleet_status.columns = [
                "Fleet Status", "Count"
            ]

            fig = px.pie(
                fleet_status,
                names="Fleet Status",
                values="Count",
                hole=0.48,
                title="Fleet Availability Distribution",
                color_discrete_sequence=[
                    "#36BFAE",
                    "#D9A85F",
                    "#E27D68",
                    "#31566D"
                ]
            )

            fig.update_layout(
                paper_bgcolor="#132638",
                plot_bgcolor="#132638",
                font_color="#EDF3F5",
                legend_title_text=""
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        with col2:

            truck_types = (
                trucks_df["truck_type"]
                .value_counts()
                .reset_index()
            )

            truck_types.columns = [
                "Truck Type", "Count"
            ]

            fig = px.bar(
                truck_types,
                x="Truck Type",
                y="Count",
                title="Fleet Composition by Vehicle Type",
                text="Count",
                color_discrete_sequence=["#36BFAE"]
            )

            fig.update_layout(
                paper_bgcolor="#132638",
                plot_bgcolor="#132638",
                font_color="#EDF3F5"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    if not drivers_df.empty:

        driver_status = (
            drivers_df["availability"]
            .value_counts()
            .reset_index()
        )

        driver_status.columns = [
            "Driver Availability", "Count"
        ]

        fig = px.bar(
            driver_status,
            x="Driver Availability",
            y="Count",
            title="Driver Availability Analysis",
            text="Count",
            color_discrete_sequence=["#8BD5C6"]
        )

        fig.update_layout(
            paper_bgcolor="#132638",
            plot_bgcolor="#132638",
            font_color="#EDF3F5"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    st.divider()

    # --------------------------------------------------
    # EXCEPTION ANALYTICS
    # --------------------------------------------------

    st.markdown("### Operational Risk & Exception Analytics")

    if not exceptions_df.empty:

        col1, col2 = st.columns(2)

        with col1:

            severity_data = (
                exceptions_df["severity"]
                .value_counts()
                .reset_index()
            )

            severity_data.columns = [
                "Severity", "Count"
            ]

            fig = px.pie(
                severity_data,
                names="Severity",
                values="Count",
                hole=0.48,
                title="Exception Severity Distribution",
                color_discrete_sequence=[
                    "#E27D68",
                    "#D9A85F",
                    "#36BFAE",
                    "#31566D"
                ]
            )

            fig.update_layout(
                paper_bgcolor="#132638",
                plot_bgcolor="#132638",
                font_color="#EDF3F5",
                legend_title_text=""
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        with col2:

            exception_types = (
                exceptions_df["exception_type"]
                .value_counts()
                .reset_index()
            )

            exception_types.columns = [
                "Exception Type", "Count"
            ]

            fig = px.bar(
                exception_types,
                x="Exception Type",
                y="Count",
                title="Exception Categories",
                text="Count",
                color_discrete_sequence=["#D9A85F"]
            )

            fig.update_layout(
                paper_bgcolor="#132638",
                plot_bgcolor="#132638",
                font_color="#EDF3F5"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        resolution_data = (
            exceptions_df["resolution_status"]
            .value_counts()
            .reset_index()
        )

        resolution_data.columns = [
            "Resolution Status", "Count"
        ]

        fig = px.bar(
            resolution_data,
            x="Resolution Status",
            y="Count",
            title="Exception Resolution Status",
            text="Count",
            color_discrete_sequence=["#36BFAE"]
        )

        fig.update_layout(
            paper_bgcolor="#132638",
            plot_bgcolor="#132638",
            font_color="#EDF3F5"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:

        st.info("No exception records available.")

    st.divider()

    # --------------------------------------------------
    # SUPPLIER ANALYTICS
    # --------------------------------------------------

    st.markdown("### Supplier Performance Analytics")

    if not supplier_orders_df.empty:

        supplier_summary = (
            supplier_orders_df.groupby(
                "supplier_name",
                dropna=False
            )
            .agg(
                Ordered_Quantity=(
                    "ordered_quantity", "sum"
                ),
                Received_Quantity=(
                    "received_quantity", "sum"
                ),
                Total_Orders=(
                    "supplier_order_id", "count"
                )
            )
            .reset_index()
        )

        supplier_summary["Pending Quantity"] = (
            supplier_summary["Ordered_Quantity"]
            - supplier_summary["Received_Quantity"]
        ).clip(lower=0)

        supplier_summary["Fulfilment Rate (%)"] = (
            supplier_summary["Received_Quantity"]
            .div(
                supplier_summary["Ordered_Quantity"]
                .replace(0, float("nan"))
            )
            .mul(100)
            .fillna(0)
            .round(1)
        )

        fig = px.bar(
            supplier_summary,
            x="supplier_name",
            y="Fulfilment Rate (%)",
            title="Supplier Order Fulfilment Rate",
            text="Fulfilment Rate (%)",
            color_discrete_sequence=["#36BFAE"]
        )

        fig.update_layout(
            paper_bgcolor="#132638",
            plot_bgcolor="#132638",
            font_color="#EDF3F5"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.dataframe(
            supplier_summary,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No supplier order records available.")

    st.divider()

    # --------------------------------------------------
    # FUEL & TRANSPORT ANALYTICS
    # --------------------------------------------------

    st.markdown("### Transportation & Fuel Analytics")

    col1, col2, col3 = st.columns(3)

    total_distance = (
        trips_df["distance_km"].fillna(0).sum()
        if not trips_df.empty else 0
    )

    total_fuel = (
        fuel_df["fuel_litres"].fillna(0).sum()
        if not fuel_df.empty else 0
    )

    total_fuel_cost = (
        fuel_df["fuel_cost"].fillna(0).sum()
        if not fuel_df.empty else 0
    )

    col1.metric(
        "Recorded Trip Distance",
        f"{total_distance:,.1f} km"
    )

    col2.metric(
        "Fuel Consumption",
        f"{total_fuel:,.1f} L"
    )

    col3.metric(
        "Recorded Fuel Cost",
        f"₹{total_fuel_cost:,.2f}"
    )

    if not fuel_df.empty:

        fuel_by_truck = (
            fuel_df.groupby("truck_id")
            .agg(
                Fuel_Litres=("fuel_litres", "sum"),
                Fuel_Cost=("fuel_cost", "sum")
            )
            .reset_index()
        )

        fig = px.bar(
            fuel_by_truck,
            x="truck_id",
            y="Fuel_Litres",
            title="Fuel Consumption by Truck",
            text="Fuel_Litres",
            color_discrete_sequence=["#D9A85F"]
        )

        fig.update_layout(
            paper_bgcolor="#132638",
            plot_bgcolor="#132638",
            font_color="#EDF3F5"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:

        st.info("No fuel consumption records available.")

    st.divider()

    # --------------------------------------------------
    # INVENTORY ANALYTICS
    # --------------------------------------------------

    st.markdown("### Inventory Overview")

    if not inventory_df.empty:

        inventory_summary = (
            inventory_df.groupby("warehouse_location")
            ["quantity_on_hand"]
            .sum()
            .reset_index()
        )

        inventory_summary.columns = [
            "Warehouse Location", "Total Inventory"
        ]

        fig = px.bar(
            inventory_summary,
            x="Warehouse Location",
            y="Total Inventory",
            title="Inventory Distribution by Warehouse",
            text="Total Inventory",
            color_discrete_sequence=["#8BD5C6"]
        )

        fig.update_layout(
            paper_bgcolor="#132638",
            plot_bgcolor="#132638",
            font_color="#EDF3F5"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.dataframe(
            inventory_summary,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No inventory records available.")

    st.divider()

    # --------------------------------------------------
    # REPORT EXPORT CENTRE
    # --------------------------------------------------

    st.markdown("### Operational Report Export Centre")

    report_options = {
        "Shipment Records": shipments_df,
        "Fleet Records": trucks_df,
        "Driver Records": drivers_df,
        "Exception Records": exceptions_df,
        "Supplier Orders": supplier_orders_df,
        "Fuel Records": fuel_df,
        "Trip Records": trips_df,
        "Inventory Records": inventory_df
    }

    selected_report = st.selectbox(
        "Select Report",
        list(report_options.keys()),
        key="analytics_report_selection"
    )

    selected_report_df = report_options[selected_report]

    if not selected_report_df.empty:

        st.caption(
            f"{len(selected_report_df)} records available."
        )

        csv_data = selected_report_df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            "Download Selected Report (CSV)",
            data=csv_data,
            file_name=(
                selected_report.lower()
                .replace(" ", "_")
                + ".csv"
            ),
            mime="text/csv",
            type="primary"
        )

    else:

        st.info("No records available for this report.")

    st.caption(
        "Analytics are calculated from the current synthetic "
        "SQLite demonstration dataset. They are descriptive "
        "operational indicators, not independently verified "
        "real-world performance measurements."
    )


# ==================================================
# 15. AUDIT CENTRE
# ==================================================

elif page == "Audit Centre":

    st.markdown("### Enterprise Audit Centre")

    st.markdown(
        "Maintain a transparent record of operational "
        "events, exception detection and human-approved "
        "resolution decisions."
    )

    st.divider()

    # Fetch audit records

    with get_connection() as conn:

        audit_df = pd.read_sql_query(
            """
            SELECT
                audit_id,
                action,
                entity_type,
                entity_id,
                details,
                performed_at
            FROM audit_logs
            ORDER BY audit_id DESC
            """,
            conn
        )

    if not audit_df.empty:

        # Summary metrics

        total_events = len(audit_df)

        detected = len(
            audit_df[
                audit_df["action"] == "EXCEPTION_DETECTED"
            ]
        )

        approved = len(
            audit_df[
                audit_df["action"] == "RESOLUTION_APPROVED"
            ]
        )

        rejected = len(
            audit_df[
                audit_df["action"] == "RESOLUTION_REJECTED"
            ]
        )

        st.markdown("### Audit Overview")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total Events", total_events)
        col2.metric("Exceptions Detected", detected)
        col3.metric("Approved Actions", approved)
        col4.metric("Rejected Actions", rejected)

        st.divider()

        # Filters

        st.markdown("### Audit Event Explorer")

        filter_col1, filter_col2, filter_col3 = st.columns(3)

        with filter_col1:

            action_options = ["All"] + sorted(
                audit_df["action"].dropna().unique().tolist()
            )

            selected_action = st.selectbox(
                "Action Type",
                action_options,
                key="audit_action_filter"
            )

        with filter_col2:

            entity_options = ["All"] + sorted(
                audit_df["entity_type"].dropna().unique().tolist()
            )

            selected_entity = st.selectbox(
                "Entity Type",
                entity_options,
                key="audit_entity_filter"
            )

        with filter_col3:

            search_id = st.text_input(
                "Search Entity ID",
                placeholder="Example: SHP002",
                key="audit_entity_search"
            )

        filtered_df = audit_df.copy()

        if selected_action != "All":

            filtered_df = filtered_df[
                filtered_df["action"] == selected_action
            ]

        if selected_entity != "All":

            filtered_df = filtered_df[
                filtered_df["entity_type"] == selected_entity
            ]

        if search_id.strip():

            filtered_df = filtered_df[
                filtered_df["entity_id"].astype(str).str.contains(
                    search_id.strip(),
                    case=False,
                    na=False
                )
            ]

        st.caption(
            f"Displaying {len(filtered_df)} of "
            f"{total_events} audit events."
        )

        display_df = filtered_df.rename(
            columns={
                "audit_id": "Audit ID",
                "action": "Action",
                "entity_type": "Entity Type",
                "entity_id": "Entity ID",
                "details": "Event Details",
                "performed_at": "Timestamp"
            }
        )

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )

        # Event details

        st.markdown("### Audit Event Details")

        if not filtered_df.empty:

            selected_audit_id = st.selectbox(
                "Select an audit event",
                filtered_df["audit_id"].tolist(),
                format_func=lambda x: (
                    f"Audit #{x} | "
                    f"{filtered_df.loc[filtered_df['audit_id'] == x, 'action'].iloc[0]} | "
                    f"{filtered_df.loc[filtered_df['audit_id'] == x, 'entity_id'].iloc[0]}"
                ),
                key="selected_audit_event"
            )

            selected_record = filtered_df[
                filtered_df["audit_id"] == selected_audit_id
            ].iloc[0]

            with st.container(border=True):

                st.write(
                    f"**Action:** {selected_record['action']}"
                )

                st.write(
                    f"**Entity:** {selected_record['entity_type']} "
                    f"— {selected_record['entity_id']}"
                )

                st.write(
                    f"**Timestamp:** {selected_record['performed_at']}"
                )

                st.write("**Event Details:**")

                st.write(selected_record["details"])

        else:

            st.info("No audit events match the selected filters.")

        # CSV export

        st.divider()

        st.markdown("### Export Audit Records")

        csv_data = filtered_df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            label="Download Audit Report (CSV)",
            data=csv_data,
            file_name="navix_audit_report.csv",
            mime="text/csv",
            type="primary"
        )

    else:

        st.info(
            "No audit events are currently available. "
            "Run an operational scan or perform a resolution action "
            "to generate audit records."
        )

    st.divider()

    st.caption(
        "Audit records are retrieved from the application's "
        "SQLite database. They represent synthetic demonstration "
        "events and provide an operational accountability trail."
    )


# ==================================================
# 16. NAVIX FOOTER
# ==================================================

st.divider()

st.caption(
    f"NAVIX | EastCoast Freight & Transport | "
    f"Smarter Logistics. Stronger Supply Chains. | "
    f"Demonstration Prototype | "
    f"{datetime.now().strftime('%d %b %Y')}"
)
