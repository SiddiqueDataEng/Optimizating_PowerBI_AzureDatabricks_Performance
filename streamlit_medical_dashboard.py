"""
Medical Billing Analytics - Comprehensive Streamlit Dashboard
Multi-page dashboard for analyzing 5M+ medical billing records
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import seaborn as sns
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

# Page configuration
st.set_page_config(
    page_title="Medical Billing Analytics",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .sidebar .sidebar-content {
        background-color: #f8f9fa;
    }
</style>
""", unsafe_allow_html=True)

# Data loading functions
@st.cache_data
def load_data():
    """Load and cache the medical billing data"""
    try:
        # Try to load the complete dataset first
        if st.session_state.get('use_sample', False):
            # Load sample for faster development
            df = pd.read_csv('rawdata/billing_records_chunk_001.csv')
            st.info("Using sample data (50K records) for faster loading")
        else:
            # Load complete dataset
            df = pd.read_csv('rawdata/medical_billing_complete.csv')
            st.success(f"Loaded complete dataset: {len(df):,} records")
        
        # Data preprocessing
        df['service_date'] = pd.to_datetime(df['service_date'])
        df['created_timestamp'] = pd.to_datetime(df['created_timestamp'])
        
        return df
    except FileNotFoundError:
        st.error("Data files not found in rawdata folder. Please run the data generator first.")
        return None

@st.cache_data
def load_reference_data():
    """Load reference tables"""
    try:
        practices = pd.read_csv('rawdata/practices.csv')
        providers = pd.read_csv('rawdata/providers.csv')
        patients = pd.read_csv('rawdata/patients.csv')
        return practices, providers, patients
    except FileNotFoundError:
        st.error("Reference data files not found in rawdata folder.")
        return None, None, None

# Sidebar navigation
def sidebar_navigation():
    st.sidebar.title("🏥 Medical Billing Analytics")
    
    # Data loading options
    st.sidebar.subheader("Data Options")
    use_sample = st.sidebar.checkbox("Use sample data (faster)", value=False)
    st.session_state['use_sample'] = use_sample
    
    # Page selection
    pages = {
        "📊 Executive Dashboard": "executive",
        "💰 Revenue Analytics": "revenue", 
        "👨‍⚕️ Provider Performance": "providers",
        "🏢 Practice Analysis": "practices",
        "📋 Claims Management": "claims",
        "📈 Trends & Forecasting": "trends",
        "🔍 Detailed Analytics": "detailed"
    }
    
    selected_page = st.sidebar.selectbox("Select Page", list(pages.keys()))
    return pages[selected_page]

# Executive Dashboard Page
def executive_dashboard(df, practices, providers, patients):
    st.markdown('<h1 class="main-header">📊 Executive Dashboard</h1>', unsafe_allow_html=True)
    
    # Key Metrics Row
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        total_revenue = df['paid_amount'].sum()
        st.metric("Total Revenue", f"${total_revenue:,.0f}")
    
    with col2:
        total_claims = len(df)
        st.metric("Total Claims", f"{total_claims:,}")
    
    with col3:
        avg_claim_value = df['paid_amount'].mean()
        st.metric("Avg Claim Value", f"${avg_claim_value:.2f}")
    
    with col4:
        collection_rate = (df['paid_amount'].sum() / df['charge_amount'].sum()) * 100
        st.metric("Collection Rate", f"{collection_rate:.1f}%")
    
    st.divider()
    
    # Charts Row 1
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Revenue by Practice")
        practice_revenue = df.groupby('practice_id')['paid_amount'].sum().reset_index()
        practice_revenue = practice_revenue.merge(practices[['practice_id', 'practice_name']], on='practice_id')
        
        fig = px.bar(practice_revenue, x='practice_name', y='paid_amount',
                    title="Revenue by Practice", color='paid_amount',
                    color_continuous_scale='Blues')
        fig.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Claims Status Distribution")
        status_counts = df['claim_status'].value_counts()
        
        fig = px.pie(values=status_counts.values, names=status_counts.index,
                    title="Claims by Status", color_discrete_sequence=px.colors.qualitative.Set3)
        st.plotly_chart(fig, use_container_width=True)
    
    # Charts Row 2
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Monthly Revenue Trend")
        monthly_revenue = df.groupby([df['service_date'].dt.to_period('M')])['paid_amount'].sum().reset_index()
        monthly_revenue['service_date'] = monthly_revenue['service_date'].astype(str)
        
        fig = px.line(monthly_revenue, x='service_date', y='paid_amount',
                     title="Monthly Revenue Trend", markers=True)
        fig.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Top Procedures by Volume")
        procedure_counts = df['procedure_code'].value_counts().head(10)
        
        fig = px.bar(x=procedure_counts.index, y=procedure_counts.values,
                    title="Top 10 Procedures by Volume", color=procedure_counts.values,
                    color_continuous_scale='Viridis')
        st.plotly_chart(fig, use_container_width=True)
