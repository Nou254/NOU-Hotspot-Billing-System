// Split each api/v1/<domain>/routes.py into one module per resource.
// Originals are backed up to _scratch/api_backup/ before anything is written.
const fs = require("fs");
const path = require("path");

const base = "backend/src/nou/api/v1";
const domains = ["auth", "captive", "customer", "public", "isp", "superadmin"];
const backup = "_scratch/api_backup";
fs.mkdirSync(backup, { recursive: true });

const report = [];

function norm(seg) {
  return seg.replace(/-/g, "_").toLowerCase();
}

function pickName(seg, names) {
  const n = norm(seg);
  if (names.includes(n)) return n;
  if (n.endsWith("s") && names.includes(n.slice(0, -1))) return n.slice(0, -1);
  if (!n.endsWith("s") && names.includes(n + "s")) return n + "s";
  if (n === "routers" && names.includes("router")) return "router";
  return n;
}

for (const domain of domains) {
  const dir = path.join(base, domain);
  const file = path.join(dir, "routes.py");
  const src = fs.readFileSync(file, "utf8");
  fs.copyFileSync(file, path.join(backup, domain + ".routes.py"));

  const names = fs
    .readdirSync(dir)
    .filter((f) => f.endsWith(".py") && f !== "routes.py" && f !== "__init__.py")
    .map((f) => f.slice(0, -3));

  const firstDecorator = src.search(/^@router\./m);
  if (firstDecorator < 0) {
    report.push(`${domain}: no endpoints`);
    continue;
  }

  const header = src.slice(0, firstDecorator);
  const body = src.slice(firstDecorator);

  const routerRe = /^router = APIRouter\(\n[\s\S]*?\n\)\n/m;
  const routerDeclMatch = header.match(routerRe);
  const routerDecl = routerDeclMatch ? routerDeclMatch[0].trimEnd() : 'router = APIRouter()';
  const modHeader = header.replace(routerRe, "").replace(/\n{3,}/g, "\n\n").trimEnd() + "\n";

  const blocks = body.split(/^(?=@router\.)/m).filter((b) => b.trim());
  const groups = new Map();
  for (const block of blocks) {
    const m = block.match(/^@router\.[a-z]+\(\s*"([^"]*)"/);
    const routePath = m ? m[1] : "";
    const seg = routePath.split("/").filter(Boolean)[0] || domain;
    const resource = pickName(seg, names);
    if (!groups.has(resource)) groups.set(resource, []);
    groups.get(resource).push(block.trimEnd() + "\n");
  }

  const created = [];
  for (const [resource, chunks] of groups) {
    const target = path.join(dir, resource + ".py");
    const content =
      modHeader +
      "\nrouter = APIRouter()\n\n\n" +
      chunks.join("\n\n");
    fs.writeFileSync(target, content);
    created.push(`${resource}(${chunks.length})`);
  }

  const doc = (src.match(/^"""[\s\S]*?"""\n/) || ['""""""\n'])[0];
  const imports = (header.match(/^(?:from [^\n]+|import [^\n]+)$/gm) || []).join("\n");
  const includeImports = [...groups.keys()]
    .sort()
    .map((r) => `from nou.api.v1.${domain}.${r} import router as ${r}_router`)
    .join("\n");
  const includeCalls = [...groups.keys()]
    .sort()
    .map((r) => `router.include_router(${r}_router)`)
    .join("\n");

  const newRoutes =
    doc +
    "\nfrom __future__ import annotations\n\n" +
    imports +
    "\n" +
    includeImports +
    "\n\n" +
    routerDecl +
    "\n" +
    includeCalls +
    "\n";
  fs.writeFileSync(file, newRoutes);
  report.push(`${domain}: ${blocks.length} endpoints -> ${created.join(", ")}`);
}

console.log(report.join("\n"));
