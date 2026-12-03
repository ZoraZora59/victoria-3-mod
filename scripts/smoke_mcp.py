"""Exercise the configured project MCP using its real stdio transport and installed game."""

import argparse
import asyncio
from datetime import timedelta
import json
from pathlib import Path
import tomllib

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def smoke(require_docs):
    config = Path(__file__).resolve().parents[1] / ".codex" / "config.toml"
    vic3 = tomllib.loads(config.read_text(encoding="utf-8-sig"))["mcp_servers"]["vic3"]
    params = StdioServerParameters(**{k: vic3[k] for k in ("command", "args", "env", "cwd")})
    timeout = timedelta(seconds=vic3["tool_timeout_sec"])
    async with stdio_client(params) as (reader, writer), ClientSession(reader, writer, read_timeout_seconds=timeout) as client:
        await client.initialize()
        names = {tool.name for tool in (await client.list_tools()).tools}

        async def call(tool_name, **arguments):
            if tool_name not in names:
                raise RuntimeError(f"Tool missing: {tool_name}")
            reply = await client.call_tool(tool_name, arguments)
            if reply.isError:
                raise RuntimeError(f"{tool_name}: {reply.content}")
            return reply.structuredContent

        workspace = await call("open_victoria3_workspace")
        symbol = "building_iron_mine"
        hits = await call("find_definition", name=symbol, category="common/buildings")
        if not hits["found"]:
            raise RuntimeError("Cannot locate the vanilla iron mine.")
        definition = hits["definitions"][0]
        block = await call("read_block", file=Path(definition["file"]).as_posix(), key_path=[symbol], source="vanilla")
        if "production_method_groups" not in block["script"]:
            raise RuntimeError("Unexpected iron mine definition.")
        translations = await call("lookup_vic3_localisation", key=symbol, language="simp_chinese")
        if not translations["matches"]:
            raise RuntimeError("No Simplified Chinese text for the iron mine.")
        language_names = await call("lookup_vic3_localisation", key="l_simp_chinese")
        if not any(item["text"] == "中文" for item in language_names["matches"]):
            raise RuntimeError("Cannot read the Chinese section of the multilingual language list.")
        bad = await call("parse_script", text="unfinished = {")
        good = await call("parse_script", text="complete = { always = yes }")
        if bad["ok"] or not good["ok"]:
            raise RuntimeError("Script parser did not distinguish valid and unbalanced snippets.")
        effect = None
        if workspace["doc_entries_by_kind"]:
            result = await call("lookup_script", name="activate_building", kind="effect")
            if not result["found"]:
                raise RuntimeError("The prepared docs failed to resolve activate_building.")
            effect = result["entries"][0]
            if "state" not in effect["scopes"].split(", "):
                raise RuntimeError("Missing expected state scope for activate_building.")
        elif require_docs:
            raise RuntimeError("No prepared script docs for this game version.")
        print(json.dumps({"tools": len(names), "workspace": workspace, "definition": definition,
                          "simp_chinese": translations["matches"], "script_syntax": "positive and negative passed",
                          "effect": effect}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-docs", action="store_true")
    asyncio.run(smoke(parser.parse_args().require_docs))