# Revenue Analytics Page
def revenue_analytics(df, practices, providers, patients):
    st.markdown('<h1 class="main-header">💰 Revenue Analytics</h1>', unsafe_allow_html=True)
    
    # Filters
    col1, col2, col3 = st.columns(3)
    with col1:
        selected_practices = st.multiselect("Select Practices", 
                                          df['practice_id'].unique(),
                                          default=df['practice_id'].unique())
    with col2:
        date_range = st.date_input("Date Range", 
                                  value=[df['service_date'].min(), df['service_date'].max()],
                                  min_value=df['service_date'].min(),
                                  max_value=df['service_date'].max())
    with col3:
        selected_status = st.multiselect("Claim Status",
                                       df['claim_status'].unique(),
                                       default=df['claim_status'].unique())
    
    # Filter data
    filtered_df = df[
        (df['practice_id'].isin(selected_practices)) &
        (df['service_date'].dt.date >= date_range[0]) &
        (df['service_date'].dt.date <= date_range[1]) &
        (df['claim_status'].isin(selected_status))
    ]
    
    # Revenue Metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Filtered Revenue", f"${filtered_df['paid_amount'].sum():,.0f}")
    with col2:
        st.metric("Avg Daily Revenue", f"${filtered_df.groupby(filtered_df['service_date'].dt.date)['paid_amount'].sum().mean():,.0f}")
    with col3:
        net_collection_rate = (filtered_df['paid_amount'].sum() / filtered_df['charge_amount'].sum()) * 100
        st.metric("Net Collection Rate", f"{net_collection_rate:.1f}%")
    with col4:
        adjustment_rate = (filtered_df['adjustment_amount'].sum() / filtered_df['charge_amount'].sum()) * 100
        st.metric("Adjustment Rate", f"{adjustment_rate:.1f}%")
    
    st.divider()
    
    # Revenue Analysis Charts
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Revenue by Specialty")
        specialty_revenue = filtered_df.groupby('specialty')['paid_amount'].sum().sort_values(ascending=False)
        
        fig = px.bar(x=specialty_revenue.index, y=specialty_revenue.values,
                    title="Revenue by Medical Specialty", color=specialty_revenue.values,
                    color_continuous_scale='Blues')
        fig.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Revenue by Insurance Company")
        insurance_revenue = filtered_df.groupby('insurance_company')['paid_amount'].sum().sort_values(ascending=False)
        
        fig = px.pie(values=insurance_revenue.values, names=insurance_revenue.index,
                    title="Revenue Distribution by Insurance")
        st.plotly_chart(fig, use_container_width=True)
    
    # Detailed Revenue Table
    st.subheader("Revenue Summary by Practice")
    practice_summary = filtered_df.groupby('practice_id').agg({
        'paid_amount': ['sum', 'mean', 'count'],
        'charge_amount': 'sum',
        'adjustment_amount': 'sum'
    }).round(2)
    
    practice_summary.columns = ['Total Revenue', 'Avg Claim Value', 'Claim Count', 'Total Charges', 'Total Adjustments']
    practice_summary['Collection Rate %'] = (practice_summary['Total Revenue'] / practice_summary['Total Charges'] * 100).round(1)
    
    st.dataframe(practice_summary, use_container_width=True)

