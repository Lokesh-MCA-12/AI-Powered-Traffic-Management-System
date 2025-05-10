
import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta

def display_smart_comparison(route_options):
    """Display smart route comparison with decision matrix"""
    st.subheader("🔄 Smart Route Comparison")
    
    # Create comparison metrics
    metrics = ['Time', 'Distance', 'Traffic', 'Weather Risk', 'Cost']
    route_scores = {}
    
    for route in route_options:
        # Calculate normalized scores (0-100)
        route_scores[route['name']] = {
            'Time': 100 - (route['duration'] / max(r['duration'] for r in route_options) * 100),
            'Distance': 100 - (route['distance'] / max(r['distance'] for r in route_options) * 100),
            'Traffic': 100 - route['traffic_level'],
            'Weather Risk': 100 - route['weather_risk'],
            'Cost': 100 - (route['cost'] / max(r['cost'] for r in route_options) * 100)
        }
    
    # Create radar chart
    df = pd.DataFrame(route_scores).T
    
    fig = px.line_polar(
        df, 
        r=df.values, 
        theta=df.columns, 
        line_close=True,
        range_r=[0,100],
        title="Route Comparison Matrix"
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Display recommendations
    st.markdown("### 🎯 Smart Recommendations")
    
    for route_name, scores in route_scores.items():
        avg_score = sum(scores.values()) / len(scores)
        
        with st.expander(f"{route_name} (Score: {avg_score:.1f}/100)"):
            pros = []
            cons = []
            
            for metric, score in scores.items():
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
