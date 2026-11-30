import { Alert, Box, Button, Dialog, Typography, useMediaQuery } from "@mui/material";
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { api } from "../api/client";
import { ErrorState } from "../components/Feedback";
import { PageHeader } from "../components/PageHeader";
import { Link, useLocation, useNavigate, useParams } from "../router";
import type { ProcurementRow } from "../types/api";
import "./procurementCase.css";

const roles = { order: "Purchase order", invoice: "Invoice", receipt: "Goods receipt" };
const quantities = { order: "ordered", invoice: "billed", receipt: "received" };
const relationships = {
  order: "sets the ordered quantity",
  invoice: "sets the billed quantity",
  receipt: "documents quantity received",
};

export function ProcurementCasePage() {
  const { invoiceId = "" } = useParams();
  const { search } = useLocation();
  const params = new URLSearchParams(search);
  const version = params.get("version") || undefined;
  const rowKey = params.get("row");
  const exploreContext = params.get("explore");
  const exploreUrl = exploreContext ? `/graph?${new URLSearchParams(exploreContext)}` : "/graph";
  const navigate = useNavigate();
  const narrow = useMediaQuery("(max-width: 800px)");
  const [showFinding, setShowFinding] = useState(false);
  const query = useQuery({
    queryKey: ["procurement-case", invoiceId, version],
    queryFn: () => api.procurementCase(invoiceId, version),
    refetchInterval: 5000,
  });
  const finding = query.data;
  if (query.error) return <ErrorState error={query.error} />;
  if (!finding) return <Typography role="status">Loading procurement case…</Typography>;

  const row = finding.rows.find((item) => item.row_id === rowKey);
  const findingUrl = (number?: number, source?: ProcurementRow) => {
    const query = new URLSearchParams();
    if (number) query.set("version", String(number));
    if (source) query.set("row", source.row_id);
    if (exploreContext) query.set("explore", exploreContext);
    return `/graph/case/${invoiceId}${query.size ? `?${query}` : ""}`;
  };
  const close = () => {
    setShowFinding(false);
    if (rowKey) navigate(findingUrl(finding.version), { replace: true });
  };

  const inspector = (
    <Box className="procurement-inspector" aria-label="Case evidence">
      {narrow ? <Button onClick={close}>Close evidence</Button> : null}
      {row ? (
        <>
          <Typography variant="h2" id="procurement-evidence-title">
            {roles[row.kind]} {row.reference}
          </Typography>
          <Typography>
            This source {relationships[row.kind]}. Matched by supplier ID {finding.supplier_id},
            purchase order {finding.purchase_order}, item {row.item}, and unit {row.unit}.
          </Typography>
          <Typography color="text.secondary">
            {row.filename} · Page {row.page_number} · Document version {row.document_version}
          </Typography>
          <Typography component="blockquote" className="procurement-source">
            {row.source_text}
          </Typography>
          <Button
            onClick={() =>
              navigate(`/documents/${row.document_id}`, {
                state: { citation: { ...row, evidence_id: row.row_id } },
              })
            }
          >
            Open source page
          </Button>
          <Button
            onClick={() => {
              setShowFinding(true);
              navigate(findingUrl(finding.version), { replace: true });
            }}
          >
            Show finding
          </Button>
        </>
      ) : (
        <>
          <Typography variant="h2" id="procurement-evidence-title">
            Finding details
          </Typography>
          {finding.formula ? (
            <Typography className="procurement-formula">{finding.formula}</Typography>
          ) : (
            finding.issues.map((issue) => (
              <Alert key={issue} severity="warning">
                {issue}
              </Alert>
            ))
          )}
          {finding.formula ? (
            <Typography color="text.secondary">
              {finding.unit} · {finding.currency} · {finding.rule}
            </Typography>
          ) : null}
          <Typography variant="h3">Source rows</Typography>
          <ul className="procurement-list">
            {finding.rows.map((item) => (
              <li key={item.row_id}>
                <Link to={findingUrl(finding.version, item)}>
                  {roles[item.kind]} {item.reference} · Page {item.page_number}
                </Link>
              </li>
            ))}
          </ul>
          <Typography variant="h3">Reviewer decisions</Typography>
          {finding.decisions.length ? (
            finding.decisions.map((decision) => (
              <Box key={`${decision.timestamp}-${decision.status}`}>
                <Typography>
                  {decision.status} {decision.comment}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  {decision.actor} · {decision.timestamp}
                </Typography>
              </Box>
            ))
          ) : (
            <Typography color="text.secondary">No decision recorded for this version.</Typography>
          )}
        </>
      )}
    </Box>
  );
  const headline =
    finding.state === "open"
      ? `${finding.excess} units above documented receipts`
      : finding.state === "cleared"
        ? "Quantity discrepancy cleared"
        : "Match needs review";

  return (
    <Box className="page-stack procurement-case">
      <PageHeader
        title="Procurement case"
        subtitle={`${finding.invoice_number} · ${finding.purchase_order}`}
        actions={
          <>
            {finding.review_id ? (
              <Button
                component={Link}
                to={`/reviews/${finding.review_id}?finding=${finding.version}`}
              >
                Back to Review
              </Button>
            ) : null}
            <Button component={Link} to={exploreUrl}>
              Explore View
            </Button>
          </>
        }
      />
      <Box className="procurement-history" aria-label="Finding history">
        <Typography>Finding version {finding.version}</Typography>
        {finding.versions
          .filter((number) => number !== finding.version)
          .map((number) => (
            <Button key={number} component={Link} to={findingUrl(number)}>
              Version {number}
              {number === finding.current_version ? " (current)" : ""}
            </Button>
          ))}
        <Button component={Link} to={findingUrl()}>
          Latest finding
        </Button>
      </Box>
      <Box className="procurement-workspace">
        <Box className="surface procurement-graph" aria-label="Procurement relationships">
          <Box className="procurement-totals">
            <span>
              <strong>{finding.ordered ?? "Unknown"}</strong> ordered
            </span>
            <span>
              <strong>{finding.received ?? "Unknown"}</strong> documented received
            </span>
            <span>
              <strong>{finding.billed ?? "Unknown"}</strong> billed
            </span>
          </Box>
          <Box className="procurement-flow">
            <Box className="procurement-relationships">
              {finding.rows.map((item) => (
                <Box key={item.row_id} className="procurement-edge">
                  <Box className="procurement-node">
                    <Typography fontWeight={650}>
                      {roles[item.kind]} {item.reference}
                    </Typography>
                    <Typography color="text.secondary">
                      {item.quantity} {item.unit} {quantities[item.kind]}
                    </Typography>
                  </Box>
                  <Button
                    className="procurement-link"
                    aria-label={`${item.reference} ${relationships[item.kind]}`}
                    onClick={() => navigate(findingUrl(finding.version, item))}
                  >
                    {relationships[item.kind]}{" "}
                    <span aria-hidden="true">
                      →<span className="procurement-edge-target"> finding</span>
                    </span>
                  </Button>
                </Box>
              ))}
            </Box>
            <Button
              className={`procurement-finding ${finding.state}`}
              variant="outlined"
              onClick={() => {
                setShowFinding(true);
                if (rowKey) navigate(findingUrl(finding.version), { replace: true });
              }}
            >
              <span>{headline}</span>
              {finding.exposure ? (
                <strong>
                  {finding.currency} {finding.exposure} pre-tax
                </strong>
              ) : null}
            </Button>
          </Box>
          <details>
            <summary>Case identifiers</summary>
            <Typography>Supplier ID {finding.supplier_id}</Typography>
            <Typography>Rule {finding.rule}</Typography>
          </details>
        </Box>
        {narrow ? (
          <Dialog
            aria-labelledby="procurement-evidence-title"
            transitionDuration={0}
            open={Boolean(showFinding || rowKey)}
            onClose={close}
            slotProps={{
              container: { sx: { alignItems: "flex-end" } },
              paper: {
                sx: { m: 0, width: "100%", maxWidth: "none", borderRadius: "12px 12px 0 0" },
              },
            }}
          >
            {inspector}
          </Dialog>
        ) : (
          inspector
        )}
      </Box>
    </Box>
  );
}
