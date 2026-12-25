"""Retail Studio: inspect trained segments, creative concepts and fake campaigns."""
from dataclasses import asdict
import io
import json
from pathlib import Path
import zipfile

import pandas as pd
import plotly.express as px
import streamlit as st

from src.data import ARTIFACTS, ROOT
from src.simulation import Assumptions, simulate
from src.storage import campaign_history, save_campaign
from src.agent import CampaignBrief, campaign_bundle, run_marketing_agent

st.set_page_config(page_title="Marketing Agent Studio | Brief to campaign", page_icon="◈", layout="wide")
st.markdown("""<style>
.block-container {max-width:1450px;padding-top:2.4rem;padding-bottom:3rem;}
h1 {letter-spacing:-.045em;font-size:3rem!important;}
h2 {letter-spacing:-.025em;}
[data-testid="stMetric"] {background:white;border:1px solid #DCE5EF;border-radius:16px;padding:20px;}
[data-testid="stMetricLabel"] {color:#526477;}
[data-testid="stSidebar"] {border-right:1px solid #DFE7F0;}
.eyebrow {font-size:.83rem;letter-spacing:.15em;font-weight:700;color:#167D8D;margin-bottom:8px;}
.intro {font-size:1.1rem;color:#526477;max-width:760px;line-height:1.6;margin-bottom:24px;}
</style>""", unsafe_allow_html=True)


@st.cache_data
def load_artifacts(stamp):
    metadata = json.loads((ARTIFACTS / "metadata.json").read_text(encoding="utf-8"))
    tables = {name: pd.read_csv(ARTIFACTS / f"{name}.csv", dtype={"CustomerID": str})
              for name in ["customers", "segments", "model_evaluation", "audience", "products", "campaign_summary", "campaign_daily"]}
    copy = json.loads((ARTIFACTS / "ad_copy.json").read_text(encoding="utf-8"))
    return metadata, tables, copy


def chart(fig):
    fig.update_layout(font={"family": "Arial", "size": 14, "color": "#152B42"},
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      margin={"l": 10, "r": 20, "t": 35, "b": 20}, legend_title_text="")
    st.plotly_chart(fig, width="stretch")


def csv_download(label, frame, name):
    st.download_button(label, frame.to_csv(index=False).encode("utf-8"), name, "text/csv")


def export_bundle():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for file in ARTIFACTS.iterdir():
            if file.is_file() and file.suffix in {".csv", ".json", ".png", ".md"}:
                archive.write(file, f"artifacts/{file.name}")
        archive.write(ROOT / "docs" / "assignment_report.md", "docs/assignment_report.md")
    return buffer.getvalue()


if not (ARTIFACTS / "metadata.json").exists():
    st.title("Marketing Agent Studio")
    st.info("Build the assignment artifacts once, then refresh this page.")
    st.code("python run_pipeline.py")
    st.stop()

m, t, copy = load_artifacts((ARTIFACTS / "metadata.json").stat().st_mtime_ns)
recommendation = m["recommendation"]

with st.sidebar:
    st.markdown("### ◈ Marketing Agent")
    st.caption("BRIEF TO CAMPAIGN")
    st.divider()
    page = st.radio("Workspace", ["Agent workspace", "Overview", "Customer segments", "Audience & products", "Creative studio", "Campaign simulator", "Report & exports"], label_visibility="collapsed")
    st.divider()
    st.markdown("**UCI Online Retail**")
    st.caption(f"Historical purchases · {m['date_range'][0][:10]} to {m['date_range'][1][:10]}")
    st.caption("KMeans · RFM · SQLite\n\nCopy templates · Pillow · Streamlit")
    st.info("Campaign responses are synthetic. All rates are chosen assumptions.")