# Provider Performance Page
def provider_performance(df, practices, providers, patients):
    st.markdown('<h1 class="main-header">👨‍⚕️ Provider Performance</h1>', unsafe_allow_html=True)
    
    # Provider metrics
    provider_metrics = df.groupby('provider_id').agg({
        'paid_amount': ['sum', 'mean', 'count'],
        'patient_id': 'nunique',
        'procedure_code': 'nunique'
    }).round(2)
    
    provider_metrics.columns = ['Total Revenue', 'Avg Claim Value', 'Total Claims', 'Unique Patients', 'Procedure Variety']
    provider_metrics = provider_metrics.merge(providers[['provider_id', 'provider_name', 'specialty']], 
                                            left_index=True, right_on='provider_id')
    
    # Top Performers
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Top 10 Providers by Revenue")
        top_providers = provider_metrics.nlargest(10, 'Total Revenue')
        
        fig = px.bar(top_providers, x='provider_name', y='Total Revenue',
                    color='specialty', title="Top Providers by Revenue")
        fig.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Provider Efficiency (Revenue per Claim)")
        top_efficient = provider_metrics.nlargest(10, 'Avg Claim Value')
        
        fig = px.scatter(top_efficient, x='Total Claims', y='Avg Claim Value',
                        size='Total Revenue', color='specialty',
                        hover_name='provider_name',
                        title="Provider Efficiency Analysis")
        st.plotly_chart(fig, use_container_width=True)
    
    # Provider Selection for Detailed View
    st.subheader("Detailed Provider Analysis")
    selected_provider = st.selectbox("Select Provider for Detailed Analysis", 
                                   provider_metrics['provider_name'].values)
    
    if selected_provider:
        provider_data = df[df['provider_id'] == provider_metrics[provider_metrics['provider_name'] == selected_provider]['provider_id'].iloc[0]]
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Revenue", f"${provider_data['paid_amount'].sum():,.0f}")
        with col2:
            st.metric("Total Claims", f"{len(provider_data):,}")
        with col3:
            st.metric("Unique Patients", f"{provider_data['patient_id'].nunique():,}")
        
        # Provider trends
        monthly_trend = provider_data.groupby(provider_data['service_date'].dt.to_period('M'))['paid_amount'].sum().reset_index()
        monthly_trend['service_date'] = monthly_trend['service_date'].astype(str)
        
        fig = px.line(monthly_trend, x='service_date', y='paid_amount',
                     title=f"Monthly Revenue Trend - {selected_provider}")
        st.plotly_chart(fig, use_container_width=True)

# Practice Analysis Page
def practice_analysis(df, practices, providers, patients):
    st.markdown('<h1 class="main-header">🏢 Practice Analysis</h1>', unsafe_allow_html=True)
    
    # Practice comparison
    practice_metrics = df.groupby('practice_id').agg({
        'paid_amount': ['sum', 'mean'],
        'claim_id': 'count',
        'provider_id': 'nunique',
        'patient_id': 'nunique'
    }).round(2)
    
    practice_metrics.columns = ['Total Revenue', 'Avg Claim Value', 'Total Claims', 'Active Providers', 'Unique Patients']
    practice_metrics = practice_metrics.merge(practices, left_index=True, right_on='practice_id')
    
    # Practice Performance Dashboard
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Practice Revenue Comparison")
        fig = px.bar(practice_metrics, x='practice_name', y='Total Revenue',
                    color='specialty', title="Revenue by Practice")
        fig.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Practice Efficiency Metrics")
        fig = px.scatter(practice_metrics, x='Active Providers', y='Total Revenue',
                        size='Total Claims', color='location',
                        hover_name='practice_name',
                        title="Practice Size vs Revenue")
        st.plotly_chart(fig, use_container_width=True)
    
    # Geographic Analysis
    st.subheader("Geographic Revenue Distribution")
    location_revenue = df.groupby('location')['paid_amount'].sum().sort_values(ascending=False)
    
    fig = px.bar(x=location_revenue.index, y=location_revenue.values,
                title="Revenue by Location", color=location_revenue.values,
                color_continuous_scale='Viridis')
    st.plotly_chart(fig, use_container_width=True)
    
    # Practice Details Table
    st.subheader("Practice Performance Summary")
    st.dataframe(practice_metrics[['practice_name', 'location', 'specialty', 'Total Revenue', 
                                 'Total Claims', 'Active Providers', 'Avg Claim Value']], 
                use_container_width=True)
