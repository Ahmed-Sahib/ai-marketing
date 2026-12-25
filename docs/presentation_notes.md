# Five-minute presentation guide

**Opening (30 seconds).** Show the Agent workspace: enter a campaign name, select a product and budget, and click Build my campaign. The tool assembles an audience, copy, posters and fake responses in one workflow. It uses trained KMeans customer segmentation plus rules and templates. Advertising outcomes are a separate assumption-based simulation; no LLM or media API is connected.

**Data and groups (90 seconds).** Show the real UCI data source and cleaning audit. Explain missing IDs, excluded cancellations and gross retained purchase value. RFM means days since purchase, distinct invoices and total retained spend. Show the log/scaler/KMeans workflow, selected k and silhouette comparison. Segment names describe the groups after training.

**Audience (45 seconds).** Show the recommended UK group. Explain the equal-weight rank of frequency, spend and recent activity. The goal is retention, so recent frequent buyers are a sensible demonstration audience. Show the products popular among those customers. This is a heuristic, not a response prediction.

**Creative (45 seconds).** Show both posters and accompanying copy. The brand is fictional. Product text comes from the audience's historical purchases. The images are original geometric gift illustrations created with Pillow, not photographs of those products. No media API is connected.

**Simulation (60 seconds).** Show the default assumptions and generate a run. Budget/CPM determines impressions; binomial draws create clicks and orders. Change the seed to demonstrate random variation. Change an assumed CTR to demonstrate that better simulated performance can be imposed by the inputs. Show the SQLite run history and response download.

**Close (30 seconds).** The project is a reproducible prototype with source code, model, database, posters and report. It demonstrates the workflow; it does not establish real sales effects. A real test needs consented contacts, current product information and live randomization.

## Questions to prepare for

- **Why KMeans?** It is simple, reproducible and interpretable for numerical shopping features after scaling. It assumes Euclidean, roughly compact groups and can miss other structures.
- **Why no train/test accuracy?** This is unsupervised grouping without response labels. Silhouette measures separation, not future sales. Future-period and stability checks would improve validation.
- **Is this generative AI?** The machine-learning component is segmentation. Copy uses templates and graphics use Pillow, as specified. No LLM, Higgsfield or other media API is integrated.
- **Why these campaign rates?** They are illustrative assumptions, not calibrated benchmarks or learned probabilities. They are visible and editable.
- **Can you claim B wins?** No. Its default assumed CTR is higher by construction. The synthetic comparison cannot support a real-world winning-creative claim.
- **Can you run real ads to the audience?** No contact details or consent records are supplied; IDs are used only in the classroom simulation.
- **What is stored in SQLite?** Customer profiles, segment summaries, product and model evaluation tables, and campaign runs linked to per-customer/day fake response counts.
- **What would you improve?** Model stability checks, future-period evaluation, treatment of returns and wholesalers, real inventory, consented contact data and a real controlled experiment.
