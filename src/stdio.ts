#!/usr/bin/env node
import { serveStdio } from "@modelcontextprotocol/server/stdio";
import { buildServer } from "./server.js";

// Standard output carries the protocol, so nothing here may print to it.
serveStdio(() => buildServer());