titles = {
    "Agent workspace": ("YOUR MARKETING WORKFLOW", "One brief. A complete campaign concept.", "Choose a product and budget. The agent assembles the recommended audience, advertising copy, posters and a synthetic campaign scenario."),
    "Overview": ("FROM DATA TO DECISIONS", "A more thoughtful campaign.", "Explore shopping habits, choose an audience and turn the insight into a testable campaign concept."),
    "Customer segments": ("UNDERSTAND THE CUSTOMERS", "Shopping habits, in focus.", "Customer groups learned from recency, purchase frequency and gross merchandise spend."),
    "Audience & products": ("CHOOSE WHO AND WHAT", "A clear audience. A relevant edit.", "A transparent retention heuristic links customer behaviour to historically popular products."),
    "Creative studio": ("TURN INSIGHT INTO CREATIVE", "Small finds. Big possibilities.", "Two template-based concepts and original Pillow artwork for a fictional gifting brand."),
    "Campaign simulator": ("EXPLORE A SYNTHETIC SCENARIO", "What could a test look like?", "Choose the assumptions, generate fake responses and inspect the arithmetic. These are not sales predictions."),
    "Report & exports": ("THE COMPLETE ASSIGNMENT", "Ready to inspect and explain.", "Read the methodology, download the artifacts and trace the work from the source workbook to the simulated results."),
}
eyebrow, title, intro = titles[page]
st.markdown(f'<div class="eyebrow">{eyebrow}</div>', unsafe_allow_html=True)
st.title(title)
st.markdown(f'<div class="intro">{intro}</div>', unsafe_allow_html=True)

if page == "Agent workspace":
    st.caption("TRAINED CUSTOMER SEGMENTATION · RULES-BASED PLANNING · TEMPLATE COPY · PILLOW GRAPHICS")
    left, right = st.columns([1.45, 1], gap="large")
    with left:
        with st.form("agent_brief"):
            st.subheader("Your campaign brief")
            name = st.text_input("Campaign name", value="The Thoughtful Gift Edit", max_chars=100)
            products = t["products"].copy()
            codes = products["StockCode"].astype(str).tolist()
            descriptions = dict(zip(codes, products["Description"]))
            product_code = st.selectbox("Featured product from the audience's favourites", codes, format_func=lambda code: descriptions[code])
            st.caption("Objective: repeat purchases · Market: United Kingdom · Audience: recommended RFM/KMeans group")
            a, b = st.columns(2)
            agent_budget = a.number_input("Campaign budget (£)", 0.0, 10000.0, 300.0, 25.0)
            agent_days = b.number_input("Campaign duration (days)", 1, 90, 7)
            with st.expander("Synthetic response assumptions"):
                a, b = st.columns(2)
                agent_cpm = a.number_input("Assumed CPM (£)", 1.0, 100.0, 6.0, 1.0)
                agent_value = b.number_input("Assumed order value (£)", 0.0, 1000.0, 30.0, 5.0)
                a, b = st.columns(2)
                agent_ctr_a = a.slider("Assumed concept A CTR (%)", 0.0, 20.0, 2.0, .1)
                agent_ctr_b = b.slider("Assumed concept B CTR (%)", 0.0, 20.0, 2.5, .1)
                agent_cvr = st.slider("Assumed order probability per click (%)", 0.0, 50.0, 4.0, .5)
                agent_seed = st.number_input("Scenario seed", 0, 4294967295, 42)
            build = st.form_submit_button("Build my campaign", type="primary")
    with right:
        st.subheader("The agent's toolkit")
        st.markdown("**Audience analyst**  \nUses the trained customer groups and an explicit retention ranking.")
        st.markdown("**Copy & design assistant**  \nBuilds two product-led text concepts and original illustrated posters.")
        st.markdown("**Campaign simulator**  \nGenerates fake responses from your visible assumptions and saves the run.")
        st.info("This workflow combines a trained clustering model with rules and templates. No language model, media API or ad platform is connected.")
    if build:
        try:
            with st.spinner("Assembling your campaign concept..."):
                assumptions = Assumptions(agent_budget, agent_cpm, agent_ctr_a / 100, agent_ctr_b / 100,
                                          agent_cvr / 100, agent_value, agent_days, agent_seed)
                result = run_marketing_agent(t["audience"], products, recommendation,
                                            CampaignBrief(name, product_code), assumptions,
                                            ARTIFACTS / "agent_runs", ARTIFACTS / "retail.sqlite")
                st.session_state["agent_result"] = result
        except ValueError as exc:
            st.error(str(exc))
    if "agent_result" in st.session_state:
        plan, folder, summary = st.session_state["agent_result"]
        st.divider()
        st.subheader(plan["brief"]["name"])
        st.success("Your campaign concept is ready. No real advertising was sent.")
        st.write(f"**Audience:** {plan['recommendation']['segment']} · {plan['recommendation']['size']:,} UK customer IDs")
        st.caption(f"Saved campaign ID: {plan['run_id']}")
        with st.expander("Inspect what the agent did"):
            for step in plan["steps"]:
                st.write(f"✓ {step}")
            st.json(plan["assumptions"])
        cols = st.columns(2, gap="large")
        for col, concept in zip(cols, plan["copy"]):
            with col:
                st.image(str(folder / f"poster_{concept['variant']}.png"), width="stretch")
                st.markdown(f"**Concept {concept['variant']}**")
                st.write(concept["body"])
                st.caption(f"CTA: {concept['cta']}")
        st.markdown("#### Synthetic campaign scenario")
        st.dataframe(summary, hide_index=True, width="stretch")
        st.caption("Every outcome in this table is generated from chosen probabilities. Higher assumed rates can produce better results by construction. No real creative winner can be inferred.")
        st.download_button("Download this complete campaign", campaign_bundle(folder), "my_marketing_campaign.zip", "application/zip", type="primary")
    else:
        st.caption("Each run produces a campaign plan, audience CSV, two posters, ad copy, fake responses and a results summary. All campaign outcomes are synthetic.")

