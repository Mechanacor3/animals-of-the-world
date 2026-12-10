import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { writeFileSync } from "node:fs";

/**
 * Sends AOTW_SYSTEM, verbatim, as the request's only system text: Pi's default coding-assistant prompt (with its
 * cwd, tools and docs sections) is dropped. AOTW_DUMP, if set, receives the final provider payload for auditing.
 */
export default function (pi: ExtensionAPI) {
	const system = process.env.AOTW_SYSTEM;
	if (system === undefined) return;
	pi.on("before_agent_start", () => ({ systemPrompt: system }));
	pi.on("before_provider_request", (event) => {
		const payload = event.payload as Record<string, unknown> & { input?: Array<{ role?: string }> };
		const out: Record<string, unknown> = { ...payload };
		if ("instructions" in payload) out.instructions = system;
		if (Array.isArray(payload.input)) {
			const rest = payload.input.filter((item) => item.role !== "system" && item.role !== "developer");
			out.input = [{ role: "developer", content: system }, ...rest];
		}
		if (process.env.AOTW_DUMP) writeFileSync(process.env.AOTW_DUMP, JSON.stringify(out, null, 1));
		return out;
	});
}
