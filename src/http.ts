import { createServer } from "node:http";
import { localhostHostValidation, localhostOriginValidation, toNodeHandler } from "@modelcontextprotocol/node";
import { createMcpHandler } from "@modelcontextprotocol/server";
import { buildServer } from "./server.js";

// For the official conformance test, which only speaks HTTP. Local use only:
// it listens on this machine and rejects requests aimed at any other host name.
const port = Number(process.env.PORT ?? 3333);
const handler = toNodeHandler(createMcpHandler(() => buildServer()));
const validHost = localhostHostValidation();
const validOrigin = localhostOriginValidation();

createServer((req, res) => {
  if (!validHost(req, res) || !validOrigin(req, res)) return;
  if (req.url?.split("?")[0] !== "/mcp") {
    res.writeHead(404).end();
    return;
  }
  void handler(req, res);
}).listen(port, "127.0.0.1", () => console.error(`Listening on http://127.0.0.1:${port}/mcp`));