elif page == "Overview":
    cols = st.columns(4)
    for col, label, value in zip(cols, ["Customers grouped", "Learned segments", "Suggested UK audience", "Selected silhouette"],
                                  [f"{m['customers']:,}", m["selected_k"], f"{recommendation['size']:,}", f"{m['silhouette']:.3f}"]):
        col.metric(label, value)
    left, right = st.columns([1.4, 1], gap="large")
    with left:
        st.subheader("The journey from purchase to concept")
        for heading, detail in [
            ("Understand", "Clean real transactions and learn RFM customer groups with KMeans."),
            ("Choose", f"Recommend {recommendation['segment']} in the UK using an explicit ranking rule."),
            ("Create", "Pair popular products with two advertising concepts and original gift illustrations."),
            ("Explore", "Simulate impressions, clicks and orders with editable probabilities and a fixed seed."),
        ]:
            with st.container(border=True):
                st.markdown(f"**{heading}**")
                st.write(detail)
    with right:
        st.subheader("Customer mix")
        chart(px.pie(t["segments"], values="customers", names="segment", hole=.65,
                     color_discrete_sequence=["#167D8D", "#4257C8", "#E6AD7B", "#83AFA8", "#75849A", "#D5A4B1"]))
        st.caption("Segments describe the retained purchase history. Their names are assigned after model training.")
    st.info("Scope: a classroom prototype using historical data. No ads are delivered, no contact information is available, and no external media API is connected.")

elif page == "Customer segments":
    st.subheader("RFM landscape")
    log_axes = st.toggle("Use logarithmic axes", value=True)
    fig = px.scatter(t["customers"], x="frequency", y="monetary", color="segment",
                     hover_data=["CustomerID", "recency", "country"], opacity=.6,
                     log_x=log_axes, log_y=log_axes,
                     labels={"frequency": "Distinct purchase invoices", "monetary": "Gross purchase value (£)"},
                     color_discrete_sequence=["#167D8D", "#4257C8", "#BF7746", "#83AFA8", "#75849A", "#D5A4B1"])
    chart(fig)
    st.caption("Recency is included in model fitting and in the hover details. Spend excludes refunds, fees and cancellations.")
    st.subheader("Segment profiles")
    st.caption("Recency, frequency and monetary values below are medians. Total revenue is a sum of retained positive purchases.")
    st.dataframe(t["segments"], hide_index=True, width="stretch")
    with st.expander("How was the cluster count chosen?", expanded=True):
        st.write("log1p(RFM) → StandardScaler → KMeans; seed 42, 20 initializations. Choose k from 2–6 by the highest sampled silhouette score.")
        chart(px.line(t["model_evaluation"], x="k", y="silhouette", markers=True,
                      labels={"k": "Number of clusters", "silhouette": "Sampled silhouette score"}))
        st.caption("Internal geometric validation only. There is no response target, supervised accuracy score or evidence of campaign lift.")
    with st.expander("Data cleaning audit"):
        st.dataframe(pd.DataFrame(m["audit"].items(), columns=["Step", "Rows"]), hide_index=True)
        st.caption("Exclusions are sequential and mutually exclusive; raw and clean rows are totals. Monetary values represent gross retained merchandise purchases.")

