"""
Amazon Analytics Platform - Dash Web Server
Run: python backend/app.py
Visit: http://localhost:8050
"""

from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path

import dash
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, dash_table, dcc, html
from plotly.subplots import make_subplots

sys.path.append(os.path.dirname(__file__))
from analytics_engine import (
    compute_kpis,
    churn_prediction,
    generate_insights,
    product_performance,
    revenue_forecast,
)

BASE_DIR = Path(__file__).resolve().parents[1]
DB = BASE_DIR / "database" / "analytics.db"

app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP], title="Amazon Analytics Platform")

AMAZON_ORANGE = "#FF9900"
AMAZON_DARK = "#131921"
BLUE = "#378ADD"
GREEN = "#22C55E"
RED = "#EF4444"

app.layout = dbc.Container(
    [
        dbc.Row(
            [
                dbc.Col(
                    [
                        html.Div(
                            [
                                html.Span(
                                    "A",
                                    style={
                                        "background": AMAZON_ORANGE,
                                        "color": "#fff",
                                        "padding": "6px 12px",
                                        "borderRadius": "6px",
                                        "fontWeight": "700",
                                        "marginRight": "12px",
                                    },
                                ),
                                html.H4(
                                    "Amazon E-Commerce Analytics Platform",
                                    className="d-inline",
                                    style={"fontSize": "18px"},
                                ),
                            ],
                            className="d-flex align-items-center",
                        ),
                        html.Small("Python, SQLite, Power BI, scikit-learn", style={"color": "#6C757D"}),
                    ]
                )
            ],
            className="py-3 border-bottom mb-4",
        ),
        html.Div(id="kpi-cards"),
        html.Div(id="insight-alerts", className="mb-4"),
        dbc.Row(
            [
                dbc.Col(dcc.Graph(id="revenue-chart"), md=8),
                dbc.Col(dcc.Graph(id="category-chart"), md=4),
            ],
            className="mb-4",
        ),
        dbc.Row(
            [
                dbc.Col(dcc.Graph(id="segment-chart"), md=4),
                dbc.Col(dcc.Graph(id="forecast-chart"), md=8),
            ],
            className="mb-4",
        ),
        html.H5("Product Performance", className="mb-3 fw-semibold"),
        html.Div(id="product-table", className="mb-4"),
        html.H5("High-Risk Churn Customers", className="mb-3 fw-semibold"),
        html.Div(id="churn-table"),
        dcc.Interval(id="refresh", interval=300000),
    ],
    fluid=True,
)


