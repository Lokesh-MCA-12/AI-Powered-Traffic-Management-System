
import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta

def display_smart_comparison(route_options):
    """Display smart route comparison with decision matrix"""
    st.subheader("🔄 Smart Route Comparison")
    
    # Create comparison metrics
    metrics = ['Time', 'Distance', 'Traffic', 'Weather Risk', 'Cost']
    
    # Prepare data for polar plot
    plot_data = []
    for route in route_options:
        for metric in metrics:
            if metric == 'Time':
                value = 100 - (route['duration'] / max(r['duration'] for r in route_options) * 100)
            elif metric == 'Distance':
                value = 100 - (route['distance'] / max(r['distance'] for r in route_options) * 100)
            elif metric == 'Traffic':
                value = 100 - route['traffic_level']
            elif metric == 'Weather Risk':
                value = 100 - route['weather_risk']
            else:  # Cost
                value = 100 - (route['cost'] / max(r['cost'] for r in route_options) * 100)
            
            plot_data.append({
                'Route': route['name'],
                'Metric': metric,
                'Value': value
            })
    
    # Create DataFrame for plotting
    df_plot = pd.DataFrame(plot_data)
    
    # Create radar chart
    fig = px.line_polar(
        df_plot,
        r='Value',
        theta='Metric',
        color='Route',
        line_close=True,
        range_r=[0,100],
        title="Route Comparison Matrix"
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Display recommendations
    st.markdown("### 🎯 Smart Recommendations")
    
    for route in route_options:
        route_scores = {
            'Time': 100 - (route['duration'] / max(r['duration'] for r in route_options) * 100),
            'Distance': 100 - (route['distance'] / max(r['distance'] for r in route_options) * 100),
            'Traffic': 100 - route['traffic_level'],
            'Weather Risk': 100 - route['weather_risk'],
            'Cost': 100 - (route['cost'] / max(r['cost'] for r in route_options) * 100)
        }
        
        avg_score = sum(route_scores.values()) / len(route_scores)
        
        with st.expander(f"{route['name']} (Score: {avg_score:.1f}/100)"):
            pros = []
            cons = []
            
            for metric, score in route_scores.items():
                if score >= 70:
                    pros.append(f"✅ Good {metric.lower()} efficiency")
                elif score <= 30:
                    cons.append(f"❌ Poor {metric.lower()} performance")
            
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**Pros:**")
                for pro in pros:
                    st.markdown(pro)
            
            with col2:
                st.markdown("**Cons:**")
                for con in cons:
                    st.markdown(con)