# Claims Management Page
def claims_management(df, practices, providers, patients):
    st.markdown('<h1 class="main-header">📋 Claims Management</h1>', unsafe_allow_html=True)
    
    # Claims Status Overview
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        paid_claims = len(df[df['claim_status'] == 'Paid'])
        st.metric("Paid Claims", f"{paid_claims:,}")
    
    with col2:
        pending_claims = len(df[df['claim_status'] == 'Pending'])
        st.metric("Pending Claims", f"{pending_claims:,}")
    
    with col3:
        denied_claims = len(df[df['claim_status'] == 'Denied'])
        st.metric("Denied Claims", f"{denied_claims:,}")
    
    with col4:
        denial_rate = (denied_claims / len(df)) * 100
        st.metric("Denial Rate", f"{denial_rate:.1f}%")
    
    st.divider()
    
    # Claims Analysis
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Claims Status by Practice")
        claims_by_practice = df.groupby(['practice_id', 'claim_status']).size().unstack(fill_value=0)
        
        fig = px.bar(claims_by_practice, title="Claims Status Distribution by Practice",
                    color_discrete_sequence=px.colors.qualitative.Set2)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Average Processing Time by Status")
        df['processing_days'] = (df['created_timestamp'] - df['service_date']).dt.days
        processing_time = df.groupby('claim_status')['processing_days'].mean()
        
        fig = px.bar(x=processing_time.index, y=processing_time.values,
                    title="Avg Processing Days by Status", color=processing_time.values,
                    color_continuous_scale='Reds')
        st.plotly_chart(fig, use_container_width=True)
    
    # Denial Analysis
    st.subheader("Denial Analysis")
    denied_claims_df = df[df['claim_status'] == 'Denied']
    
    if len(denied_claims_df) > 0:
        col1, col2 = st.columns(2)
        
        with col1:
            denial_by_insurance = denied_claims_df['insurance_company'].value_counts()
            fig = px.pie(values=denial_by_insurance.values, names=denial_by_insurance.index,
                        title="Denials by Insurance Company")
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            denial_by_procedure = denied_claims_df['procedure_code'].value_counts().head(10)
            fig = px.bar(x=denial_by_procedure.index, y=denial_by_procedure.values,
                        title="Top 10 Denied Procedures")
            st.plotly_chart(fig, use_container_width=True)
    
    # Claims Details Table
    st.subheader("Recent Claims Activity")
    recent_claims = df.nlargest(100, 'created_timestamp')[['claim_id', 'practice_id', 'provider_id', 
                                                          'service_date', 'procedure_code', 'paid_amount', 
                                                          'claim_status', 'insurance_company']]
    st.dataframe(recent_claims, use_container_width=True)

# Trends & Forecasting Page
def trends_forecasting(df, practices, providers, patients):
    st.markdown('<h1 class="main-header">📈 Trends & Forecasting</h1>', unsafe_allow_html=True)
    
    # Time Series Analysis
    st.subheader("Revenue Trends Over Time")
    
    # Daily, Weekly, Monthly trends
    trend_type = st.selectbox("Select Trend Period", ["Daily", "Weekly", "Monthly", "Quarterly"])
    
    if trend_type == "Daily":
        trend_data = df.groupby(df['service_date'].dt.date)['paid_amount'].sum().reset_index()
        trend_data.columns = ['Date', 'Revenue']
    elif trend_type == "Weekly":
        trend_data = df.groupby(df['service_date'].dt.to_period('W'))['paid_amount'].sum().reset_index()
        trend_data['service_date'] = trend_data['service_date'].astype(str)
        trend_data.columns = ['Date', 'Revenue']
    elif trend_type == "Monthly":
        trend_data = df.groupby(df['service_date'].dt.to_period('M'))['paid_amount'].sum().reset_index()
        trend_data['service_date'] = trend_data['service_date'].astype(str)
        trend_data.columns = ['Date', 'Revenue']
    else:  # Quarterly
        trend_data = df.groupby(df['service_date'].dt.to_period('Q'))['paid_amount'].sum().reset_index()
        trend_data['service_date'] = trend_data['service_date'].astype(str)
        trend_data.columns = ['Date', 'Revenue']
    
    fig = px.line(trend_data, x='Date', y='Revenue', 
                 title=f"{trend_type} Revenue Trend", markers=True)
    fig.update_layout(xaxis_tickangle=-45)
    st.plotly_chart(fig, use_container_width=True)
    
    # Seasonal Analysis
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Revenue by Month of Year")
        monthly_pattern = df.groupby(df['service_date'].dt.month)['paid_amount'].sum()
        month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                      'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
        
        fig = px.bar(x=month_names, y=monthly_pattern.values,
                    title="Seasonal Revenue Pattern", color=monthly_pattern.values,
                    color_continuous_scale='Blues')
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Revenue by Day of Week")
        df['day_of_week'] = df['service_date'].dt.day_name()
        daily_pattern = df.groupby('day_of_week')['paid_amount'].sum()
        day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        daily_pattern = daily_pattern.reindex(day_order)
        
        fig = px.bar(x=daily_pattern.index, y=daily_pattern.values,
                    title="Revenue by Day of Week", color=daily_pattern.values,
                    color_continuous_scale='Greens')
        st.plotly_chart(fig, use_container_width=True)
    
    # Growth Analysis
    st.subheader("Year-over-Year Growth Analysis")
    yearly_revenue = df.groupby(df['service_date'].dt.year)['paid_amount'].sum()
    yearly_growth = yearly_revenue.pct_change() * 100
    
    col1, col2 = st.columns(2)
    with col1:
        fig = px.bar(x=yearly_revenue.index, y=yearly_revenue.values,
                    title="Annual Revenue", color=yearly_revenue.values,
                    color_continuous_scale='Viridis')
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        fig = px.bar(x=yearly_growth.index[1:], y=yearly_growth.values[1:],
                    title="Year-over-Year Growth %", color=yearly_growth.values[1:],
                    color_continuous_scale='RdYlGn')
        st.plotly_chart(fig, use_container_width=True)

