# Local tool selection

Use a private, synthetic, freshly provisioned D1 scope. The host runs the MCP service and CLI. The model receives only a tool schema and the synthetic prompt. Its JSON is data. The harness checks the requested tool name and amount before dispatch. No generated string becomes a command or path. The model has no shell, storage or policy-edit tool. This is a one-step tool-selecting agent per turn. The script controls timing of host edits and does not ask the model to decide authorization.

Example host-side stdio configuration, with placeholders to be filled by the trusted operator only:

```json
{
  "mcpServers": {
    "forgetproof": {
      "command": "<absolute-python>",
      "args": ["-B", "-m", "applications.forgetproof.mcp_server", "serve",
               "<private-provisioned-session>", "--binary", "<absolute-verified-binary>"],
      "cwd": "<repository-root>"
    }
  }
}
```

The automated run provisions a temporary scope, uses the two-file host mode, restarts the process before every turn and deletes the temporary fixture on exit. The separate local authority is tested independently. The live experiment uses already-installed Qwen2.5-7B-Instruct GGUF weights. No remote endpoint or model download is needed. The expected digest is in research/local_model.py. From the root use a private Python 3.12 environment with llama-cpp-python 0.3.18 built from source for the local CPU. Set FP_GGUF to the local model file. Use the SDK environment separately.

```bash
python -B -m applications.forgetproof.research.agent
python3 -B -m applications.forgetproof.research.agent --replay applications/forgetproof/research/agent_trace.json
python -B applications/forgetproof/research/sdk_check.py
```

The replay consumes recorded calls with no inference. The SDK command uses mcp 1.30.0. Neither is a live model run. Checks reject extra scope and consent fields before each valid request. Tool result and durable cursor, cap and use must match the scenario. No actual records are released.

## Withdrawal across recovery

After native verification, run `python3 -B -m applications.forgetproof.research.recovery_demo` from the root. A scripted client uses the MCP tool dispatcher in its ready phase. A scope override fails. The trusted host grants consent, delegation and 100 units of quota. After an approval for 40 it withdraws consent and reopens the protected D1 head. A stale token fails, retrying the earlier operation yields only a historical receipt, and one more unit is denied. Disconnecting the adapter produces an error without advancing the cursor.

This single-client test adapter calls the authority in process with a fixed client identity. It does not implement network authentication, automatic MCP retry deduplication or an external effect. The host retries the same authority envelope explicitly. The SDK handshake, recorded agent calls and separate Unix peer identity tests remain distinct experiments.
