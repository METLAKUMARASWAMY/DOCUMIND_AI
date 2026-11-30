import { Alert, Box, Button, TextField, Typography } from "@mui/material";
import { useMutation, useQuery } from "@tanstack/react-query";

import { api } from "../api/client";
import { ErrorState } from "../components/Feedback";
import { PageHeader } from "../components/PageHeader";
import { Link, useLocation, useNavigate } from "../router";
import "./supplierExplore.css";

const labels = { order: "Purchase order", invoice: "Invoice", receipt: "Goods receipt" };

export function SupplierExplorePage() {
  const { search } = useLocation();
  const navigate = useNavigate();
  const context = new URLSearchParams(search);
  const q = context.get("q") || "";
  const supplier = context.get("supplier") || "";
  const order = context.get("order") || "";
  const selected = context.get("edge") || "";
  const page = Math.max(1, Number(context.get("page")) || 1);
  function route(changes: Record<string, string>) {
    const parameters = new URLSearchParams(context);
    for (const [key, value] of Object.entries(changes)) {
      if (value) parameters.set(key, value);
      else parameters.delete(key);
    }
    return `/graph?${parameters}`;
  }

  const neighborhood = useQuery({
    queryKey: ["supplier-neighborhood", q, supplier, page],
    queryFn: () =>
      api.exploreSuppliers(
        new URLSearchParams(
          supplier ? { supplier, page: String(page) } : { q, page: String(page) },
        ),
      ),
    enabled: Boolean(q || supplier),
  });
  const branchPage = Math.max(1, Number(context.get("branchPage")) || 1);
  const branch = useQuery({
    queryKey: ["supplier-order", supplier, order, branchPage],
    queryFn: () =>
      api.exploreSuppliers(new URLSearchParams({ supplier, order, page: String(branchPage) })),
    enabled: Boolean(supplier && order),
  });
  const openCase = useMutation({
    mutationFn: (id: string) => api.procurementCase(id),
    onSuccess: (finding) => {
      const parameters = new URLSearchParams({
        version: String(finding.version),
        explore: context.toString(),
      });
      navigate(`/graph/case/${finding.invoice_id}?${parameters}`);
    },
  });
  const result = neighborhood.data;
  const edge = branch.data?.edges?.find((candidate) => candidate.document_id === selected);
  const paginate = (total: number, current: number, key: string) => (
    <Box className="supplier-actions">
      {current > 1 ? (
        <Button component={Link} to={route({ [key]: String(current - 1), edge: "" })}>
          Previous
        </Button>
      ) : null}
      {current * 12 < total ? (
        <Button component={Link} to={route({ [key]: String(current + 1), edge: "" })}>
          Next
        </Button>
      ) : null}
    </Box>
  );

  return (
    <Box className="page-stack supplier-explore">
      <PageHeader
        title="Knowledge graph"
        subtitle="Explore supplier relationships across documents."
        actions={
          <Button component={Link} to="/graph?mode=document">
            Document graph
          </Button>
        }
      />
      <Box
        component="form"
        className="surface supplier-search"
        onSubmit={(event: React.FormEvent<HTMLFormElement>) => {
          event.preventDefault();
          const query = String(new FormData(event.currentTarget).get("supplierQuery") || "").trim();
          navigate(`/graph?${new URLSearchParams(query ? { q: query } : {})}`);
        }}
      >
        <TextField
          key={q}
          name="supplierQuery"
          label="Supplier name or ID"
          defaultValue={q}
          size="small"
        />
        <Button type="submit" variant="contained">
          Search suppliers
        </Button>
      </Box>
      {neighborhood.error ? <ErrorState error={neighborhood.error} /> : null}
      {neighborhood.isFetching ? (
        <Typography role="status">Loading supplier relationships…</Typography>
      ) : null}
      {!supplier && result ? (
        <Box className="surface supplier-panel">
          <Typography variant="h2">Suppliers ({result.total})</Typography>
          {result.suppliers?.map((item) => (
            <Button
              key={item.id}
              component={Link}
              to={route({ supplier: item.id, page: "", order: "", edge: "" })}
            >
              {item.name} · {item.id} · {item.order_count}{" "}
              {item.order_count === 1 ? "order" : "orders"}
            </Button>
          ))}
          {result.total === 0 ? (
            <Typography>No suppliers matched an explicit identifier.</Typography>
          ) : null}
          {paginate(result.total, page, "page")}
        </Box>
      ) : null}
      {supplier && result?.supplier ? (
        <Box className="surface supplier-panel">
          <Typography variant="h2">{result.supplier.name}</Typography>
          <Typography>
            Supplier ID {result.supplier.id} · {result.total} order branches
          </Typography>
          {result.supplier.aliases.length > 1 ? (
            <Typography color="text.secondary">
              Observed names: {result.supplier.aliases.join(" · ")}
            </Typography>
          ) : null}
          <Box className="supplier-actions" aria-label="Order branches">
            {result.orders?.map((item) => (
              <Button
                key={item.reference}
                component={Link}
                variant="outlined"
                to={route({ order: item.reference, branchPage: "", edge: "" })}
                aria-current={order === item.reference ? "true" : undefined}
              >
                {item.reference} · {item.document_count} documents
              </Button>
            ))}
          </Box>
          {paginate(result.total, page, "page")}
          <Button
            component={Link}
            to={route({ supplier: "", order: "", edge: "", page: "", branchPage: "" })}
          >
            Back to supplier results
          </Button>
        </Box>
      ) : null}
      {branch.error ? <ErrorState error={branch.error} /> : null}
      {branch.data ? (
        <Box className="supplier-branch-grid">
          <Box className="surface supplier-panel" aria-label="Order documents">
            <Typography variant="h2">
              {order} · {branch.data.total} documents
            </Typography>
            {branch.data.edges?.map((item) => (
              <Box key={item.document_id} className="supplier-document">
                <Typography fontWeight={650}>
                  {labels[item.kind]} {item.reference}
                </Typography>
                <Button component={Link} to={route({ edge: item.document_id })}>
                  Inspect {item.reference} relationship
                </Button>
                {item.kind === "invoice" ? (
                  <Button
                    disabled={openCase.isPending}
                    onClick={() => openCase.mutate(item.document_id)}
                  >
                    Open {item.reference} case
                  </Button>
                ) : null}
              </Box>
            ))}
            {paginate(branch.data.total, branchPage, "branchPage")}
            {openCase.error ? <ErrorState error={openCase.error} /> : null}
          </Box>
          {edge ? (
            <Box className="surface supplier-panel" aria-label="Relationship evidence">
              <Typography variant="h2">{edge.reference} relationship</Typography>
              <Typography>
                Matched by exact supplier ID {supplier} and purchase order reference {order}.
              </Typography>
              <Typography color="text.secondary">
                Observed supplier name: {edge.observed_name}
              </Typography>
              {edge.evidence.map((source) => (
                <Box key={source.evidence_id} className="supplier-document">
                  <Typography>{source.source_text}</Typography>
                  <Typography variant="caption">
                    {source.filename} · Page {source.page_number} · Version{" "}
                    {source.document_version}
                  </Typography>
                  <Button
                    onClick={() =>
                      navigate(`/documents/${source.document_id}`, { state: { citation: source } })
                    }
                  >
                    Open {source.source_text.split(":")[0]} source
                  </Button>
                </Box>
              ))}
            </Box>
          ) : null}
        </Box>
      ) : null}
      {!q && !supplier ? (
        <Alert severity="info">
          Search by supplier name or identifier to see its order branches.
        </Alert>
      ) : null}
    </Box>
  );
}