elif page == "Audience & products":
    st.subheader(recommendation["segment"])
    c1, c2, c3 = st.columns(3)
    c1.metric("Eligible customers", f"{len(t['audience']):,}")
    c2.metric("Median days since purchase", f"{t['audience']['recency'].median():.0f}")
    c3.metric("Median purchase value", f"£{t['audience']['monetary'].median():,.0f}")
    st.write(recommendation["objective"])
    st.write(recommendation["rationale"])
    with st.expander("Inspect the audience ranking"):
        st.dataframe(pd.DataFrame(recommendation["ranking"]).sort_values("priority_score", ascending=False), hide_index=True)
    st.subheader("The product edit")
    chart(px.bar(t["products"].head(7).sort_values("buyers"), x="buyers", y="Description", orientation="h",
                 labels={"buyers": "Distinct audience buyers", "Description": ""}, color_discrete_sequence=["#167D8D"]))
    st.dataframe(t["products"], hide_index=True, width="stretch")
    st.caption("Ranked by distinct audience buyers, then gross retained revenue. Historical popularity does not imply current stock or future demand.")
    st.info(recommendation["eligibility"])
    csv_download("Download analytical audience", t["audience"], "classroom_audience.csv")

elif page == "Creative studio":
    st.caption("FICTIONAL BRAND · THE LITTLE FINDS CO. · 1080 × 1350 PNG")
    cols = st.columns(2, gap="large")
    for col, creative in zip(cols, copy):
        with col:
            st.markdown(f"### Concept {creative['variant']} · {creative['tone']}")
            st.image(str(ARTIFACTS / f"poster_{creative['variant']}.png"), width="stretch")
            st.markdown(f"**{creative['headline'].replace(chr(10), ' ')}**")
            st.write(creative["body"])
            st.write(f"**Call to action:** {creative['cta']}")
            st.download_button(f"Download poster {creative['variant']}",
                               (ARTIFACTS / f"poster_{creative['variant']}.png").read_bytes(),
                               f"poster_{creative['variant']}.png", "image/png")
    st.caption("Artwork is an original geometric illustration drawn with Pillow. It is not a product photograph. Text uses explicit templates; Higgsfield and other media APIs are not connected.")

