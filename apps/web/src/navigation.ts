import {
  Activity,
  Bell,
  Boxes,
  BrainCircuit,
  ChartNoAxesCombined,
  Clock3,
  FileChartColumn,
  FileUp,
  FlaskConical,
  FolderKanban,
  House,
  KeyRound,
  ListTree,
  Network,
  Package,
  Plug,
  ScanLine,
  Settings,
  ShieldAlert,
  ShieldCheck,
  Wrench,
  Zap,
} from "lucide-react";

export const navigation = [
  {
    group: "overview",
    items: [
      { key: "overview", path: "/", icon: House },
      { key: "status", path: "/status", icon: Activity },
    ],
  },
  {
    group: "inventory",
    items: [
      { key: "assets", path: "/assets", icon: Boxes },
      { key: "projects", path: "/projects", icon: FolderKanban },
    ],
  },
  {
    group: "analysis",
    items: [
      { key: "scans", path: "/scans", icon: ScanLine },
      { key: "imports", path: "/imports", icon: FileUp },
      { key: "dast", path: "/dast", icon: FlaskConical },
    ],
  },
  {
    group: "findings",
    items: [
      { key: "findings", path: "/findings", icon: ShieldAlert },
      { key: "dependencies", path: "/dependencies", icon: Network },
      { key: "secrets", path: "/secrets", icon: KeyRound },
      { key: "sbom", path: "/sbom", icon: Package },
    ],
  },
  {
    group: "risk",
    items: [
      { key: "prioritization", path: "/prioritization", icon: ListTree },
      { key: "intelligence", path: "/intelligence", icon: BrainCircuit },
    ],
  },
  {
    group: "management",
    items: [
      { key: "remediation", path: "/remediation", icon: Wrench },
      { key: "sla", path: "/sla", icon: Clock3 },
      { key: "exceptions", path: "/exceptions", icon: ShieldCheck },
    ],
  },
  {
    group: "reports",
    items: [
      { key: "reports", path: "/reports", icon: FileChartColumn },
      { key: "analytics", path: "/analytics", icon: ChartNoAxesCombined },
    ],
  },
  {
    group: "administration",
    items: [
      { key: "integrations", path: "/integrations", icon: Plug },
      { key: "automations", path: "/automations", icon: Zap },
      { key: "notifications", path: "/notifications", icon: Bell },
      { key: "settings", path: "/settings", icon: Settings },
    ],
  },
] as const;

export type Page = (typeof navigation)[number]["items"][number];
export const pages = navigation.flatMap<Page>(({ items }) => items);