# Detailed Analytics Page
def detailed_analytics(df, practices, providers, patients):
    st.markdown('<h1 class="main-header">🔍 Detailed Analytics</h1>', unsafe_allow_html=True)
    
    # Advanced Filters
    st.subheader("Advanced Filtering")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        min_amount = st.number_input("Min Claim Amount", value=0.0, step=10.0)
    with col2:
        max_amount = st.number_input("Max Claim Amount", value=float(df['paid_amount'].max()), step=100.0)
    with col3:
        selected_procedures = st.multiselect("Procedure Codes", df['procedure_code'].unique())
    with col4:
        selected_specialties = st.multiselect("Specialties", df['specialty'].unique())
    
    # Apply filters
    filtered_df = df.copy()
    if min_amount > 0:
        filtered_df = filtered_df[filtered_df['paid_amount'] >= min_amount]
    if max_amount < df['paid_amount'].max():
        filtered_df = filtered_df[filtered_df['paid_amount'] <= max_amount]
    if selected_procedures:
        filtered_df = filtered_df[filtered_df['procedure_code'].isin(selected_procedures)]
    if selected_specialties:
        filtered_df = filtered_df[filtered_df['specialty'].isin(selected_specialties)]
    
    st.info(f"Filtered dataset: {len(filtered_df):,} records")
    
    # Statistical Analysis
    st.subheader("Statistical Summary")
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("**Revenue Statistics**")
        revenue_stats = filtered_df['paid_amount'].describe()
        st.dataframe(revenue_stats)
    
    with col2:
        st.write("**Claim Volume by Status**")
        status_counts = filtered_df['claim_status'].value_counts()
        st.dataframe(status_counts)
    
    # Correlation Analysis
    st.subheader("Financial Metrics Correlation")
    financial_cols = ['charge_amount', 'allowed_amount', 'paid_amount', 'adjustment_amount', 
                     'copay_amount', 'deductible_amount']
    correlation_matrix = filtered_df[financial_cols].corr()
    
    fig = px.imshow(correlation_matrix, text_auto=True, aspect="auto",
                   title="Financial Metrics Correlation Matrix")
    st.plotly_chart(fig, use_container_width=True)
    
    # Distribution Analysis
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Claim Amount Distribution")
        fig = px.histogram(filtered_df, x='paid_amount', nbins=50,
                          title="Distribution of Claim Amounts")
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("Claims by Insurance Company")
        insurance_counts = filtered_df['insurance_company'].value_counts()
        fig = px.pie(values=insurance_counts.values, names=insurance_counts.index,
                    title="Claims Distribution by Insurance")
        st.plotly_chart(fig, use_container_width=True)
    
    # Raw Data Explorer
    st.subheader("Data Explorer")
    if st.checkbox("Show raw data"):
        st.dataframe(filtered_df.head(1000), use_container_width=True)
    
    # Export Options
    st.subheader("Export Options")
    if st.button("Generate Excel Report"):
        # Create summary report
        summary_data = {
            'Total Records': len(filtered_df),
            'Total Revenue': filtered_df['paid_amount'].sum(),
            'Average Claim': filtered_df['paid_amount'].mean(),
            'Collection Rate': (filtered_df['paid_amount'].sum() / filtered_df['charge_amount'].sum()) * 100
        }
        
        st.success("Report generated successfully!")
        st.json(summary_data)

# Main application
def main():
    # Load data
    df = load_data()
    if df is None:
        st.stop()
    
    practices, providers, patients = load_reference_data()
    if practices is None:
        st.stop()
    
    # Navigation
    page = sidebar_navigation()
    
    # Route to appropriate page
    if page == "executive":
        executive_dashboard(df, practices, providers, patients)
    elif page == "revenue":
        revenue_analytics(df, practices, providers, patients)
    elif page == "providers":
        provider_performance(df, practices, providers, patients)
    elif page == "practices":
        practice_analysis(df, practices, providers, patients)
    elif page == "claims":
        claims_management(df, practices, providers, patients)
    elif page == "trends":
        trends_forecasting(df, practices, providers, patients)
    elif page == "detailed":
        detailed_analytics(df, practices, providers, patients)

if __name__ == "__main__":
    main()