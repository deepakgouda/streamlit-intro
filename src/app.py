import streamlit as st
import pandas as pd
import os

# Configure the page
st.set_page_config(page_title="IP Prefix Search", page_icon="🔍", layout="wide")

# App title and description
st.title("🔍 IP Prefix Search")
st.markdown("Search for IP prefixes in the BGP routing data")


# Load data function with caching for performance
@st.cache_data
def load_data():
    """Load the parquet data file"""
    data_path = "./data/2025-04-02_v4.parquet"
    try:
        df = pd.read_parquet(data_path)
        return df
    except FileNotFoundError:
        st.error(f"Data file not found at {data_path}")
        return None
    except Exception as e:
        st.error(f"Error loading data: {str(e)}")
        return None


# Load the data
df = load_data()
assert df is not None
df["af"] = df.index.map(lambda x: 4 if "." in x else 6)

if df is not None:
    # Display basic info about the dataset
    st.sidebar.header("Dataset Information")
    st.sidebar.metric("Total Records", len(df))
    st.sidebar.metric("Unique IPv4 Prefixes", df[df.af == 4].index.nunique())
    st.sidebar.metric("Unique IPv6 Prefixes", df[df.af == 6].index.nunique())

    # Main search interface
    st.header("Search for IP Prefix")

    # Search input
    search_prefix = st.text_input(
        "Enter IP prefix to search:",
        placeholder="e.g., 1.1.1.0/24 or 6.96.0.0/12",
        help="Enter a complete IP prefix (e.g., 1.1.1.0/24)",
    )

    # Search options
    col1, col2 = st.columns([1, 3])
    with col1:
        exact_match = st.checkbox("Exact match only", value=True)

    if search_prefix:
        # Perform search
        if exact_match:
            # Exact match search
            if "prefix" in df.columns:
                results = df[df["prefix"] == search_prefix]
            else:
                # If prefix is the index
                try:
                    results = df.loc[df.index == search_prefix]
                except:
                    results = df[
                        df.index.str.contains(search_prefix, case=False, na=False)
                    ]
        else:
            # Partial match search
            if "prefix" in df.columns:
                results = df[
                    df["prefix"].str.contains(search_prefix, case=False, na=False)
                ]
            else:
                # If prefix is the index
                results = df[df.index.str.contains(search_prefix, case=False, na=False)]

        # Display results
        if len(results) > 0:
            st.success(f"Found {len(results)} matching record(s)")

            # Display results in a nice format
            st.subheader("Search Results")
            st.dataframe(results, use_container_width=True, hide_index=False)

            # Show additional statistics if multiple results
            if len(results) > 1:
                st.subheader("Results Summary")
                col1, col2, col3 = st.columns(3)

                with col1:
                    if "rpki_status" in results.columns:
                        rpki_counts = results["rpki_status"].value_counts()
                        st.write("**RPKI Status Distribution:**")
                        for status, count in rpki_counts.items():
                            st.write(f"- {status}: {count}")

                with col2:
                    if "country_id" in results.columns:
                        country_counts = results["country_id"].value_counts()
                        st.write("**Country Distribution:**")
                        for country, count in country_counts.head(5).items():
                            st.write(f"- {country}: {count}")

                with col3:
                    if "originasn_id" in results.columns:
                        asn_counts = results["originasn_id"].nunique()
                        st.metric("Unique ASNs", asn_counts)
        else:
            st.warning(f"No results found for prefix: {search_prefix}")
            st.info("Try using partial match or check your prefix format")

    # Show sample data
    with st.expander("View Sample Data", expanded=False):
        st.subheader("Sample Records")
        sample_size = min(10, len(df))
        st.dataframe(df.head(sample_size), use_container_width=True)

        st.subheader("Dataset Schema")
        schema_info = []
        for col in df.columns:
            dtype = str(df[col].dtype)
            null_count = df[col].isnull().sum()
            schema_info.append(
                {
                    "Column": col,
                    "Data Type": dtype,
                    "Null Values": null_count,
                    "Sample Value": str(df[col].iloc[0]) if len(df) > 0 else "N/A",
                }
            )

        schema_df = pd.DataFrame(schema_info)
        st.dataframe(schema_df, use_container_width=True, hide_index=True)

else:
    st.error(
        "Unable to load data. Please check if the data file exists at './data/2025-04-02_v4.parquet'"
    )
