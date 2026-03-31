import { Badge } from "@/components/ui/badge";

const getTone = (status = "") => {
  const normalized = String(status).toLowerCase();

  if (
    normalized.includes("urgent") ||
    normalized.includes("emergency") ||
    normalized.includes("rejected") ||
    normalized.includes("cancelled")
  ) {
    return "status-pill-red";
  }

  if (
    normalized.includes("approved") ||
    normalized.includes("healthy") ||
    normalized.includes("available") ||
    normalized.includes("confirmed") ||
    normalized.includes("completed") ||
    normalized.includes("payment") ||
    normalized.includes("captured") ||
    normalized.includes("pro")
  ) {
    return "status-pill-green";
  }

  return "status-pill-yellow";
};

const StatusBadge = ({ status }) => {
  const tone = getTone(status);
  return <Badge className={`status-pill ${tone}`}>{status || "unknown"}</Badge>;
};

export default StatusBadge;
