# Axxx Drop 0.1.0
Phase-one local business automation foundation for an owner-operated Shopify launch. It is not a Shopify store. Empty data on first run (no fabricated product or supplier research). No live account actions, purchases, emails, or ad spend are performed.

## Termux / Ubuntu
```bash
unzip AxxxDrop-0.1.0.zip
cd AxxxDrop
bash install.sh
bash start.sh
```
Requires Python 3.10+, pip, venv and unzip. On Termux: pkg install python unzip. Ubuntu: sudo apt install python3 python3-venv unzip. Open http://127.0.0.1:8782. Enter a private 12+ character password when starting. Use a private application directory. Ctrl+C stops the foreground server. PORT can override the port. Use AXXX_DATA for a custom private data directory. Set AXXX_PASSWORD privately (never commit it); changing that password does not invalidate existing sessions unless session.key is also rotated while stopped.

## Operate
1. Record niche, competitor, product and supplier evidence, including a source URL and evidence notes. Compare actual supplier price, delivery, refund and sample terms. Do not treat a product as a guaranteed winner.
2. Create a product candidate with actual cost, shipping per order, sale price, estimated acquisition cost, payment percent and fixed fee. Profit is sale price minus these costs. Margin is profit / sale price, excluding taxes, overhead, refunds, chargebacks and currency conversion.
3. Review source rights and safety, then approve the product for export. Export yields a Shopify-style CSV with draft status and no published items. Compare columns with a freshly exported Shopify template before importing; validate a single row in an owner-controlled development store and ensure existing handles are not overwritten. No variants, images or inventory synchronization in this MVP.
4. Track order reference and fulfilment manually; no supplier orders are placed. The tracker is not an order import or fulfilment API; shipping and delivery are manual states.
5. Complete launch checklist only with actual evidence. The status API always reports live store verification as false.

## n8n (optional, untested runtime)
Import workflows/store-readiness.json and approved-draft-catalog.json via n8n's Import JSON. Configure an HTTP Header Auth credential with name Authorization and value Bearer YOUR_SECRET. Start the app with AXXX_API_KEY set to a private random token. Set the node URL to the private reachable application address; localhost works only when n8n shares the host/network. Workflows are inactive/manual by default. Run readiness and verify JSON. Catalog workflow downloads CSV from private API. No credential is embedded. Do not expose the local app to public internet. n8n workflow JSON syntax is validated; import/run requires the owner's n8n instance and is untested.

## Next phases (not included in this package)
- Research and verify actual products, suppliers and competition for agreed country/niche; sample approvals.
- Shopify development store, original theme design, product photography and content, listings, domain.
- Owner merchant verification; taxes and legal policies; gateway test, shipping rules, fulfilment app and test order.
- Consent-aware email automation, analytics, Meta events, tracking verification and ad infrastructure.
- Security hardening, backup/restore, audit and owner walkthrough before live store handover.
Shopify CSV references:
https://help.shopify.com/en/manual/products/import-export/using-csv
https://help.shopify.com/en/manual/products/import-export/import-products
n8n import docs: https://docs.n8n.io/workflows/export-import

## Verification
Local Linux/Python 3.12 integration test checked authenticated readiness, research recording, product draft approval, CSV, margin calculation, order and checklist operations. Run .venv/bin/python -m unittest discover -s tests -v. Browser UI, Termux installation, Shopify import and n8n runtime were not tested. This local prototype uses SQLite, session auth and CSRF; before public use add login throttling, session revocation, TLS, reverse proxy, privacy safeguards and independent security review. To backup, stop the app and copy the private data directory; never share its secrets or DB.
