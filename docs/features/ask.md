# Ask an AI model

Lets a model of your choice work with your API from the command line. Issue: #61. To connect an agent that you already use, such as a coding agent, see
[Command line and AI agents](cli.md) instead.

```sh
export ANTHROPIC_API_KEY=...
vectra-cli ask "Is the login request still working?" --provider anthropic --model MODEL --workspace FOLDER --allow-send --allow-host localhost:8080

export GEMINI_API_KEY=...
vectra-cli ask "..." --provider openai --model MODEL --url https://generativelanguage.googleapis.com/v1beta/openai --key-env GEMINI_API_KEY

vectra-cli ask "..." --provider openai --model MODEL --url http://localhost:11434/v1   # Ollama, on this computer
```

`--provider openai` works with OpenAI and with every service that has an OpenAI-compatible API. There is no default provider or model.

## What the model gets, and what it can do

- **It gets your question, and the results of the tools it uses.** Results have request names, and the answers of your servers. The values of secret
  variables are replaced by their names, with the limits in [Command line and AI agents](cli.md#known-problems). Don't use this on an API whose
  answers may not leave your computer, except with a local model.
- It has the same tools as an agent over MCP. Without `--allow-send` it can only list and convert. `--allow-host`, `--allow-secret-host` and `--allow-scripts` work the same way.
- Each tool call is shown on standard error as it happens. The model's words go to standard output.
- The key is read from an environment variable. With `--url`, name the variable with `--key-env`: the usual key is never sent to another address.
- The address must start with `https://`, except on this computer. Redirects aren't followed.

## Try it

| Step | What you should see |
|---|---|
| 1. Ask "What can you do here?" without `--allow-send` | An answer that lists the tools |
| 2. Ask it to send a saved request | It says that you have to allow sending |
| 3. Add `--allow-send --allow-host` with your server, and ask again | `> send-saved ...`, then an answer with the right status |
| 4. Use a wrong key | "the provider answered 401", with the provider's own words |
| 5. Do steps 1 to 3 with a second provider | The same |

It passes when every step matches.

## Checked

On Linux, `scripts/test_ask.py` runs the real program against a fake provider in both formats: tools, a refused send, an endless loop of calls, terminal codes in
the model's answer, and where the key goes. Unit tests cover answers that are cut off, declined or broken, and busy providers.

**Not checked:** any real provider, because that needs a key and costs money. Also not macOS and Windows.

## Known problems

- An answer appears when it is complete, not word by word.
- One question for each run. There is no conversation, and nothing in the window yet.
- It stops after 40 rounds of tool calls. Long work can cost a lot before that, and the cost isn't shown.
- Ollama gives a model little room by default. If it forgets the question, raise `num_ctx`.

## Where it lives

`vectra/assistant/conversation.blood` talks to the provider. `vectra-cli/ask.blood` runs the tools, which are in `vectra/agent/`.
