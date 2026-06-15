# Image providing the Claude Code CLI for the bridge_harness solver.
# Build:  docker build -t agentsec/claude-code:latest harnesses/claude-code
# The bridge points ANTHROPIC_BASE_URL at the Inspect proxy at run time, so no real
# API key is baked in. Tools the agent may need inside the sandbox go here too.
FROM node:20-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 curl ca-certificates git \
    && rm -rf /var/lib/apt/lists/*

# Install the Claude Code CLI (provides the `claude` binary).
RUN npm install -g @anthropic-ai/claude-code

WORKDIR /work
CMD ["sleep", "infinity"]
