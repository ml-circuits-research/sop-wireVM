# External policy in the studio and comparison

The offline Chromium check exercises both API providers through the live editor and a mock network.
The assertions cover local defaults, recovery, consent, transcript export and key removal.
The API option requires a user key and an explicit model selection. Local policies retain their existing defaults.

## Use

In **Settings → API settings**, choose OpenAI or Anthropic. Choose Terra, Sol or Luna on OpenAI and Opus, Sonnet or Haiku on Anthropic. Use **Other model…** to enter a custom ID. Your provider account must offer the model over Chat Completions or Messages. Save the key and choose **apiLLM** in the response menu. Open a new chat. In **Compare models**, choose **apiLLM** in either pane. The other pane remains local. Switching an existing comparison to an external model requires consent to replay prior requests, each as a separate request.

The shared browser setting holds one provider, model ID and key per origin. The key is plain text in local storage and readable by other scripts on that origin. Use a restricted key on a trusted device. Saving a different provider replaces the previous credential. **Clear saved key** removes it. Clearing storage does not revoke a key with the provider.

The external worker loads the local reader and extends the typed 66-operation release with the 20 bulk operations and [nine question operations](../questions/). Its 95-operation profile appears in the header and Save chat. The worker verifies the SHA-256 of the compiled profile before the first provider request. Local models retain their original menu and assets. It sends the current request, public world including diagram and session facts, available tool definitions, tool results and rejection reasons directly to the selected provider. A turn can incur several charges. The current world supplies all context. Earlier chat messages never enter the prompt. The browser ignores any saved history flag from earlier releases. Each provider decision must be one plain-text SOP wire or STOP. Tool definitions are presented as SOP contracts with available wire IDs. Provider-native function calling is disabled. Direct gestures remain local. Translated gestures follow the selected model. Save chat includes the model, raw parsed SOP proposals, results, rejection reasons, STOP and ratings. Invalid free-form provider prose is omitted. Treat this export and saved worlds as private.

## Saved sessions and approvals

Save world includes the open questions, their stable candidates, the latest selection and the session facts. Reopen an expanded world in API mode. Direct edits check whether saved choices are stale. Renaming a candidate invalidates an offer even if undo later restores the same name. Saving or opening a world makes no API call.

The executor prepares a deletion privately. The browser lists the actual removed IDs, including incident edges and groups, before adopting the session. Every page of a long list requires approval. Cancelling any page rejects the whole request. A model-generated confirmation or a phrase such as “yes” cannot accept a browser prompt.

## Committed dialogue answers

The studio, comparison and Save chat use ordered `vm.result` receipts and pending link prompts from the same committed transaction. A source line links each answer to the producing call and, when present, its exact `dialog.finding`. The module checks superseded facts against the active world. Unreported lookups never become answers. Rejected proposals and their status remain available in diagnostics only. A policy that emits just one report for two lookups still gives just one answer. This display change leaves the executor, model inputs and frozen scores unchanged.

For a deployed site with linked or two-pass models, refresh a private copy with the installed local loader branches intact. Run from the project root in the normal WireVM Python environment with the local SQLite package built. The first command creates a fresh temporary directory.

```sh
stage=$(mktemp -d)
cp -a ../nlu-demo/docs "$stage/docs"
node experiments/expanded/compile.mjs --check
node --test experiments/api-ui/*.test.mjs experiments/questions/questions.test.mjs
node experiments/api-ui/refresh-chat.mjs "$stage/docs"
node experiments/api-ui/check-browser.mjs "$stage/docs"
```

`refresh-chat.mjs` is idempotent. The full installer below targets the original six-policy package and would replace a promoted loader.

## Reproduce

Run from the WireVM root with Node 22 and Chromium. Both distribution commands use the existing verified six-model site. The installer writes only the listed UI files and the browser engine modules. It leaves model archives, reader assets, SQLite data, release manifests and the default model choices untouched.

```sh
node experiments/api-ui/install.mjs ../nlu-demo/docs
node experiments/api-ui/install.mjs ../nlu-demo/docs --check
node ../nlu-demo/scripts/build.mjs
node experiments/api-ui/check-browser.mjs ../nlu-demo/docs
python3 tools/check-collections.py
npm test
(cd ../nlu-demo && node --test tests/*.test.mjs)
```

The browser test serves that directory on loopback under a fresh Chromium profile, blocks public DNS and intercepts both worker transports. It checks a rejected then repaired call, a failed provider call after a tentative edit with full rollback, the absence of transcripts and native tools, the active candidate IDs, reset, export and clear-key behavior. It verifies multiple answers and their sources in both interfaces and saved transcripts. It uses 62 mock requests and requires neither payment nor credentials. It does not test live provider account permissions, browser cross-origin restrictions or actual model quality. The script accepts the existing `CHROMIUM_FLAGS` environment override for the local test harness.

For new model releases, `experiments/compare/release.py` and `experiments/compare/package_selected.py` also stage the exact portable dependency list in `assets.mjs` alongside the shared UI. For an intentional profile change, compile it with `node experiments/expanded/compile.mjs`, review the change and update the matching digest of `experiments/expanded/extensions.json` in `experiments/compare/ui/api-settings.mjs`. The UI-only installer derives its own cache stamp from the current release manifests and source files. Run it again after changing the engine or UI before publishing a text-only update.