@app.callback(
    [
        Output("kpi-cards", "children"),
        Output("insight-alerts", "children"),
        Output("revenue-chart", "figure"),
        Output("category-chart", "figure"),
        Output("segment-chart", "figure"),
        Output("forecast-chart", "figure"),
        Output("product-table", "children"),
        Output("churn-table", "children"),
    ],
    Input("refresh", "n_intervals"),
)
def update_all(_):
    kpis = compute_kpis()
    prod_df = product_performance()
    churn_df = churn_prediction()
    fc_df = revenue_forecast(3)
    insights = generate_insights(kpis, prod_df, churn_df)

    mom_color = GREEN if kpis["mom_growth_pct"] >= 0 else RED
    kpi_cards = dbc.Row(
        [
            dbc.Col(
                dbc.Card(
                    [
                        dbc.CardBody(
                            [
                                html.P("Gross Revenue", className="text-muted mb-1", style={"fontSize": "12px"}),
                                html.H4(f"Rs {kpis['total_revenue']/10000000:.1f}Cr", className="mb-0"),
                                html.Small(f"MoM: {kpis['mom_growth_pct']:+.1f}%", style={"color": mom_color}),
                            ]
                        )
                    ],
                    className="border-0 bg-light",
                )
            ),
            dbc.Col(
                dbc.Card(
                    [
                        dbc.CardBody(
                            [
                                html.P("Net Profit", className="text-muted mb-1", style={"fontSize": "12px"}),
                                html.H4(f"Rs {kpis['total_profit']/10000000:.1f}Cr", className="mb-0"),
                                html.Small(f"{kpis['avg_margin_pct']}% margin"),
                            ]
                        )
                    ],
                    className="border-0 bg-light",
                )
            ),
            dbc.Col(
                dbc.Card(
                    [
                        dbc.CardBody(
                            [
                                html.P("Return Rate", className="text-muted mb-1", style={"fontSize": "12px"}),
                                html.H4(f"{kpis['return_rate_pct']:.1f}%", className="mb-0"),
                                html.Small("Target: < 8%"),
                            ]
                        )
                    ],
                    className="border-0 bg-light",
                )
            ),
            dbc.Col(
                dbc.Card(
                    [
                        dbc.CardBody(
                            [
                                html.P("Churn Risk", className="text-muted mb-1", style={"fontSize": "12px"}),
                                html.H4(str(kpis["churn_risk_customers"]), className="mb-0"),
                                html.Small("High-risk customers", style={"color": RED}),
                            ]
                        )
                    ],
                    className="border-0 bg-light",
                )
            ),
        ],
        className="mb-4 g-3",
    )

    colors = {"High": "danger", "Medium": "warning", "Low": "success"}
    alert_list = [
        dbc.Alert(
            [html.Strong(f"{item['type']} {item['title']}: "), item["detail"]],
            color=colors.get(item["priority"], "secondary"),
            className="py-2 mb-2",
            style={"fontSize": "13px"},
        )
        for item in insights
    ]

    monthly = pd.DataFrame(kpis["monthly_trend"])
    rev_fig = make_subplots(specs=[[{"secondary_y": True}]])
    rev_fig.add_trace(
        go.Bar(
            x=monthly["month"],
            y=monthly["revenue"],
            name="Revenue",
            marker_color=AMAZON_ORANGE,
            opacity=0.8,
        ),
        secondary_y=False,
    )
    rev_fig.add_trace(
        go.Scatter(
            x=monthly["month"],
            y=monthly["profit"],
            name="Profit",
            line=dict(color=BLUE, width=2),
            mode="lines+markers",
        ),
        secondary_y=True,
    )
    rev_fig.update_layout(title="Monthly Revenue and Profit", template="plotly_white", legend=dict(orientation="h"))

    conn = sqlite3.connect(DB)
    cat_df = pd.read_sql(
        """
        SELECT
            c.category_name,
            ROUND(SUM(oi.line_total), 0) AS revenue
        FROM order_items oi
        JOIN orders o ON oi.order_id = o.order_id
        JOIN products p ON oi.product_id = p.product_id
        JOIN categories c ON p.category_id = c.category_id
        WHERE o.status NOT IN ('Cancelled', 'Returned')
        GROUP BY c.category_name
        ORDER BY revenue DESC
        """,
        conn,
    )
    conn.close()
    cat_fig = px.pie(
        cat_df,
        names="category_name",
        values="revenue",
        title="Revenue by Category",
        template="plotly_white",
        color_discrete_sequence=px.colors.qualitative.Set3,
    )

    segs = kpis["customer_segments"]
    seg_fig = px.bar(
        x=list(segs.keys()),
        y=list(segs.values()),
        title="Customer Segments",
        template="plotly_white",
        color=list(segs.keys()),
        color_discrete_map={"Premium": BLUE, "Regular": GREEN, "New": AMAZON_ORANGE, "At-Risk": RED},
    )
    seg_fig.update_layout(showlegend=False)

    actual = fc_df[fc_df["type"] == "Actual"]
    forecast = fc_df[fc_df["type"] == "Forecast"]
    fc_fig = go.Figure()
    fc_fig.add_trace(go.Scatter(x=actual["month"], y=actual["revenue"], name="Actual", line=dict(color=BLUE, width=2)))
    fc_fig.add_trace(
        go.Scatter(
            x=forecast["month"],
            y=forecast["revenue"],
            name="Forecast",
            line=dict(color=AMAZON_ORANGE, width=2, dash="dash"),
        )
    )
    fc_fig.update_layout(title="Revenue Forecast", template="plotly_white", legend=dict(orientation="h"))

    product_view = prod_df[
        ["product_name", "category_name", "units_sold", "revenue", "margin_pct", "rating", "stock_status", "action_label"]
    ].copy()
    product_view["revenue"] = product_view["revenue"].apply(lambda x: f"Rs {x:,.0f}")
    product_view["margin_pct"] = product_view["margin_pct"].apply(lambda x: f"{x:.1f}%")
    prod_tbl = dash_table.DataTable(
        data=product_view.to_dict("records"),
        columns=[{"name": c.replace("_", " ").title(), "id": c} for c in product_view.columns],
        style_cell={"fontSize": "12px", "padding": "8px", "fontFamily": "sans-serif"},
        style_header={"fontWeight": "600", "backgroundColor": "#F8F9FA"},
        style_data_conditional=[
            {"if": {"filter_query": '{action_label} contains "PROMOTE"'}, "backgroundColor": "#DCFCE7"},
            {"if": {"filter_query": '{action_label} contains "RESTOCK"'}, "backgroundColor": "#FEE2E2"},
        ],
        page_size=10,
        sort_action="native",
    )

    churn_view = churn_df[churn_df["churn_risk"] == "High"][
        ["customer_name", "segment", "total_orders", "total_spent", "days_inactive", "churn_risk", "retention_action"]
    ].head(15).copy()
    churn_view["total_spent"] = churn_view["total_spent"].apply(lambda x: f"Rs {x:,.0f}")
    churn_view["days_inactive"] = churn_view["days_inactive"].apply(lambda x: f"{x:.0f}d")
    churn_tbl = dash_table.DataTable(
        data=churn_view.to_dict("records"),
        columns=[{"name": c.replace("_", " ").title(), "id": c} for c in churn_view.columns],
        style_cell={
            "fontSize": "12px",
            "padding": "8px",
            "fontFamily": "sans-serif",
            "textOverflow": "ellipsis",
            "maxWidth": "200px",
        },
        style_header={"fontWeight": "600", "backgroundColor": "#F8F9FA"},
        style_data_conditional=[
            {"if": {"filter_query": '{churn_risk} = "High"'}, "backgroundColor": "#FEE2E2", "color": "#991B1B"}
        ],
        page_size=10,
    )

    return kpi_cards, alert_list, rev_fig, cat_fig, seg_fig, fc_fig, prod_tbl, churn_tbl


if __name__ == "__main__":
    print("Starting Amazon Analytics Dashboard at http://localhost:8050")
    app.run(debug=False, host="0.0.0.0", port=8050)
