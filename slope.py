"""
Streamlit app for interactive 2-D slope-stability analysis using **pySlope**
(Bishop’s method) – minimal version that plots *only* the critical failure
surface.
"""

from typing import Dict, List

import streamlit as st

try:
    from pyslope import LineLoad, Material, Slope, Udl
except ModuleNotFoundError as exc:
    st.error(
        "pySlope is not installed. Install it with `pip install pyslope` and then "
        "restart the app."
    )
    raise exc

# =============================================================================
# SIDEBAR – all user inputs
# =============================================================================

st.sidebar.header("Slope geometry")
height = st.sidebar.number_input(
    "Height (m)",
    min_value=0.1,
    value=3.0,
    step=0.1,
    key="geom_height",
)
length = st.sidebar.number_input(
    "Slope length (m)",
    min_value=0.1,
    value=5.0,
    step=0.1,
    key="geom_length",
)

st.sidebar.markdown("---")

# -----------------------------------------------------------------------------
# Materials – layered strata
# -----------------------------------------------------------------------------
materials: List[Dict] = []
with st.sidebar.expander("Materials", expanded=True):
    n_mat = st.sidebar.number_input(
        "Number of strata",
        min_value=1,
        max_value=10,
        value=1,
        key="mat_n",
    )

    for i in range(int(n_mat)):
        st.sidebar.subheader(f"Material {i+1}")

        unit_weight = st.sidebar.number_input(
            f"Unit weight γ (kN/m³) – layer {i+1}",
            min_value=0.0,
            value=20.0,
            step=0.1,
            key=f"mat_gamma_{i}",
        )
        phi = st.sidebar.number_input(
            f"Friction angle φ (°) – layer {i+1}",
            min_value=0.0,
            value=30.0,
            step=0.1,
            key=f"mat_phi_{i}",
        )
        cohesion = st.sidebar.number_input(
            f"Cohesion c (kPa) – layer {i+1}",
            min_value=0.0,
            value=2.0,
            step=0.1,
            key=f"mat_c_{i}",
        )
        depth_bottom = st.sidebar.number_input(
            f"Depth to bottom (m) – layer {i+1}",
            min_value=0.0,
            value=float(i + 1),
            step=0.1,
            key=f"mat_depth_{i}",
        )

        materials.append(
            {
                "unit_weight": unit_weight,
                "phi": phi,
                "cohesion": cohesion,
                "depth_bottom": depth_bottom,
            }
        )

st.sidebar.markdown("---")

# -----------------------------------------------------------------------------
# Loads – uniform and line loads
# -----------------------------------------------------------------------------
udls: List[Dict] = []
lls: List[Dict] = []

with st.sidebar.expander("Uniform distributed loads (UDL)", expanded=False):
    n_udl = st.sidebar.number_input(
        "Number of UDLs",
        min_value=0,
        max_value=10,
        value=0,
        key="udl_n",
    )

    for i in range(int(n_udl)):
        st.sidebar.subheader(f"UDL {i+1}")

        mag = st.sidebar.number_input(
            f"Magnitude q (kPa) – UDL {i+1}",
            value=50.0,
            step=1.0,
            key=f"udl_mag_{i}",
        )
        offset = st.sidebar.number_input(
            f"Offset from crest (m) – UDL {i+1}",
            value=0.0,
            step=0.1,
            key=f"udl_offset_{i}",
        )
        length_udl = st.sidebar.number_input(
            f"Length along crest (m) – UDL {i+1} (0 for ∞)",
            value=0.0,
            step=0.1,
            key=f"udl_len_{i}",
        )

        length_udl = None if length_udl == 0 else length_udl
        udls.append({"magnitude": mag, "offset": offset, "length": length_udl})

with st.sidebar.expander("Line loads (kN/m)", expanded=False):
    n_ll = st.sidebar.number_input(
        "Number of line loads",
        min_value=0,
        max_value=10,
        value=0,
        key="ll_n",
    )

    for i in range(int(n_ll)):
        st.sidebar.subheader(f"Line load {i+1}")

        mag = st.sidebar.number_input(
            f"Magnitude P (kN/m) – line load {i+1}",
            value=10.0,
            step=0.5,
            key=f"ll_mag_{i}",
        )
        offset = st.sidebar.number_input(
            f"Offset from crest (m) – line load {i+1}",
            value=0.0,
            step=0.1,
            key=f"ll_offset_{i}",
        )

        lls.append({"magnitude": mag, "offset": offset})

st.sidebar.markdown("---")

# -----------------------------------------------------------------------------
# Water table
# -----------------------------------------------------------------------------
water_table = st.sidebar.number_input(
    "Water table depth from crest (m) – 0 for none",
    value=0.0,
    step=0.1,
    key="water_table",
)
water_table = None if water_table == 0 else water_table

st.sidebar.markdown("---")

# -----------------------------------------------------------------------------
# Analysis settings
# -----------------------------------------------------------------------------
st.sidebar.header("Analysis settings")
slices = st.sidebar.number_input(
    "Number of slices",
    min_value=4,
    value=50,
    key="opt_slices",
)
iterations = st.sidebar.number_input(
    "Iterations",
    min_value=100,
    value=2000,
    step=100,
    key="opt_iterations",
)
analysis_type = st.sidebar.selectbox(
    "Analysis type",
    ["Static", "Dynamic"],
    key="opt_analysis_type",
)

critical_fos = None
if analysis_type == "Dynamic":
    critical_fos = st.sidebar.number_input(
        "Target FOS (dynamic)",
        min_value=0.5,
        value=1.4,
        step=0.05,
        key="opt_critical_fos",
    )

# -----------------------------------------------------------------------------
# Run-analysis button – BOTTOM of the sidebar
# -----------------------------------------------------------------------------
st.sidebar.markdown("---")
run_analysis = st.sidebar.button("Run analysis", type="primary", key="run_btn")

# =============================================================================
# MAIN PAGE
# =============================================================================

st.title("🛠️ pySlope – Streamlit GUI (critical plane only)")

st.markdown(
    "Fill in the sidebar, then hit **Run analysis** to compute the critical Factor "
    "of Safety and display the governing failure surface."
)


def build_slope() -> Slope:
    """Return configured *pySlope* `Slope` from current sidebar inputs."""
    slope = Slope(height=height, length=length)

    mats = [
        Material(
            unit_weight=m["unit_weight"],
            friction_angle=m["phi"],
            cohesion=m["cohesion"],
            depth_to_bottom=m["depth_bottom"],
        )
        for m in materials
    ]
    slope.set_materials(*mats)

    # Only call these if the user actually added loads
    if udls:
        slope.set_udls(*[Udl(**u) for u in udls])
    if lls:
        slope.set_lls(*[LineLoad(**p) for p in lls])

    if water_table is not None:
        slope.set_water_table(water_table)

    slope.update_analysis_options(slices=int(slices), iterations=int(iterations))
    return slope


if run_analysis:
    with st.status("Running analysis…", expanded=False):
        model = build_slope()
        if analysis_type == "Static":
            model.analyse_slope()
        else:
            model.analyse_dynamic(critical_fos=critical_fos)

    st.success("Analysis complete!")

    fos_val = model.get_min_FOS()
    st.subheader(f"Critical Factor of Safety: **{fos_val:.3f}**")

    fig = model.plot_critical(material_table=True, legend=False)
    st.plotly_chart(fig, use_container_width=True)
        
    fig2 = model.plot_all_planes(max_fos=3)
    st.plotly_chart(fig2, use_container_width=True)

st.markdown(
    "---\nMade with [pySlope](https://pypi.org/project/pyslope/) and Streamlit."
)
