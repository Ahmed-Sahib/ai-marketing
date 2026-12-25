"""One-click marketing workflow combining the project's individual capabilities."""
from dataclasses import asdict, dataclass
import io
import json
from pathlib import Path
import zipfile

from src.creative import build_copy, draw_poster
from src.simulation import simulate
from src.storage import save_campaign


@dataclass(frozen=True)
class CampaignBrief:
    name: str
    product_code: str


def run_marketing_agent(audience, products, recommendation, brief, assumptions, output_root, database):
    if not brief.name.strip():
        raise ValueError("Give the campaign a name.")
    featured = products[products["StockCode"].astype(str).eq(str(brief.product_code))]
    if featured.empty:
        raise ValueError("Choose a featured product from the recommended audience's product list.")
    # The selected historical product is placed first for the copy templates.
    selected = featured.head(1)
    copy = build_copy(recommendation, selected)
    responses, daily, summary = simulate(audience, assumptions)
    stored_recommendation = {**recommendation, "campaign_name": brief.name.strip(),
                             "featured_product": selected.iloc[0]["Description"]}
    run_id = save_campaign(database, assumptions, stored_recommendation, responses, summary)
    folder = Path(output_root) / run_id
    folder.mkdir(parents=True, exist_ok=True)
    for item in copy:
        draw_poster(item, folder / f"poster_{item['variant']}.png")
    for name, frame in [("audience", audience), ("featured_product", selected), ("synthetic_responses", responses),
                        ("campaign_daily", daily), ("campaign_summary", summary)]:
        frame.to_csv(folder / f"{name}.csv", index=False)
    plan = {"run_id": run_id, "brief": asdict(brief), "recommendation": stored_recommendation,
            "assumptions": asdict(assumptions), "copy": copy,
            "steps": [
                "Selected the recommended UK audience from the trained RFM/KMeans segments.",
                "Used the featured product chosen from that audience's historical favourites.",
                "Filled two explicit advertising text templates.",
                "Drew two original 1080 × 1350 concept posters with Pillow.",
                "Generated fake impressions, clicks and orders from the chosen assumptions.",
                "Saved assumptions and synthetic responses to SQLite and exported the campaign files.",
            ],
            "scope": "Rules-based marketing workflow. KMeans is trained; copy is templated; responses are synthetic. No LLM, media API or advertising platform is connected."}
    (folder / "campaign_plan.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    lines = [f"# {brief.name.strip()}", "", f"Campaign ID: `{run_id}`", "", "## Audience", "",
             f"{recommendation['segment']} · {recommendation['country']} · {len(audience):,} historical customer IDs.",
             "", recommendation["rationale"], "", "## Featured product", "",
             str(selected.iloc[0]["Description"]), "", "## Advertising concepts", ""]
    for item in copy:
        lines += [f"### Variant {item['variant']}", "", item["headline"].replace("\n", " "), "",
                  item["body"], "", f"CTA: {item['cta']}", "", f"![Poster {item['variant']}](poster_{item['variant']}.png)", ""]
    lines += ["## Synthetic campaign assumptions", "", "```json", json.dumps(asdict(assumptions), indent=2), "```", "",
              "See campaign_summary.csv for synthetic outcomes and synthetic_responses.csv for all fake responses.", "",
              "## Workflow scope", "", plan["scope"], "", "No real campaign was sent. Contact information and marketing permission are unavailable. Product stock is unverified."]
    (folder / "campaign_plan.md").write_text("\n".join(lines), encoding="utf-8")
    return plan, folder, summary


def campaign_bundle(folder):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for file in sorted(Path(folder).iterdir()):
            if file.is_file():
                archive.write(file, file.name)
    return buffer.getvalue()