elif page == "Campaign simulator":
    st.warning("All responses below are fake. The model does not predict clicks, purchases or sales. The A/B rates are assumptions you choose.")
    with st.form("simulation"):
        st.subheader("Set the scenario")
        c1, c2, c3 = st.columns(3)
        budget = c1.number_input("Total budget (£)", min_value=0.0, max_value=10000.0, value=300.0, step=25.0)
        cpm = c2.number_input("Cost per 1,000 impressions (£)", min_value=1.0, value=6.0, step=1.0)
        days = c3.number_input("Duration (days)", min_value=1, max_value=90, value=7)
        c1, c2, c3 = st.columns(3)
        ctr_a = c1.slider("Assumed CTR A (%)", 0.0, 20.0, 2.0, .1)
        ctr_b = c2.slider("Assumed CTR B (%)", 0.0, 20.0, 2.5, .1)
        cvr = c3.slider("Assumed orders per click (%)", 0.0, 50.0, 4.0, .5)
        c1, c2 = st.columns(2)
        order_value = c1.number_input("Assumed order value (£)", min_value=0.0, value=30.0, step=5.0)
        seed = c2.number_input("Random seed", min_value=0, max_value=4294967295, value=42)
        submit = st.form_submit_button("Generate fake campaign responses", type="primary")
    if submit:
        assumptions = Assumptions(budget, cpm, ctr_a / 100, ctr_b / 100, cvr / 100, order_value, days, seed)
        try:
            responses, daily, summary = simulate(t["audience"], assumptions)
            run_id = save_campaign(ARTIFACTS / "retail.sqlite", assumptions, recommendation, responses, summary)
            st.session_state["campaign"] = (responses, daily, summary, asdict(assumptions), run_id)
        except ValueError as exc:
            st.error(str(exc))
    if "campaign" in st.session_state:
        responses, daily, summary, used, run_id = st.session_state["campaign"]
        st.success("Generated and saved a synthetic run to SQLite.")
        st.caption(f"Run ID: {run_id}")
        st.caption(f"Displayed run assumptions: {json.dumps(used)}")
    else:
        summary, daily = t["campaign_summary"], t["campaign_daily"]
        responses = None
        st.caption("Showing the saved default scenario: £300 budget, £6 CPM, 7 days, CTR A 2%, CTR B 2.5%, orders/click 4%, £30 order value, seed 42. Submit the form to save a new run.")
    cols = st.columns(4)
    for col, label, value in zip(cols, ["Synthetic impressions", "Synthetic clicks", "Synthetic orders", "Simulated revenue"],
                                  [f"{summary.impressions.sum():,}", f"{summary.clicks.sum():,}", f"{summary.orders.sum():,}", f"£{summary.simulated_revenue.sum():,.0f}"]):
        col.metric(label, value)
    chart(px.line(daily, x="day", y="clicks", color="variant", markers=True,
                  labels={"day": "Scenario day", "clicks": "Synthetic clicks"}, color_discrete_sequence=["#167D8D", "#4257C8"]))
    st.subheader("Synthetic A/B comparison")
    st.dataframe(summary, hide_index=True, width="stretch")
    st.caption("Rates are fractions. Undefined ratios are blank. ROAS = simulated revenue / spend, not profit. Different assumed CTRs can create different outcomes by construction; this cannot establish a real winner.")
    csv_download("Download displayed campaign summary", summary, "synthetic_summary.csv")
    if responses is not None:
        with st.expander("Inspect fake customer responses"):
            st.dataframe(responses.head(100), hide_index=True)
            csv_download("Download all displayed fake responses", responses, "synthetic_responses.csv")
    else:
        st.download_button("Download default fake responses", (ARTIFACTS / "synthetic_responses.csv").read_bytes(), "synthetic_responses.csv", "text/csv")
    with st.expander("Saved simulation history"):
        st.dataframe(campaign_history(ARTIFACTS / "retail.sqlite"), hide_index=True, width="stretch")

elif page == "Report & exports":
    st.subheader("Submission files")
    st.download_button("Download default analysis bundle", export_bundle(), "retail_analysis.zip", "application/zip", type="primary")
    st.caption("Includes the default report, posters, copy, metadata and CSV exports. Interactive campaign runs are stored separately in the SQLite history.")
    st.download_button("Download assignment report", (ROOT / "docs" / "assignment_report.md").read_bytes(), "assignment_report.md", "text/markdown")
    with st.expander("Read the full report", expanded=False):
        report = (ROOT / "docs" / "assignment_report.md").read_text(encoding="utf-8")
        report = "\n".join(line for line in report.splitlines() if not line.startswith("!["))
        st.markdown(report)
    st.subheader("Provenance & implementation")
    st.markdown("Dataset: [Daqing Chen, UCI Online Retail (2015)](https://archive.ics.uci.edu/dataset/352/online-retail) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)")
    st.code("python run_pipeline.py\npython -m unittest discover -s tests -v\npython -m streamlit run app.py", language="bash")
    st.json({"snapshot": m["snapshot"], "features": m["features"], "selected_k": m["selected_k"],
             "source_sha256": m["source_sha256"], "package_versions": m["versions"]})
