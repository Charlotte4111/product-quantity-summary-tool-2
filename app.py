import io
from typing import Optional

import pandas as pd
import streamlit as st


st.set_page_config(
    page_title="Product Quantity Summary Tool",
    page_icon="📦",
    layout="wide",
)


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Clean column names."""
    df = df.copy()
    df.columns = [str(col).strip() for col in df.columns]
    return df


def find_column(df: pd.DataFrame, candidates: list[str]) -> Optional[str]:
    """Automatically find matching columns from common column aliases."""
    lower_to_original = {str(col).strip().lower(): col for col in df.columns}

    for candidate in candidates:
        key = candidate.strip().lower()
        if key in lower_to_original:
            return lower_to_original[key]

    return None


def clean_text_series(series: pd.Series) -> pd.Series:
    """Clean text fields while keeping blanks empty."""
    return (
        series.fillna("")
        .astype(str)
        .str.strip()
        .replace({"nan": "", "None": ""})
    )


def build_summary(
    df: pd.DataFrame,
    serial_col: str,
    name_col: str,
    qty_col: str,
) -> tuple[pd.DataFrame, int]:
    """Group by product serial number and product name, then sum quantity."""
    working = df[[serial_col, name_col, qty_col]].copy()

    working[serial_col] = clean_text_series(working[serial_col])
    working[name_col] = clean_text_series(working[name_col])
    working[qty_col] = pd.to_numeric(working[qty_col], errors="coerce").fillna(0)

    # Remove rows without product information
    working = working[
        (working[serial_col] != "")
        & (working[name_col] != "")
        & (working[qty_col] != 0)
    ]

    summary = (
        working.groupby([serial_col, name_col], as_index=False)[qty_col]
        .sum()
        .rename(
            columns={
                serial_col: "Product Serial Number",
                name_col: "Product Name",
                qty_col: "Required Quantity",
            }
        )
        .sort_values(["Product Serial Number", "Product Name"])
        .reset_index(drop=True)
    )

    # Show whole numbers if quantities are whole numbers
    if not summary.empty and (summary["Required Quantity"] % 1 == 0).all():
        summary["Required Quantity"] = summary["Required Quantity"].astype(int)

    total_required_qty = int(summary["Required Quantity"].sum()) if not summary.empty else 0

    return summary, total_required_qty


def to_excel_bytes(summary_df: pd.DataFrame, total_qty: int) -> bytes:
    """Create an Excel file in memory for download."""
    output = io.BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        export_df = summary_df.copy()

        total_row = pd.DataFrame(
            [
                {
                    "Product Serial Number": "",
                    "Product Name": "TOTAL",
                    "Required Quantity": total_qty,
                }
            ]
        )

        export_df = pd.concat([export_df, total_row], ignore_index=True)
        export_df.to_excel(writer, sheet_name="Product Summary", index=False)

        worksheet = writer.book["Product Summary"]
        worksheet.column_dimensions["A"].width = 26
        worksheet.column_dimensions["B"].width = 45
        worksheet.column_dimensions["C"].width = 20

    output.seek(0)
    return output.getvalue()


st.title("📦 Product Quantity Summary Tool")

st.write(
    "Upload an Excel file to automatically calculate the required quantity "
    "for each product."
)

st.markdown(
    """
    **Result output**
    - Product Serial Number
    - Product Name
    - Required Quantity
    - Total Required Quantity
    """
)

with st.expander("Column name guide"):
    st.write(
        """
        The app can automatically detect common column names.

        **Serial number examples**
        - Product Serial Number
        - Serial Number
        - Serial No
        - Serial
        - SKU
        - Product Code
        - Item Code

        **Product name examples**
        - Product Name
        - Item Name
        - Product
        - Name

        **Quantity examples**
        - Qty
        - Quantity
        - Required Qty
        - Need Qty
        - Needed Qty
        - Request Qty
        """
    )

uploaded_file = st.file_uploader("Upload Excel file", type=["xlsx", "xls"])

if uploaded_file is None:
    st.info("Please upload an Excel file to begin.")
    st.stop()

try:
    excel_file = pd.ExcelFile(uploaded_file)
    selected_sheet = st.selectbox("Select sheet", excel_file.sheet_names)

    raw_df = pd.read_excel(uploaded_file, sheet_name=selected_sheet)
    raw_df = normalize_columns(raw_df)

    if raw_df.empty:
        st.warning("The selected sheet is empty.")
        st.stop()

    serial_candidates = [
        "Product Serial Number",
        "Serial Number",
        "Serial No",
        "Serial",
        "SKU",
        "Product Code",
        "Item Code",
    ]

    name_candidates = [
        "Product Name",
        "Item Name",
        "Product",
        "Name",
    ]

    qty_candidates = [
        "Qty",
        "Quantity",
        "Required Qty",
        "Need Qty",
        "Needed Qty",
        "Request Qty",
    ]

    detected_serial = find_column(raw_df, serial_candidates)
    detected_name = find_column(raw_df, name_candidates)
    detected_qty = find_column(raw_df, qty_candidates)

    st.subheader("1. Check column mapping")

    col1, col2, col3 = st.columns(3)

    columns = list(raw_df.columns)

    with col1:
        serial_col = st.selectbox(
            "Product serial number column",
            options=columns,
            index=columns.index(detected_serial) if detected_serial in columns else 0,
        )

    with col2:
        name_col = st.selectbox(
            "Product name column",
            options=columns,
            index=columns.index(detected_name)
            if detected_name in columns
            else min(1, len(columns) - 1),
        )

    with col3:
        qty_col = st.selectbox(
            "Quantity column",
            options=columns,
            index=columns.index(detected_qty)
            if detected_qty in columns
            else min(2, len(columns) - 1),
        )

    summary_df, total_qty = build_summary(raw_df, serial_col, name_col, qty_col)

    st.subheader("2. Product summary")

    if summary_df.empty:
        st.warning("No valid product rows found. Please check the selected columns.")
        st.stop()

    st.dataframe(summary_df, use_container_width=True, hide_index=True)

    st.metric("Total Required Quantity", f"{total_qty:,}")

    excel_bytes = to_excel_bytes(summary_df, total_qty)

    st.download_button(
        label="Download summary as Excel",
        data=excel_bytes,
        file_name="product_quantity_summary.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

    with st.expander("Preview uploaded data"):
        st.dataframe(raw_df, use_container_width=True, hide_index=True)

except Exception as error:
    st.error("An error occurred while processing the file.")
    st.exception(error)
